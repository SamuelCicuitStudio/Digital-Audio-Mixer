# SPDX-License-Identifier: MIT
"""Quantized poles and sensitivity to replacing a running filter."""

import json
import math
import sys
from itertools import product
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference_models"))
from fixed_point.filters import Biquad
from floating_point.design import SCALE
from floating_point.mono import Bell, edit_steps
from floating_point.strip import equalizer

RATES = (48000, 96000, 192000)
TYPES = (
    "dc",
    "highpass",
    "lowpass",
    "peaking",
    "lowshelf",
    "highshelf",
    "notch",
    "bandpass",
    "allpass",
)
Q = (0.3, 0.70710678, 1, 4, 12)
GAINS = (-15, -9, 0, 9, 15)


def sweep(fs, kind):
    freqs = sorted(
        {
            10,
            20,
            23.1,
            30,
            100,
            1000,
            6500,
            15000,
            19999,
            20000,
            fs * 0.45,
            fs * 0.49,
            fs * 0.4999,
        }
    )
    approved = bad_range = 0
    max_radius = 0
    min_distance = 2**32
    worst = None
    q_values = Q if kind not in ("dc", "highpass", "lowpass") else Q[1:2]
    gains = GAINS if kind in ("peaking", "lowshelf", "highshelf") else (0,)
    for hz, q, db in product(freqs, q_values, gains):
        try:
            if kind == "peaking" and 20 <= hz <= 20000:
                codes = Bell(hz, db, q).row(fs)
            else:
                codes = equalizer(kind, fs, hz, q, db)
        except ValueError as e:
            if "Outside signed" not in str(e):
                raise
            bad_range += 1
            continue
        _b0, _b1, _b2, f, g = codes
        gap = min(SCALE - abs(g), SCALE - g - abs(f))
        if gap <= 0 or min(codes) < -(2**31) or max(codes) >= 2**31:
            raise ValueError(codes)
        min_distance = min(min_distance, gap)
        radius = float(max(abs(np.roots([SCALE, -f, -g]))))
        if not radius < 1:
            raise ValueError("pole")
        if radius > max_radius:
            max_radius = radius
            worst = [hz, q, db]
        approved += 1
    if not approved:
        raise ValueError(kind)
    return {
        "accepted": approved,
        "rejected_outside_q3_29": bad_range,
        "max_radius": round(max_radius, 13),
        "nearest_jury_boundary_codes": min_distance,
        "largest_radius_at_hz_q_db": worst,
    }


def edit(fs, steps):
    f = Biquad()
    start = Bell(18000, 15, 12)
    end = Bell(24, -15, 0.4)
    path = [start, *edit_steps(fs, start, end)] if steps else [start, end]
    coeff = [pt.row(fs) for pt in path]
    change = round(fs * 0.01)
    # Rapid, one committed preset every 4 samples during the gesture.
    # Same source and pre-roll for both transitions.
    prev = 0
    largest = peak = clipped = tail = 0
    for i in range(change + 4 * len(path) + fs // 2):
        ix = min(max(0, 1 + (i - change) // 4), len(path) - 1)
        x = (
            round(0.06 * (1 << 27) * math.sin(2 * math.pi * 17490 * i / fs + 0.17))
            if i < change + 4 * len(path) + change
            else 0
        )
        y, clip = f.apply(x, coeff[ix])
        clipped += clip
        if i >= change:
            peak = max(peak, abs(y))
            largest = max(largest, abs(y - prev))
        if i >= change + 4 * len(path) + fs // 2 - 1024:
            tail = max(tail, abs(y))
        prev = y
    return {
        "commits": len(path) - 1,
        "peak_fs": round(peak / (1 << 27), 7),
        "largest_adjacent_change_fs": round(largest / (1 << 27), 7),
        "internal_saturations": clipped,
        "last_1024_peak_q5_27_codes": tail,
    }


def coherent():
    # All sources can represent -1 and each gain can represent -4 exactly.
    # The integrated multiplier has 42 fractional bits and accepts internal -16.
    return {
        n: {
            "unity_peak": n,
            "max_gain_peak": 4 * n,
            "pcm_minimum_signed_bits_with_42_fraction": (4 * n << 42).bit_length() + 1,
            "internal_minimum_signed_bits_with_42_fraction": (64 * n << 42).bit_length()
            + 1,
        }
        for n in (12, 72, 73, 86, 180, 192, 1023)
    }


if __name__ == "__main__":
    result = {
        "scope": "Integer filter model and static Jury checks. The additional shapes and near-Nyquist frequencies exercise the coefficient compiler beyond the eight-bell UI. Editing measurements are signal-dependent and include natural waveform motion.",
        "coherent_bound": coherent(),
        "rates": {},
    }
    for fs in RATES:
        grid = {kind: sweep(fs, kind) for kind in TYPES}
        out = {"grid": grid, "abrupt": edit(fs, False), "incremental": edit(fs, True)}
        print(
            fs,
            sum(v["accepted"] for v in grid.values()),
            out["abrupt"],
            out["incremental"],
        )
        result["rates"][fs] = out
    Path(sys.argv[1]).write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
