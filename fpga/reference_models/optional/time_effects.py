# SPDX-License-Identifier: MIT
"""History and modulation tests with an explicit dry reference."""

import math

import numpy as np
from scipy import signal

from .common import db, record, rms, snr


def read(x, d):
    p = np.arange(len(x)) - d
    return np.interp(p, np.arange(-1, len(x)), np.r_[0.0, x], left=0)


def comb(x, d, gain):
    line = np.zeros(len(x) + d)
    for i in range(0, len(x), d):
        n = min(d, len(x) - i)
        line[i + d : i + d + n] = x[i : i + n] + gain * line[i : i + n]
    return line[: len(x)]


def trials(rate):
    n = rate
    t = np.arange(n) / rate
    x = 0.5 * np.sin(2 * np.pi * 997 * t)
    impulse = np.zeros(n)
    impulse[0] = 1
    quarter = rate // 4
    d = rate // 100 + 0.25
    a = read(x, d)
    b = read(x, d + rate // 2000)
    split = np.argmax(abs(b - a)[quarter : quarter * 2]) + quarter
    ramp = np.clip((np.arange(n) - split) / round(0.005 * rate), 0, 1)
    retuned = a + (b - a) * ramp
    hard = np.where(np.arange(n) < split, a, b)

    def jump(y):
        return float(np.max(abs(np.diff(y[quarter:]))))

    taps = read(impulse, d)
    # The interpolated unit impulse occupies two taps, summing to unity.
    measured = np.dot(taps, np.arange(n))
    yield record(
        "delay",
        rate,
        d,
        5,
        math.ceil(d + rate // 2000) + 2,
        5,
        {
            "measured_delay_samples": measured,
            "retune_max_delta": jump(retuned),
            "abrupt_max_delta": jump(hard),
        },
        {
            "tap_centroid": abs(measured - d) < 1e-7,
            "smoother": jump(retuned) < jump(hard),
        },
    )

    interval = rate // 8
    y = comb(impulse, interval, 0.5)
    peaks = y[interval::interval]
    ratios = peaks[1:] / peaks[:-1]
    yield record(
        "echo",
        rate,
        interval,
        2,
        interval + 2,
        2,
        {
            "tap_decay_db": db(ratios.mean()),
            "first_return": np.argmax(y),
            "tap_count": len(peaks),
        },
        {"delay": np.argmax(y) == interval, "geometric": np.allclose(ratios, 0.5)},
    )

    # Four damped parallel feedback lines. Derive delay lengths from seconds.
    lengths = [round(rate * s) for s in (0.0191, 0.0247, 0.0311, 0.0373)]
    y = np.zeros(n)
    for length in lengths:
        feedback = 10 ** (-3 * length / (rate * 0.45))
        y += 0.25 * comb(impulse, length, feedback)
    y = signal.lfilter([0.3], [1, -0.7], y)
    cumulative = np.cumsum((y**2)[::-1])[::-1]
    decay = 10 * np.log10(np.maximum(cumulative / cumulative[0], 1e-30))
    region = (decay < -5) & (decay > -35)
    rt60 = -60 / np.polyfit(t[region], decay[region], 1)[0]
    yield record(
        "reverb",
        rate,
        min(lengths),
        10,
        sum(lengths) + 12,
        8,
        {
            "estimated_rt60_s": rt60,
            "early_nonzero_percent": 100 * np.mean(abs(y[:quarter]) > 1e-6),
            "tail_db": db(rms(y[-quarter:]) / rms(y[:quarter])),
        },
        {
            "decays": 0.35 < rt60 < 0.55,
            "first_reflection": np.flatnonzero(y)[0] == min(lengths),
        },
    )

    depths = (
        0.014 + 0.002 * np.sin(2 * np.pi * 2 * t),
        0.014 + 0.002 * np.cos(2 * np.pi * 2 * t),
    )
    wet = [read(x, delay * rate) for delay in depths]
    stereo = [0.7 * x + 0.3 * side for side in wet]
    g = slice(quarter, None)
    ideal = 0.5 * np.sin(2 * np.pi * 997 * (t - depths[0]))
    accuracy = snr(ideal[g], wet[0][g])
    width = db(rms(stereo[0][g] - stereo[1][g]) / rms(stereo[0][g]))
    yield record(
        "chorus",
        rate,
        round(0.016 * rate),
        8,
        math.ceil(0.016 * rate) + 10,
        5,
        {
            "interpolation_snr_db": accuracy,
            "difference_db": width,
            "min_wet_delay_ms": 12,
        },
        {"interpolation": accuracy > 48, "different_sides": width > -40},
    )

    # Compare static comb cancellation and swept feedback decay.
    length = rate // 500
    h = impulse + comb(impulse, length, 0)
    _, z = signal.freqz(h[: length + 1], worN=[250, 500], fs=rate)
    line = np.zeros(n + 2)
    phase = 0.002 + 0.001 * np.sin(2 * np.pi * 1.5 * t)
    excitation = np.where(t < 0.35, x, 0)
    for i in range(n):
        p = i - phase[i] * rate
        if p >= 0:
            j = int(p)
            delayed = line[j] + (p - j) * (line[j + 1] - line[j])
        else:
            delayed = 0
        line[i] = excitation[i] + 0.45 * delayed
    yield record(
        "flanger",
        rate,
        math.ceil(0.003 * rate),
        5,
        math.ceil(0.003 * rate) + 5,
        3,
        {
            "static_null_db": db(z[0]),
            "comb_spacing_hz": rate / length,
            "swept_peak": max(abs(line)),
            "tail_rms": rms(line[-quarter:]),
        },
        {
            "comb": abs(z[0]) < 1e-10 and abs(z[1]) > 1.99,
            "bounded_decay": max(abs(line)) < 1 and rms(line[-quarter:]) < 1e-9,
        },
    )
