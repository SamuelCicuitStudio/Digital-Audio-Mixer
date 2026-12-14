# SPDX-License-Identifier: MIT
"""Numerical fixtures for optional inserts, a post-mix width control and a test source."""

import math

import numpy as np
from scipy import signal

from .common import SEED, db, record, rms


def trials(fs):
    t = np.arange(fs) / fs
    # A pair of equal all-pass filters has -pi phase at its corner.
    # Half-wet summation produces a notch. A slow oscillator sweeps the corner.
    warp = math.tan(math.pi * 950 / fs)
    coeff = (warp - 1) / (warp + 1)
    q = round(coeff * 2**29) / 2**29
    h = signal.freqz([q, 1], [1, q], worN=[950], fs=fs)[1][0]
    null = db(0.5 * (1 + h * h))
    sweep = np.tan(np.pi * (950 + 700 * np.sin(2 * np.pi * 0.8 * t)) / fs)
    a = np.rint((sweep - 1) / (sweep + 1) * 2**29) / 2**29
    x = 0.3 * np.sin(2 * np.pi * 950 * t)
    y = np.empty_like(x)
    first = second = 0.0
    for i, c in enumerate(a):
        middle = c * x[i] + first
        first = x[i] - c * middle
        y[i] = c * middle + second
        second = middle - c * y[i]
    peak = max(abs((x + y) / 2))
    yield record(
        "phaser",
        fs,
        0,
        6,
        6,
        5,
        {
            "static_950_hz_null_db": null,
            "peak": peak,
            "maximum_pole_radius": max(abs(a)),
        },
        {
            "static_null": null < -110,
            "swept_poles": max(abs(a)) < 1,
            "bounded": peak < 0.6,
        },
        control=8,
    )

    # A bus or PC operation only. The twelve mono dynamics states stay separate.
    m = 0.28 * np.sin(2 * np.pi * 997 * t)
    s = 0.4 * np.sin(2 * np.pi * 83 * t)
    left, right = m + s, m - s
    width = 1.5
    mid = (left + right) / 2
    side = width * (left - right) / 2
    l_out, r_out = mid + side, mid - side
    mono = max(abs((l_out + r_out) / 2 - mid))
    level = db(rms(l_out - r_out) / rms(left - right))
    yield record(
        "stereo_width",
        fs,
        0,
        1,
        1,
        1,
        {
            "mono_error": mono,
            "side_change_db": level,
            "peak": max(max(abs(l_out)), max(abs(r_out))),
        },
        {"fold_down": mono < 1e-14, "gain": abs(level - db(width)) < 1e-9},
        control=6,
    )

    # Precompute a one-second calibration table on the controller. Count only
    # FPGA playback. All test injection stays muted outside the test graph.
    rng = np.random.default_rng(SEED + fs + 37)
    k = np.arange(1, fs // 2)
    spectrum = np.zeros(fs // 2 + 1, dtype=complex)
    spectrum[k] = np.exp(2j * np.pi * rng.random(len(k))) / np.sqrt(k)
    pink = np.fft.irfft(spectrum)
    pink = np.rint((pink / max(abs(pink))) * 0.25 * 2**23) / 2**23
    power = abs(np.fft.rfft(pink)) ** 2
    octaves = [
        10 * math.log10(np.sum(power[f : 2 * f]))
        for f in (125, 250, 500, 1000, 2000, 4000, 8000)
    ]
    tone = np.rint(0.25 * np.sin(2 * np.pi * 997 * t) * 2**23) / 2**23
    bins = abs(np.fft.rfft(tone))
    freq = int(np.argmax(bins))
    spread = max(octaves) - min(octaves)
    yield record(
        "calibration_source",
        fs,
        0,
        1,
        fs,
        1,
        {
            "pink_octave_spread_db": spread,
            "pink_crest_db": db(max(abs(pink)) / rms(pink)),
            "tone_bin_hz": freq,
            "tone_peak": 2 * bins[freq] / fs,
        },
        {
            "octave_balance": spread < 0.05,
            "tone_frequency": freq == 997,
            "peak_limit": max(abs(pink)) <= 0.25,
        },
        control=2,
    )
