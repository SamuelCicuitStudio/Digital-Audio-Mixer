# SPDX-License-Identifier: MIT
"""Spectral estimation, masking and display fixtures. Separate state per effect."""

import math

import numpy as np
from scipy import signal

from .common import SEED, db, record, rms, snr


def clean_up(x, n, speech):
    hop = n // 2
    window = np.sqrt(signal.windows.hann(n, sym=False))
    out = np.zeros_like(x)
    noise = np.zeros(n // 2 + 1)
    for j, start in enumerate(range(0, len(x) - n + 1, hop)):
        z = np.fft.rfft(x[start : start + n] * window)
        power = abs(z) ** 2
        if j < 8:
            noise += (power - noise) / (j + 1)
        else:
            # Slow tracking, with a freeze on likely signal bins.
            noise += 0.025 * (power - noise) * (power < 2.5 * noise)
        mask = np.clip(1 - 1.6 * noise / (power + 1e-15), 0.12, 1)
        if speech:
            # A presence contour after masking, with rumble attenuation.
            mask[:3] *= 0.12
            mask[48:128] *= 1.08
            mask[200:] *= 0.55
        out[start : start + n] += window * np.fft.irfft(z * mask, n)
    return out


def trials(fs):
    n = 1024 * (fs // 48000)
    hop = n // 2
    bins = n // 2 + 1
    fft_cost = 2 * n * int(math.log2(n))
    traffic = 4 * n * int(math.log2(n))
    t = np.arange(fs) / fs
    rng = np.random.default_rng(SEED + 1 + fs)
    voiced = sum(np.sin(2 * np.pi * 187.5 * k * t) / k for k in range(1, 18))
    active = np.where(
        (t > 0.12) & (t < 0.85), 0.18 * (0.7 + 0.3 * np.sin(2 * np.pi * 5 * t)), 0
    )
    target = voiced * active
    noisy = target + rng.normal(0, 0.035, fs)
    for speech in (False, True):
        mixture = noisy + 0.09 * np.cos(2 * np.pi * 50 * t) if speech else noisy
        result = clean_up(mixture, n, speech)
        region = slice(fs // 4, fs * 3 // 4)
        before = snr(target[region], mixture[region])
        after = snr(target[region], result[region])
        residual = db(rms(result[int(0.9 * fs) : int(0.96 * fs)]))
        count = 2 * n + 2 * fft_cost + (12 if speech else 10) * bins
        yield record(
            "speech_enhancement" if speech else "denoise",
            fs,
            n,
            count,
            6 * n + 3 * bins,
            traffic * 2 + 8 * n + 6 * bins,
            {
                "noisy_snr_db": before,
                "processed_snr_db": after,
                "residual_dbfs": residual,
                "training_frames": 8,
            },
            {
                "improved_snr": after > before + 2,
                "finite": np.all(np.isfinite(result)),
                "bounded": max(abs(result)) < 1,
            },
            hop=hop,
            control=24 * bins,
        )

    # Independent forward FFT, smoothed display and integrating analyzer.
    hop = n // 4
    bins = n // 2 + 1
    stages = n.bit_length() - 1
    fft_cost = 2 * n * stages
    traffic = 4 * n * stages
    window = signal.windows.hann(n, sym=False)
    tone = 0.5 * np.sin(2 * np.pi * 32 * fs / n * t)
    z = np.fft.rfft(tone[:n] * window)
    mag = abs(z) * 2 / window.sum()
    peak = int(np.argmax(mag))
    level = db(mag[peak])
    leak = db(max(np.r_[mag[: peak - 1], mag[peak + 2 :]]) / mag[peak])
    base = n + fft_cost + 3 * bins
    yield record(
        "fft",
        fs,
        n,
        base,
        4 * n,
        traffic + 3 * n,
        {
            "peak_bin": peak,
            "amplitude_dbfs": level,
            "outside_main_lobe_db": leak,
            "centre_timestamp_samples": n / 2,
        },
        {
            "amplitude": abs(level - db(0.5)) < 1e-8,
            "index": peak == 32,
            "leakage": leak < -100,
        },
        hop=hop,
    )

    # Latest value mailbox. The display polls only 1/8 of the snapshots.
    value = np.zeros(bins)
    pending = False
    drops = 0
    snapshots = []
    for i, start in enumerate(range(0, fs - n + 1, hop)):
        mag = abs(np.fft.rfft(tone[start : start + n] * window)) * 2 / window.sum()
        value += 0.25 * (mag - value)
        drops += int(pending)
        pending = True
        if i % 8 == 7:
            snapshots.append((start + n // 2, value[peak]))
            pending = False
    t90 = next(tag for tag, v in snapshots if v >= 0.45)
    yield record(
        "spectrum_display",
        fs,
        t90 + n // 2,
        base + bins,
        4 * n + 2 * bins,
        traffic + 3 * n + 3 * bins,
        {
            "updates": len(snapshots),
            "replaced": drops,
            "final_amplitude_dbfs": db(snapshots[-1][1]),
        },
        {"slow_reader": drops > 0, "settled": abs(snapshots[-1][1] - 0.5) < 1e-6},
        hop=hop,
    )

    # Integrate RMS power in the nominal 1.6 kHz third-octave region.
    f = np.fft.rfftfreq(n, 1 / fs)
    keep = (f >= 1600 * 2 ** (-1 / 6)) & (f < 1600 * 2 ** (1 / 6))
    pack = 8
    powers = []
    for j in range(pack):
        block = tone[j * hop : j * hop + n]
        spec = np.fft.rfft(block * window)
        powers.append(2 * np.sum(abs(spec[keep]) ** 2) / (n * np.sum(window**2)))
    integrated = db(np.sqrt(np.mean(powers)))
    actual = db(0.5 / math.sqrt(2))
    yield record(
        "audio_analyzer",
        fs,
        n + (pack - 1) * hop,
        base + bins,
        4 * n + bins + pack,
        traffic + 3 * n + 2 * bins,
        {
            "band_rms_dbfs": integrated,
            "error_db": integrated - actual,
            "integration_hops": pack,
        },
        {"calibrated_tone": abs(integrated - actual) < 1e-8},
        hop=hop,
    )
