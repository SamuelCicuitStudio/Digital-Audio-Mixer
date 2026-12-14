# SPDX-License-Identifier: MIT
import hashlib
import json
import random
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from fixed_point.strip import Strip, lookup
from floating_point.strip import SCALE, Controls, Curve, channel_eq, preset

SEED = 0xB379


def generate():
    rng = random.Random(SEED)
    words = []

    def write(*items):
        words.append(" ".join(f"{int(x) & 0xFFFFFFFF:x}" for x in items))

    def load(profile):
        for i, w in enumerate(profile):
            write(1, i, w)
        write(2, 0, 0)

    count = 0

    def push(model, l, r, k=0, bypass=0, fade=32):
        nonlocal mix, count
        mix = min(32, max(0, mix + (-1 if bypass else 1)))
        write(3, bypass, l, r, k, *model.apply(l, r, k, mix, fade))
        count += 1

    mix = 32
    eq = channel_eq(96000)
    profiles = [
        preset(),
        preset(
            eq, Controls(ceiling=5500000), Curve(-16, 4, 6, -45, 2), Curve(-25, 3, 4)
        ),
        preset(
            controls=Controls(
                external=True,
                gate=True,
                gate_open=60000,
                gate_close=30000,
                gate_hold=8,
                attack=2048,
                release=1024,
                hold=7,
                ceiling=3000000,
            ),
            dynamics=Curve(-20, 8, 0, -50, 2),
        ),
        preset(
            controls=Controls(rms=True, auto="agc", step=400),
            dynamics=Curve(-18, 3, 10),
        ),
        preset(controls=Controls(auto="alc", step=3000, trim=-49152, maximum=70000)),
        preset(eq, Controls(trim=65536, ceiling=6500000), deess=Curve(-28, 6, 6)),
    ]
    model = Strip(profiles[0])
    for index, profile in enumerate(profiles):
        load(profile)
        if index:
            for j in range(32):
                push(model, 500000, -250000, fade=31 - j)
        model = Strip(profile)
        if index:
            for j in range(32):
                push(model, 500000, -250000, fade=1 + j)
        for j in range(512):
            level = [0, 1, 80000, 1200000, 6500000, 8388607, 2000, 0][j // 64]
            key = [0, 100000, 40000, 5000, -8388608, 0, 83000, 0][j // 64]
            push(model, level, -(level // 2), key, 192 <= j < 240)
        for j in range(128):
            left = rng.randrange(-8388608, 8388608)
            push(
                model,
                left,
                rng.randrange(-8388608, 8388608),
                rng.randrange(-8388608, 8388608),
            )
        push(model, -8388608, 8388607)
        if index == 0:
            write(4, 0, 0)
            push(model, 123456, -654321)
    write(5, 0, 0)
    data = ("\n".join(words) + "\n").encode("ascii")
    out = ROOT / "build" / "vectors"
    out.mkdir(parents=True, exist_ok=True)
    (out / "strip.hex").write_bytes(data)
    summary = {
        "seed": SEED,
        "frames": count,
        "profiles": len(profiles),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    (out / "strip.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="ascii"
    )
    print(summary)


def envelope_study():
    curve = Curve(-20, 4, 6)
    model = Strip(
        preset(controls=Controls(attack=1024, release=128, hold=16), dynamics=curve)
    )
    # Independent real-valued rate-limited reduction with a hold counter.
    desired, delay = 1.0, 0
    codes, offsets = [], []
    for level in [10000] * 32 + [6000000] * 96 + [10000] * 320:
        target = curve.gain(level)
        if target < desired:
            desired = max(target, desired - 1024 / 32768)
            delay = 16
        elif delay:
            delay -= 1
        else:
            desired = min(target, desired + 128 / 32768)
        l, r, gain, _, _, _ = model.apply(level, -level // 2)
        codes.append(abs(gain - 32768 * desired))
        offsets.append(abs(l + 2 * r))
    if max(codes) > 128 or max(offsets) > 1:
        raise ValueError("Envelope or stereo tracking error")
    return {
        "max_gain_code_error": max(codes),
        "max_stereo_roundoff_codes": max(offsets),
    }


def tail_study(rate):
    model = Strip(preset(channel_eq(rate)))
    # Internal range, long decay and quiet output after a half-scale excitation.
    peak = [0] * 7
    for i in range(rate // 4):
        model.apply(2**22 if i == 0 else 0, 0)
        for j, sec in enumerate(model.sections[0]):
            peak[j] = max(peak[j], abs(sec.y1))
    tail = [model.apply(0, 0) for _ in range(1024)]
    return {
        "stage_peak_q5_27": peak,
        "tail_peak_q5_27": max(abs(row[4]) for row in tail),
        "tail_peak_pcm24": max(abs(row[0]) for row in tail),
    }


def study():
    stats = []
    for rate in (48000, 96000, 192000):
        sections = channel_eq(rate)
        sos = [
            [c / SCALE for c in row[:3]] + [1, -row[3] / SCALE, -row[4] / SCALE]
            for row in sections[:6]
        ]
        # Quantized sections in double precision form the independent linear reference.
        n = 8192
        impulse = np.zeros(n)
        impulse[0] = 2**20
        ref = signal.sosfilt(sos, impulse)
        model = Strip(preset(sections))
        actual = np.array([model.apply(int(x), 0)[4] / 16 for x in impulse])
        spec = np.fft.rfft(ref)
        ratio = np.fft.rfft(actual) / np.where(abs(spec) > 0, spec, 1)
        mask = abs(spec) > 2**17
        stats.append(
            {
                "rate": rate,
                **tail_study(rate),
                "peak_error_codes": float(max(abs(ref - actual))),
                "max_spectral_error_db": float(
                    max(abs(20 * np.log10(abs(ratio[mask]))))
                ),
                "max_phase_error_rad": float(max(abs(np.angle(ratio[mask])))),
            }
        )
    curves = [Curve(-18, 4, k, -50, 2) for k in (0, 6)]
    levels = np.geomspace(8192, 8388607, 2048).astype(int).tolist()
    errors = []
    for curve in curves:
        table = curve.words()
        errors.append(
            float(
                max(
                    abs(20 * np.log10(lookup(table, x) / 32768 / curve.gain(x)))
                    for x in levels
                )
            )
        )
    if max(errors) > 0.25 or any(
        r["tail_peak_q5_27"] != 0
        or r["tail_peak_pcm24"] != 0
        or r["peak_error_codes"] > 8
        or r["max_spectral_error_db"] > 0.05
        or r["max_phase_error_rad"] > 0.01
        for r in stats
    ):
        raise ValueError((stats, errors))
    return {"impulses": stats, "curve_error_db": errors, "envelope": envelope_study()}


if __name__ == "__main__":
    generate()
    data = study()
    (ROOT / "build" / "strip_study.json").write_text(
        json.dumps(data, indent=2) + "\n", encoding="ascii"
    )
    print(data)
