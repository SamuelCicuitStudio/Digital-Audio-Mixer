# SPDX-License-Identifier: MIT
"""Normalize, check the quantized denominator and encode feedback with its sign."""

import numpy as np
from scipy import signal

SCALE = 1 << 29


def quantize(values):
    words = [round(float(value) * SCALE) for value in values]
    if any(not -(2**31) <= x < 2**31 for x in words):
        raise ValueError("Outside signed Q3.29 range")
    return words


def section(b, a):
    if len(b) != 3 or len(a) != 3:
        raise ValueError("Expected one second-order section")
    if a[0] == 0:
        raise ValueError("Zero a0")
    words = quantize(np.r_[b, -np.asarray(a[1:])] / a[0])
    # Jury conditions for z^2 - feedback[0] z - feedback[1], in integer codes.
    if abs(words[4]) >= SCALE or SCALE - words[4] <= abs(words[3]):
        raise ValueError("Unstable quantized poles")
    radius = float(max(abs(np.roots([SCALE, -words[3], -words[4]]))))
    if not radius < 1.0:
        raise ValueError("Unstable quantized poles")
    return words, radius


def design(rate, hz, kind):
    b, a = signal.butter(2, hz, btype=kind, fs=rate)
    words, radius = section(b, a)
    # A symmetric Butterworth numerator can enforce unity or zero at DC exactly.
    if kind == "lowpass":
        words[1] = SCALE - words[3] - words[4] - words[0] - words[2]
    elif kind == "highpass":
        words[1] = -words[0] - words[2]
    else:
        raise ValueError("Expected lowpass or highpass")
    if not -(2**31) <= words[1] < 2**31:
        raise ValueError("DC correction outside Q3.29 range")
    return words, radius, b, a
