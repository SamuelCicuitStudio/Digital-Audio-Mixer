# SPDX-License-Identifier: MIT
"""All twelve independent input strips, their dynamic settings and live edits."""

import json
import random
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from fixed_point.strip import Strip
from floating_point.mono import Bell, mono
from floating_point.strip import SCALE, Controls, Curve

RATES = (48000, 96000, 192000)
FREQUENCIES = (90, 170, 320, 650, 1300, 2800, 5600, 11000)
SEED = 0xB388


def profile(rate, channel, step=0):
    sign = 1 if channel % 2 else -1
    points = [
        Bell(
            hz + 2 * channel,
            sign * (2 + (i % 4)) + (step / 4 if i == 7 else 0),
            0.7 + i / 5,
        )
        for i, hz in enumerate(FREQUENCIES)
    ]
    return mono(
        rate,
        points,
        controls=Controls(attack=8192, release=128, ceiling=4000000 + channel * 100000),
        dynamics=Curve(threshold=-18 + channel / 2, ratio=4, knee=3),
    )


def response(words, rate):
    # Compare the fixed tap points with a floating-point frequency response
    # using exactly the feedback signs sent to the FPGA.
    rows = np.array(words[:55]).reshape(11, 5) / SCALE
    sos = np.column_stack([rows[:, :3], np.ones(11), -rows[:, 3:]])
    poles = [max(abs(np.roots(row[3:]))) for row in sos]
    _, h = signal.sosfreqz(sos, worN=np.array(FREQUENCIES), fs=rate)
    impulse = np.zeros(8192)
    impulse[0] = 2**21
    model = Strip(words)
    got = np.array([model.apply(int(x), 0)[4] for x in impulse]) / 16
    reference = signal.sosfilt(sos, impulse)
    error = abs(got - reference)
    if max(error) > 8 or max(poles) >= 1:
        raise ValueError(f"Unstable or inaccurate response at {rate} Hz, {max(error)}")
    return {
        "rate": rate,
        "peak_pole": max(poles),
        "impulse_worst_pcm_codes": max(error),
        "response_db_at_centres": (20 * np.log10(abs(h))).round(5).tolist(),
    }


def pack(values, bits):
    return sum(
        (value & ((1 << bits) - 1)) << (bits * i) for i, value in enumerate(values)
    )


def generate():
    rng = random.Random(SEED)
    configs, stimuli, results, gains = [], [], [], []
    out = ROOT / "build" / "vectors"
    out.mkdir(parents=True, exist_ok=True)
    report = []
    for rate in RATES:
        initial = [profile(rate, c) for c in range(12)]
        updates = [profile(rate, 0, step) for step in (1, 2, 3, 4)]
        for bank in initial + updates:
            configs.extend(int(w) & 0xFFFFFFFF for w in bank)
        models = [Strip(w) for w in initial]
        control = Strip(initial[1])
        for n in range(96):
            row = [rng.randrange(-2000000, 2000000) for _ in models]
            row[0] = (8388607 if (n // 10) % 2 else -8388608) if n < 32 else row[0]
            row[1] = 16384
            if n == 0:
                row[2:] = [0] * 10
            if n == 2:
                row[2:] = [2097152] * 10
            if n in (34, 38, 42, 46):
                models[0].words = updates[(n - 34) // 4]
            outputs = [m.apply(x, 0) for m, x in zip(models, row, strict=True)]
            if outputs[1] != control.apply(row[1], 0) or outputs[1][2] != 32768:
                raise ValueError("Quiet neighbour changed")
            if n == 20 and outputs[0][2] >= 32768:
                raise ValueError("Loud detector did not engage")
            stimuli.append(pack(row, 24))
            results.append(pack([o[0] for o in outputs], 24))
            gains.append(pack([o[2] for o in outputs], 17))
        report.append(response(initial[0], rate))
    for kind, values in (
        ("cfg", configs),
        ("in", stimuli),
        ("out", results),
        ("gain", gains),
    ):
        (out / ("mono." + kind)).write_bytes(
            "".join(f"{v:x}\n" for v in values).encode("ascii")
        )
    study = {"seed": SEED, "frequencies_hz": FREQUENCIES, "profiles": report}
    (out.parent / "mono_study.json").write_text(
        json.dumps(study, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(study)


if __name__ == "__main__":
    generate()
