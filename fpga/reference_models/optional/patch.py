# SPDX-License-Identifier: MIT
"""Offline sample contract for the optional single-server effect scheduler."""

import numpy as np


def patch(inputs, send, effect, *, insert=None, mix=0.5, valid=None):
    """Exercise a one-frame compute/return boundary on ideal float waveforms.

    inputs is [voice, sample]. A direct insert replaces one voice. A send
    reads the original sources and adds a wet return only to the sum.
    A failed or absent return leaves every dry contribution available.
    """
    if inputs.ndim != 2 or not 0 <= mix <= 1 or not np.isfinite(inputs).all():
        raise ValueError("inputs")
    n = inputs.shape[1]
    if insert is None:
        coeffs = np.asarray(send)
        if coeffs.shape != (len(inputs),) or not np.isfinite(coeffs).all():
            raise ValueError("send")
        source = coeffs @ inputs
    else:
        if send is not None or type(insert) is not int or not 0 <= insert < len(inputs):
            raise ValueError("insert")
        source = inputs[insert]
    wet = effect(source.copy())
    if wet.shape != (n,):
        raise ValueError("return size")
    ready = np.isfinite(wet)
    if valid is not None:
        if valid.shape != (n,) or valid.dtype != bool:
            raise ValueError("validity")
        ready &= valid
    main = np.sum(inputs, axis=0)
    if insert is not None:
        wet = wet - source
    main += mix * np.where(ready, wet, 0)
    return np.r_[0.0, main[:-1]]


def checks(fs):
    period = fs // 8
    n = 3 * period + 4
    source = np.zeros((2, n))
    source[0, 0] = 0.5
    source[1, 1] = -0.25

    def echo(samples):
        tail = np.zeros_like(samples)
        for start in range(period, n, period):
            end = min(n, start + period)
            prior = slice(start - period, end - period)
            tail[start:end] = samples[prior] + 0.5 * tail[prior]
        return tail

    direct = patch(source, None, echo, insert=0, mix=1.0)
    parallel = patch(source, [0.5, 0.25], echo, mix=0.5)
    ok = np.ones(n, dtype=bool)
    ok[period:] = False
    fallback = patch(source, [0.5, 0.25], echo, mix=0.5, valid=ok)
    dry = np.r_[0, source.sum(axis=0)[:-1]]
    expected_insert = np.zeros(n)
    expected_insert[2] = -0.25
    expected_sum = dry.copy()
    for tap in range(1, 4):
        k = tap * period + 1
        scale = 0.5 ** (tap - 1)
        expected_insert[k] = 0.5 * scale
        expected_sum[k : k + 2] = np.array([0.125, -0.03125]) * scale
    if not np.array_equal(direct, expected_insert) or not np.array_equal(
        parallel, expected_sum
    ):
        raise ValueError("echo routing")
    if not np.array_equal(fallback, dry):
        raise ValueError("dry fallback")
    return {
        "frames_per_case": n,
        "dry_latency": 1,
        "first_wet_sample": period + 1,
        "cases": ["single_voice_insert", "two_voice_send", "late_return_dry_fallback"],
        "scope": "Floating-point one-frame scheduler model. No RTL effect path.",
    }
