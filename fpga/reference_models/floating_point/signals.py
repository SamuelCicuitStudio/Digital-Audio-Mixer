# SPDX-License-Identifier: MIT
"""Stimuli at 96 kHz and a separate double-precision gain reference."""

import numpy as np
from scipy import signal


def waveforms(seed, count=1024):
    t = np.arange(count) / 96_000
    white = np.random.default_rng(seed).standard_normal(count)
    # Finite record pink-like stimulus. Limit DC and shape amplitudes by 1/sqrt(f).
    spectrum = np.fft.rfft(white)
    spectrum[0] = 0
    spectrum[1:] /= np.sqrt(np.arange(1, len(spectrum)))
    pink = np.fft.irfft(spectrum, n=count)
    for data in (
        np.sin(2 * np.pi * 997 * t),
        signal.chirp(t, 20, t[-1], 40_000),
        white,
        pink,
        signal.unit_impulse(count),
        np.heaviside(t - t[count // 2], 1),
    ):
        yield np.rint(data / max(abs(data)) * (2**23 - 1)).astype(int).tolist()


def gain_reference(sample, coefficient):
    scaled = float(sample) * (coefficient / 32768.0)
    return int(np.clip(np.rint(scaled), -(2**23), 2**23 - 1))
