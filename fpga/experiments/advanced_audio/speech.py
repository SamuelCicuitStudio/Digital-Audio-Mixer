# SPDX-License-Identifier: MIT
"""Listening probes for the proposed conference uplink. No device access."""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from scipy import signal
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from reference_models.optional.spectral import clean_up

SOURCES = {
    "5703-47212-0000": "a284612b46af0535f7e1873758c4387bb8369f6dbbe192ffdec1f171108f98dd",
    "3436-172162-0000": "780e482b52f2c8a500356babf60178ce005449cc171a8537eb3ef2961eb3e855",
}
FS, HOP, PARTS = 48000, 256, 20
COUNT = 14 * FS
N = HOP * 2
OUTPUT = ROOT / "reports/audio_quality/conference.json"


def level(x):
    return np.sqrt(np.mean(np.square(x)) + 1e-20)


def ratio(x, y):
    return round(float(20 * np.log10(level(x) / level(y))), 2)


def recording(cache, name, fetch):
    path = cache / (name + ".ogg")
    if fetch and not path.exists():
        with urlopen(
            "https://librosa.org/data/audio/" + path.name, timeout=30
        ) as stream:
            data = stream.read(2_000_000)
        if hashlib.sha256(data).hexdigest() != SOURCES[name]:
            raise ValueError("Unexpected recording " + name)
        path.write_bytes(data)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCES[name]:
        raise ValueError("Cache mismatch " + name)
    pcm = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-i",
            str(path),
            "-ac",
            "1",
            "-ar",
            str(FS),
            "-f",
            "f32le",
            "-",
        ]
    )
    x = np.frombuffer(pcm, "<f4")[:COUNT].astype(float)
    assert len(x) == COUNT
    return x * (0.06 / level(x))


def room(seed, decay, delay, amplitude):
    """Direct arrival plus discrete reflections and a decaying, bandlimited tail."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(FS * decay)) / FS
    tail = signal.lfilter([0.16], [1, -0.84], rng.normal(size=len(t))) * 10 ** (
        -3 * t / decay
    )
    tail[: int(FS * 0.012)] = 0
    h = tail * (0.55 / np.linalg.norm(tail))
    for ms, gain in [(0, 1), (4.6, -0.28), (10.3, 0.16), (25, -0.12)]:
        h[round(ms * FS / 1000)] += gain
    return np.pad(h * amplitude, (round(delay * FS), 0))


def cancel(ref, mic, dual=True):
    """Partitioned NLMS. One causality projection per hop, no access to clean voice."""
    bins = HOP + 1
    history = np.zeros((PARTS, bins), complex)
    weights = np.zeros_like(history)
    foreground = weights.copy()
    score_a = score_b = 0.0
    fade = np.arange(1, HOP + 1) / HOP
    output = np.empty_like(mic)
    ref = np.pad(ref, (HOP, 0))
    hold = 0
    changes = []
    for block, start in enumerate(range(0, len(mic), HOP)):
        sl = slice(start, start + HOP)
        history[1:] = history[:-1]
        history[0] = np.fft.rfft(ref[start : start + N])
        estimate = np.fft.irfft((weights * history).sum(axis=0), N)[HOP:]
        error = mic[sl] - estimate
        if dual:
            # Learn in the background. Only copy a better model, blending the transition.
            main = np.fft.irfft((foreground * history).sum(axis=0), N)[HOP:]
            old = mic[sl] - main
            score_a = 0.92 * score_a + 0.08 * (old @ old)
            score_b = 0.92 * score_b + 0.08 * (error @ error)
            promote = score_b < 0.93 * score_a and error @ error < old @ old
            if promote:
                foreground[:] = weights
                score_a = score_b
            changes.append(promote)
            output[sl] = old + fade * (error - old) if promote else old
        else:
            output[sl] = error
            # Residual energy alone confuses room changes with local speech.
            if block > 90 and error @ error > 0.42 * (estimate @ estimate) + HOP * 1e-6:
                hold = 10
            changes.append(hold == 0)
            if hold:
                hold -= 1
                continue
        e = np.fft.rfft(np.pad(error, (HOP, 0)))
        norm = np.sum(abs(history) ** 2, axis=0) + 0.002
        if dual:
            norm += 4 * abs(e) ** 2 + 0.02
        weights += 0.58 * history.conj() * (e / norm)
        p = block % PARTS
        h = np.fft.irfft(weights[p], N)
        h[HOP:] = 0
        weights[p] = np.fft.rfft(h)
    assert np.isfinite(output).all()
    return output, np.asarray(changes)


def late_mask(x):
    """Exploratory late energy mask. Attenuation alone can damage the voice."""
    n = 1024
    w = np.sqrt(signal.windows.hann(n, sym=False))
    out = np.zeros_like(x)
    history = np.zeros((4, n // 2 + 1))
    past = np.zeros(n // 2 + 1)
    for j, i in enumerate(range(0, len(x) - n + 1, n // 2)):
        z = np.fft.rfft(x[i : i + n] * w)
        p = abs(z) ** 2
        past = 0.7 * past + 0.3 * history[j % 4]
        history[j % 4] = p
        mask = np.clip(1 - 0.07 * past / (p + 1e-12), 0.4, 1)
        out[i : i + n] += w * np.fft.irfft(z * mask, n)
    return out


def feedback(voice):
    # Recreate the S029 decision rule. Include a rising musical tone as a trap.
    hop, size, n = 480, 1920, 2048
    window = signal.windows.hann(size, sym=False)

    def detect(x):
        prev = -1
        prev_amp = streak = 0
        for end in range(size, len(x) + 1, hop):
            a = abs(np.fft.rfft(x[end - size : end] * window, n))
            k = int(a[1:].argmax() + 1)
            amp = a[k] * 4 / size
            narrow = a[k] ** 2 > 0.45 * (a @ a)
            streak = streak + 1 if k == prev and amp > 1.16 * prev_amp and narrow else 0
            if streak >= 3 and amp > 0.003:
                offset = 0.0
                if 0 < k < n // 2:
                    left, mid, right = np.log(a[k - 1 : k + 2] + 1e-14)
                    offset = np.clip(
                        0.5 * (left - right) / (left - 2 * mid + right), -0.5, 0.5
                    )
                return {
                    "decision_ms": end * 1000 / FS,
                    "centre_hz": k * FS / n,
                    "refined_hz": round(float((k + offset) * FS / n), 3),
                }
            prev, prev_amp = k, amp
        return None

    t = np.arange(FS) / FS
    result = {"narration": detect(voice)}
    for f in (315, 997, 1500, 3173):
        tone = np.sin(2 * np.pi * f * t)
        mix = voice[FS : 2 * FS] * 0.25 + tone * np.minimum(0.3, 0.001 * 10 ** (9 * t))
        d = detect(mix)
        if d:
            for key in ["centre_hz", "refined_hz"]:
                b, a = signal.iirnotch(d[key], 20, FS)
                d[key + "_tone_rejection_db"] = ratio(
                    tone[FS // 2 :], signal.lfilter(b, a, tone)[FS // 2 :]
                )
        result[f"growth_{f}_hz"] = d
    result["sustained_note"] = detect(0.12 * tone)
    result["musical_crescendo"] = detect(0.1 * np.minimum(1, 10 ** (8 * t - 2)) * tone)

    # A closed loop can settle into a sustained howl. Compare the decision
    # against a manually selected cut, without playing the unstable waveform.
    def loop(freq, gain, notch=None, start=0):
        b, a = signal.iirpeak(freq, 15, FS)
        if notch is not None:
            bn, an = signal.iirnotch(notch, 20, FS)
        z1, z2 = np.zeros(2), np.zeros(2)
        last = np.zeros(hop)
        trace = []
        for j in range(200):
            pos = j * hop
            x = voice[FS + pos : FS + pos + hop] * 0.10 + gain * last
            if notch is not None and j >= start:
                x, z2 = signal.lfilter(bn, an, x, zi=z2)
            y = 0.5 * np.tanh(2 * x)
            last, z1 = signal.lfilter(b, a, y, zi=z1)
            trace.append(y)
        return np.concatenate(trace)

    for freq, gain in [(1000, 0.85), (1000, 1.35), (3200, 1.35)]:
        raw = loop(freq, gain)
        d = detect(raw)
        tail = slice(-FS // 2, None)
        test = {
            "decision": d,
            "last_half_second_dbfs": ratio(raw[tail], np.ones(FS // 2)),
            "manual_reduction_db": ratio(raw[tail], loop(freq, gain, freq)[tail]),
        }
        if d:
            # Ten additional ms from the decision to applying a fixed centre.
            y = loop(freq, gain, d["refined_hz"], round(d["decision_ms"] / 10) + 1)
            test["suggested_reduction_db"] = ratio(raw[tail], y[tail])
        result[f"loop_{freq}_{gain}"] = test
    return result


def measure(cache, fetch, listen):
    far, second = (recording(cache, n, fetch) for n in SOURCES)
    rng = np.random.default_rng(129)
    noise = rng.normal(0, 0.0002, COUNT)
    near = np.zeros(COUNT)
    double = slice(6 * FS, 9 * FS)
    near[double] = second[2 * FS : 5 * FS]
    before, after = slice(3 * FS, 6 * FS), slice(11 * FS, 14 * FS)
    aec = {}
    for name, decay, ppm, change in [
        ("small", 0.22, 0, False),
        ("long", 0.65, 0, False),
        ("drift", 0.22, 100, False),
        ("move", 0.22, 0, True),
    ]:
        t = np.arange(COUNT)
        source = np.interp(t * (1 + ppm / 1e6), t, far) if ppm else far
        echo = signal.fftconvolve(source, room(71, decay, 0.008, 0.45))[:COUNT]
        if change:
            echo[10 * FS :] = signal.fftconvolve(source, room(72, decay, 0.011, 0.40))[
                10 * FS : COUNT
            ]
        mic = echo + near + noise
        y, changes = cancel(far, mic)
        aec[name] = {
            "decay_ms": round(decay * 1000),
            "drift_ppm": ppm,
            "erle_3_6_db": ratio(echo[before], y[before]),
            "erle_11_14_db": ratio(echo[after], y[after]),
            "near_vs_residual_6_9_db": ratio(near[double], (y - near)[double]),
            "promotions": int(changes.sum()),
            "erle_10_11_db": ratio(echo[10 * FS : 11 * FS], y[10 * FS : 11 * FS]),
        }
        if change:
            baseline, _ = cancel(far, mic, False)
            aec[name]["single_filter_11_14_db"] = ratio(echo[after], baseline[after])
            if listen:
                save(cache, "moved-single", baseline)
                save(cache, "moved-dual", y)
        if name == "small" and listen:
            # Separate files at the same gain. Their positions are aligned for A/B.
            save(cache, "echo-mic", mic)
            save(cache, "echo-processed", y)
    dry = second.copy()
    dry[: FS // 2] = 0
    fan = rng.normal(0, 0.012, COUNT) + 0.018 * np.sin(
        2 * np.pi * 120 * np.arange(COUNT) / FS
    )
    mixed = dry + fan
    clean = clean_up(mixed, 1024, False)
    region = slice(FS, -FS // 2)
    wet = signal.fftconvolve(dry, room(91, 0.55, 0, 1))[:COUNT]
    late = late_mask(wet)
    if listen:
        for name, x in [
            ("fan-mic", mixed),
            ("fan-processed", clean),
            ("room-mic", wet),
            ("room-processed", late),
        ]:
            save(cache, name, x)
        (cache / "listen.html").write_bytes(
            Path(__file__).with_name("listen.in").read_bytes()
        )
    return {
        "scope": "Floating point, two recorded narrators, simulated rooms. No hardware.",
        "recordings_sha256": SOURCES,
        "sample_rate": FS,
        "partition_samples": HOP,
        "partitions": PARTS,
        "aec": aec,
        "feedback": feedback(far),
        "noise_snr_db": [ratio(dry[region], (x - dry)[region]) for x in (mixed, clean)],
        "room_direct_to_error_db": [
            ratio(dry[region], (x - dry)[region]) for x in (wet, late)
        ],
    }


def save(cache, name, x):
    assert np.max(abs(x)) < 2
    wavfile.write(cache / (name + ".wav"), FS, np.rint(x * 16000).astype("<i2"))


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--cache", type=Path, default=ROOT / "build/advanced-audio")
    args.add_argument("--fetch", action="store_true")
    args.add_argument("--listen", action="store_true")
    args.add_argument("--write", action="store_true")
    options = args.parse_args()
    options.cache.mkdir(exist_ok=True, parents=True)
    result = measure(options.cache, options.fetch, options.listen)
    if options.write:
        OUTPUT.write_text(
            json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf8"
        )
    else:
        assert result == json.loads(OUTPUT.read_text(encoding="utf8")), result
    print("Recorded speech probes", json.dumps(result, indent=2))
