# SPDX-License-Identifier: MIT
"""Aligned short-tail NLMS experiment with residual-based adaptation freeze."""

import numpy as np
from scipy import signal

from .common import SEED, db, record, rms


def trials(fs):
    rng = np.random.default_rng(SEED + 2 + fs)
    length = fs // 750
    delay = round(0.003 * fs)
    reference = rng.normal(0, 0.125, fs)
    aligned = np.r_[np.zeros(delay), reference[:-delay]]
    path = np.zeros(length)
    path[[0, length // 4, length - 1]] = [0.46, -0.16, 0.08]
    echo = signal.lfilter(path, [1], aligned)
    t = np.arange(fs) / fs
    near = np.where((t >= 0.5) & (t < 0.7), 0.12 * np.sin(2 * np.pi * 340 * t), 0)
    mic = echo + near + rng.normal(0, 1e-5, fs)
    history = np.r_[np.zeros(length - 1), aligned]
    windows = np.lib.stride_tricks.sliding_window_view(history, length)
    weights = np.zeros(length)
    residual = np.zeros_like(mic)
    blocked = np.zeros(fs, dtype=bool)
    power = err = 0.0
    hold = 0
    attack = 1 / (0.001 * fs)
    for i in range(fs):
        x = windows[i]
        y = x @ weights
        e = mic[i] - y
        residual[i] = e
        power += attack * (y * y - power)
        err += attack * (e * e - err)
        if i > fs // 5 and err > 0.025 * power + 1e-6:
            hold = fs // 50
        if hold:
            blocked[i] = True
            hold -= 1
        else:
            step = 0.4 if i < fs // 5 else 0.05
            weights += (step * e / (x @ x + 1e-8)) * x

    def reduction(start, end):
        region = slice(int(start * fs), int(end * fs))
        return db(rms(echo[region]) / rms(residual[region]))

    erle = reduction(0.3, 0.45)
    frozen = blocked[fs // 2 : int(0.7 * fs)].mean()
    span = slice(int(0.52 * fs), int(0.68 * fs))
    damage = db(rms(residual[span] - near[span]) / rms(near[span]))
    hop = fs // 100
    convergence = next(
        (j + 1) * hop for j in range(45) if reduction(j / 100, (j + 1) / 100) > 30
    )
    # Hold the learned model fixed and perturb only the physical reference.
    # This is a sensitivity test, not a proposed residual suppression stage.
    estimate = signal.lfilter(weights[::-1], [1], aligned)
    far = slice(int(0.75 * fs), int(0.95 * fs))

    def frozen_erle(drive):
        actual = signal.lfilter(path, [1], drive)[far]
        return db(rms(actual) / rms(actual - estimate[far]))

    position = np.arange(fs)
    drifted = np.interp(position * 1.0001, position, aligned)
    distorted = np.tanh(4 * aligned) / 4
    shifted = np.r_[0, aligned[:-1]]
    mismatch = [frozen_erle(y) for y in (shifted, drifted, distorted)]
    yield record(
        "acoustic_cancellation",
        fs,
        0,
        3 * length + 8,
        delay + 2 * length + 16,
        3 * length + 2,
        {
            "reference_delay_samples": delay,
            "filter_taps": length,
            "erle_db": erle,
            "fixed_one_sample_offset_erle_db": mismatch[0],
            "fixed_100ppm_drift_erle_db": mismatch[1],
            "fixed_nonlinear_erle_db": mismatch[2],
            "recovered_erle_db": reduction(0.85, 0.95),
            "time_to_30db_samples": convergence,
            "near_end_error_db": damage,
            "double_talk_freeze_percent": 100 * frozen,
        },
        {
            "convergence": erle > 40,
            "sensitivity_visible": all(v < erle - 10 for v in mismatch),
            "double_talk": frozen > 0.95 and damage < -20,
            "recovery": reduction(0.85, 0.95) > 40,
        },
        control=40,
    )
