# SPDX-License-Identifier: MIT
"""Prepare reproducible DSP experiments for the single-channel Verilog bench."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference_models"))
from fixed_point.strip import Strip
from floating_point.mono import Bell, mono
from floating_point.strip import Controls, Curve, preset

RATES = (48000, 96000, 192000)
SCALE = 1 << 23
N = 4096
POINTS = [
    (80, 3, 1),
    (200, -3, 0.65),
    (460, 1.5, 1),
    (920, -4, 3),
    (2200, 2, 2),
    (5100, 3, 1.3),
    (9800, -5, 5),
    (15100, 1, 1),
]


def tone(b, amp, cycles=1):
    return amp * np.sin(2 * np.pi * b * np.arange(N * cycles) / N)


def cases(fs):
    clean = preset(count=12)
    eq = mono(fs, [Bell(*p) for p in POINTS])
    rng = np.random.default_rng(0xB377 + fs)
    for b, db in [(7, -3), (83, -18), (317, -72), (479, -110), (809, -6)]:
        yield f"flat-{b}-{db}", clean, tone(b, 10 ** (db / 20))
    yield "silence", clean, np.zeros(2048)
    yield "two-tone", clean, tone(257, 0.4) + tone(283, 0.4)
    yield "polarity", preset(count=12, controls=Controls(trim=-16384)), tone(31, 0.8)
    yield (
        "bounded",
        preset(count=12, controls=Controls(trim=65536)),
        np.repeat([0, -1, 0.5, 0.75, 1, -0.125], 128),
    )
    yield "eq-impulse", eq, np.r_[0.25, np.zeros(16383)]
    yield "eq-tone", eq, tone(83, 0.25, 3)
    yield "eq-two-tone", eq, tone(257, 0.15, 3) + tone(283, 0.15, 3)
    # Include speech-like gated harmonic content, pink-ish and white noise.
    t = np.arange(N * 2) / fs
    voice = (
        np.sin(2 * np.pi * 190 * t)
        + 0.43 * np.sin(2 * np.pi * 380 * t)
        + 0.24 * np.sin(2 * np.pi * 570 * t)
    )
    voice *= 0.2 * (np.sin(2 * np.pi * 13 * t) ** 2)
    bins = np.fft.rfftfreq(len(t), 1 / fs)
    pink = np.fft.irfft(
        np.fft.rfft(rng.standard_normal(len(t))) / np.sqrt(np.maximum(bins, 10))
    )
    pink *= 0.2 / np.max(np.abs(pink))
    yield "eq-noise", eq, np.r_[pink, rng.uniform(-0.1, 0.1, N)]
    yield "eq-voice", eq, voice
    yield (
        "eq-sweep",
        eq,
        0.1 * np.sin(2 * np.pi * 20 * (np.exp(t * 6.9 / t[-1]) - 1) * t[-1] / 6.9),
    )
    # Exact steady-state test of the LUT interpolation at known detector levels.
    steps = np.repeat(10 ** (np.arange(-72, 0, 1.0) / 20), 16)
    instant = Controls(attack=32768, release=32768)
    for k in [0, 6]:
        combined = Curve(-18, 4, k, -48, 2)
        yield f"curve-{k}", preset(count=12, controls=instant, dynamics=combined), steps
    # Convert target full-scale gain slew times into integer gain steps.
    attack = round(32768 / (0.002 * fs))
    release = round(32768 / (0.005 * fs))
    gate = Controls(
        gate=True,
        gate_hold=round(0.001 * fs),
        gate_open=200000,
        gate_close=100000,
        attack=attack,
        release=release,
    )
    yield (
        "gate",
        preset(count=12, controls=gate),
        np.repeat([0.25, 0, 0.017, 0.25], round(0.007 * fs)),
    )
    levels = np.repeat([0.1, 0.8, 0.1], round(0.008 * fs))
    for rms in [False, True]:
        cc = Controls(rms=rms, attack=attack, release=release, hold=round(0.001 * fs))
        yield (
            "compress-rms" if rms else "compress-peak",
            preset(count=12, controls=cc, dynamics=Curve(-18, 4, 3)),
            levels,
        )
    for mode in ["agc", "alc"]:
        cc = Controls(auto=mode, step=128, maximum=65536, target=1048576, noise=10000)
        yield (
            mode,
            preset(count=12, controls=cc),
            np.repeat([0, 0.04, 0.8, 0.001, 0], 512),
        )
    yield (
        "limiter",
        preset(count=12, controls=Controls(ceiling=4194304)),
        np.r_[0, 1, -1, np.zeros(200), tone(139, 0.92)],
    )
    for hz in [400, 6500]:
        count = round(fs * 0.025)
        yield (
            "sibilance-" + str(hz),
            mono(
                fs,
                [],
                hp=None,
                lp=None,
                controls=Controls(attack=4096, release=24, hold=32),
                deess=Curve(-24, 6, 3),
            ),
            0.4 * np.sin(2 * np.pi * hz * np.arange(count) / fs),
        )
    yield (
        "simultaneous",
        mono(
            fs,
            [Bell(*p) for p in POINTS],
            controls=Controls(gate=True, auto="agc", ceiling=3000000),
            dynamics=Curve(-18, 3, 6, -48, 2),
            deess=Curve(-26, 4, 4),
        ),
        voice + pink,
    )


def codes(x):
    return np.clip(np.rint(x * SCALE), -SCALE, SCALE - 1).astype(np.int32)


def generate(where, smoke):
    where.mkdir(exist_ok=True, parents=True)
    meta = []
    profiles = [(fs, label, words, x) for fs in RATES for label, words, x in cases(fs)]
    if smoke:
        profiles = [(fs, name, w, x[:4]) for fs, name, w, x in profiles[:3]]
    stimulus = where / "stimulus.txt"
    with stimulus.open("w", encoding="ascii", newline="\n") as handle:
        print(len(profiles), file=handle)
        for fs, name, words, x in profiles:
            reference = Strip(words)
            print(len(x), file=handle)
            print(" ".join(f"{w & 0xFFFFFFFF:x}" for w in words), file=handle)
            for v in codes(x).tolist():
                y, _, gain, clip, post, _ = reference.apply(v, 0)
                print(v, y, gain, clip, post, file=handle)
            meta.append([fs, name, len(x)])
    manifest = {
        "profiles": meta,
        "smoke": smoke,
        "sha256": hashlib.sha256(stimulus.read_bytes()).hexdigest(),
    }
    (where / "cases.json").write_text(
        json.dumps(manifest) + "\n", encoding="ascii", newline="\n"
    )
    print("Prepared", len(meta), "profiles", sum(n for _, _, n in meta), "samples")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    generate(args.directory, args.smoke)
