# SPDX-License-Identifier: MIT
"""Repeatable digital filter checks. No converter, analog path or listening tests."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference_models"))
from fixed_point.filters import ONE, Biquad, Fir
from floating_point.design import design, quantize, section

AMPLITUDE = 1 << 26  # 0.5 of normalized PCM full scale, in Q5.27
RATES = (48000, 96000, 192000)


def run_filter(model, samples, words):
    out = []
    for x in samples:
        y, clipped = model.apply(int(x), words)
        if clipped:
            raise ValueError("Unexpected internal saturation in linear test")
        out.append(y)
    return np.asarray(out)


def compare(measured, reference):
    error = (measured - reference) / 16  # one PCM24 LSB = sixteen internal codes
    return {
        "max_abs_pcm_lsb": round(float(max(abs(error))), 7),
        "rms_pcm_lsb": round(float(np.sqrt(np.mean(error * error))), 7),
    }


def response(rate):
    cases = []
    uncorrected = []
    grid = np.geomspace(5.0, 0.49 * rate, 4096)
    for kind in ("lowpass", "highpass"):
        for freq in (20, 80, 1000, 5000, int(0.2 * rate), int(0.45 * rate)):
            words, radius, b, a = design(rate, freq, kind)
            ideal = signal.freqz(b, a, worN=grid, fs=rate)[1]
            quant = signal.freqz(
                words[:3], [ONE, -words[3], -words[4]], worN=grid, fs=rate
            )[1]
            base = section(b, a)[0]
            original = signal.freqz(
                base[:3], [ONE, -base[3], -base[4]], worN=grid, fs=rate
            )[1]
            uncorrected.append(float(max(abs(ideal - original))))
            delta = float(max(abs(ideal - quant)))
            if not np.isfinite(delta):
                raise ValueError("Invalid frequency response")
            cases.append((radius, delta, kind, freq))
    # Lightly damped cases supplement the Butterworth cutoff sweep.
    for quality in (1, 10, 30, 100):
        b, a = signal.iirpeak(1000, quality, fs=rate)
        words, radius = section(b, a)
        ideal = signal.freqz(b, a, worN=grid, fs=rate)[1]
        quant = signal.freqz(
            words[:3], [ONE, -words[3], -words[4]], worN=grid, fs=rate
        )[1]
        cases.append((radius, float(max(abs(ideal - quant))), "peak", quality))
    worst = max(cases, key=lambda row: row[1])
    return {
        "sections": len(cases),
        "max_pole_radius": round(max(c[0] for c in cases), 12),
        "butterworth_before_dc_adjustment": round(max(uncorrected), 10),
        "butterworth_after_dc_adjustment": round(max(c[1] for c in cases[:12]), 10),
        "worst_complex_error": round(worst[1], 10),
        "worst_case": list(worst[2:]),
    }


def evaluate(rate):
    # Three different probes: finite impulse, mixed tone+sweep and signed sub-LSB.
    n = 4096
    time = np.arange(n) / rate
    src = np.rint(
        AMPLITUDE
        * (
            0.5 * np.sin(2 * np.pi * 997 * time)
            + 0.5 * signal.chirp(time, 40, time[-1], 0.44 * rate)
        )
    ).astype(np.int64)
    impulse = np.zeros(n, dtype=np.int64)
    impulse[0] = AMPLITUDE
    tiny = np.tile([0, 1, 0, -1, 16, -16, 0, 0], n // 8)
    bfir = signal.firwin(8, 0.4)
    fir_words = quantize(bfir)
    words, _, b, a = design(rate, 4200, "lowpass")
    report = {"rate_hz": rate, "sweep": response(rate)}
    for name, samples in (("impulse", impulse), ("tone_chirp", src), ("tiny", tiny)):
        fir = run_filter(Fir(8), samples, fir_words)
        biquad = run_filter(Biquad(), samples, words)
        report[name] = {
            "fir": compare(fir, signal.lfilter(bfir, [1.0], samples)),
            "biquad": compare(biquad, signal.lfilter(b, a, samples)),
        }
    # Keep the full tail long enough for the slowest 20 Hz section.
    tail = np.zeros(rate // 4, dtype=np.int64)
    tail[0] = AMPLITUDE
    report["silence"] = {}
    for cutoff in (20, 80, 4200):
        coeff = design(rate, cutoff, "lowpass")[0]
        peaks = []
        for save in (False, True):
            out = run_filter(Biquad(save), tail, coeff)
            peaks.append(int(max(abs(out[-1024:]))))
        report["silence"][str(cutoff)] = {"plain": peaks[0], "fraction_saved": peaks[1]}
    return report


def study():
    rows = [evaluate(rate) for rate in RATES]
    for row in rows:
        if row["sweep"]["max_pole_radius"] >= 1:
            raise ValueError("Pole at or outside unit circle")
        if any(item["fraction_saved"] for item in row["silence"].values()):
            raise ValueError("Nonzero impulse tail on test profile")
        if row["sweep"]["worst_complex_error"] >= 0.001:
            raise ValueError("Complex response error exceeds study limit")
        for case in ("impulse", "tone_chirp", "tiny"):
            for error in row[case].values():
                if error["max_abs_pcm_lsb"] > 1.0:
                    raise ValueError(
                        f"Exceeded one PCM code on reference case {case}: {row}"
                    )
    return rows


if __name__ == "__main__":
    path = ROOT / "build" / "precision.json"
    path.parent.mkdir(exist_ok=True)
    data = study()
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n")
    for row in data:
        print(row["rate_hz"], row["sweep"], row["tone_chirp"], row["silence"])
