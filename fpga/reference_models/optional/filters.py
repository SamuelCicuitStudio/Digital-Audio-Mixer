# SPDX-License-Identifier: MIT
"""Speaker, dynamics and control studies with repeatable signal references."""

import numpy as np
from scipy import signal

from .common import SEED, db, record, rms


def crossover(fs, kind):
    row = signal.butter(2, 1800, btype=kind, output="sos", fs=fs)
    return np.vstack([row, row])


def trials(fs):
    rng = np.random.default_rng(SEED + fs)
    t = np.arange(fs) / fs
    low, high = (crossover(fs, k) for k in ("lowpass", "highpass"))
    freq = np.geomspace(30, 18000, 2000)
    l, h = [signal.sosfreqz(sos, worN=freq, fs=fs)[1] for sos in (low, high)]
    deviation = np.max(abs(20 * np.log10(abs(l + h))))
    delay = -np.gradient(np.unwrap(np.angle(l + h)), 2 * np.pi * freq / fs)
    yield record(
        "crossover",
        fs,
        int(np.ceil(delay.max())),
        20,
        36,
        16,
        {
            "sum_error_db": deviation,
            "max_group_delay_samples": delay.max(),
            "group_delay_1800_samples": np.interp(1800, freq, delay),
        },
        {"flat_sum": deviation < 1e-7, "causal": delay.min() >= 0},
    )

    x = np.where(t < 0.5, 0.04, 0.6) * np.sin(2 * np.pi * 200 * t) + 0.04 * np.cos(
        2 * np.pi * 8500 * t
    )
    levels = []
    mix = np.zeros(fs)
    for sos in (low, high):
        side = signal.sosfilt(sos, x)
        decay = np.exp(-1 / (fs * 0.005))
        envelope = np.sqrt(signal.lfilter([1 - decay], [1, -decay], side**2))
        gain = np.minimum(1, (0.08 / np.maximum(envelope, 1e-12)) ** 0.75)
        levels.append(gain)
        mix += gain * side
    active = int(0.7 * fs)
    onset = np.flatnonzero(levels[0][fs // 2 :] < 0.5)[0]
    yield record(
        "multiband",
        fs,
        int(np.ceil(delay.max())),
        30,
        46,
        20,
        {
            "low_gain_db": db(np.mean(levels[0][active:])),
            "high_gain_db": db(np.mean(levels[1][active:])),
            "time_to_6db_samples": onset,
            "peak": max(abs(mix)),
        },
        {
            "isolated_low_band": levels[0][-1] < 0.4 and levels[1][-1] > 0.99,
            "bounded": max(abs(mix)) < 1,
        },
        control=64,
    )

    # Model a single smooth, synthetic transducer roll-off. A symmetric FIR
    # equalizes magnitude and adds a known delay. No room measurement implied.
    f = np.linspace(0, 1, 257)

    def simulated(z):
        return 1 - 0.45 * (0.5 - 0.5 * np.cos(np.pi * z))

    taps = 65
    kernel = signal.firwin2(taps, f, 1 / simulated(f))
    omega, response = signal.freqz(kernel, worN=4096)
    uncorrected = simulated(omega / np.pi)
    corrected = abs(response) * uncorrected
    ripple = np.max(abs(20 * np.log10(corrected)))
    yield record(
        "fir_correction",
        fs,
        (taps - 1) // 2,
        taps,
        taps * 2,
        taps * 2 + 1,
        {
            "uncorrected_error_db": -db(uncorrected.min()),
            "max_corrected_error_db": ripple,
            "impulse_peak": np.argmax(abs(kernel)),
        },
        {"response": ripple < 0.1, "linear_phase": np.allclose(kernel, kernel[::-1])},
    )

    # A narrow, growing resonance triggers a bounded notch. A constant pitch
    # alone must not engage it in this fixture.
    hop = fs // 100
    size = 4 * hop
    n = 1 << (size - 1).bit_length()

    def detect(samples):
        previous = None
        streak = 0
        window = signal.windows.hann(size, sym=False)
        for stop in range(size, len(samples) + 1, hop):
            levels = abs(np.fft.rfft(samples[stop - size : stop] * window, n))
            k = np.argmax(levels[1:]) + 1
            amplitude = levels[k] * 4 / size
            narrow = levels[k] ** 2 > 0.45 * np.dot(levels, levels)
            if (
                previous
                and previous[0] == k
                and amplitude > 1.16 * previous[1]
                and narrow
            ):
                streak += 1
            else:
                streak = 0
            if streak >= 3 and amplitude > 0.003:
                return stop, k * fs / n
            previous = k, amplitude
        return None

    note = np.sin(2 * np.pi * 1500 * t)
    noise = rng.normal(0, 0.0001, fs)
    growth = np.minimum(0.4, 0.001 * 10 ** (9 * t)) * note + noise
    found, centre = detect(growth)
    b, a = signal.iirnotch(centre, 20, fs)
    processed = signal.lfilter(b, a, growth[found:])
    attenuation = db(rms(growth[-fs // 4 :]) / rms(processed[-fs // 4 :]))
    false = sum(
        detect(test) is not None for test in (0.1 * note + noise, noise, np.zeros(fs))
    )
    yield record(
        "feedback_suppression",
        fs,
        found,
        size + 2 * n * (n.bit_length() - 1) + 2 * n + 5 * hop,
        5 * n + 12,
        4 * n * (n.bit_length() - 1) + 4 * n + 4 * hop,
        {
            "detected_hz": centre,
            "rejection_db": attenuation,
            "false_alarms_of_3": false,
        },
        {
            "correct_tone": centre == 1500,
            "rejection": attenuation > 40,
            "controls": false == 0,
        },
        hop=hop,
        control=2 * n,
    )

    # Four mics. Normalized estimates share one unit of available gain.
    x = rng.normal(0, 0.0005, (4, fs))
    x[0, : 2 * fs // 3] += 0.2 * np.sin(2 * np.pi * 400 * t[: 2 * fs // 3])
    x[1, fs // 3 :] += 0.2 * np.sin(2 * np.pi * 700 * t[fs // 3 :])
    c = np.exp(-1 / (0.012 * fs))
    energy = signal.lfilter([1 - c], [1, -c], x * x, axis=1)
    weights = energy / np.maximum(1e-12, energy.sum(axis=0))
    transition = np.flatnonzero(weights[1, 2 * fs // 3 :] > 0.9)[0]
    split = weights[:2, fs // 2]
    yield record(
        "automix",
        fs,
        0,
        20,
        16,
        8,
        {
            "handover_90_samples": transition,
            "sum_error": np.max(abs(weights.sum(axis=0) - 1)),
            "shared_first": split[0],
            "shared_second": split[1],
            "quiet_gain_db": db(weights[3, fs // 2]),
        },
        {
            "simultaneous": np.max(abs(split - 0.5)) < 0.03,
            "transfer": weights[1, -1] > 0.99,
            "quiet": weights[3, fs // 2] < 0.01,
        },
        control=32,
    )
