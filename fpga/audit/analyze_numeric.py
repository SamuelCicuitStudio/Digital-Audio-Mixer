# SPDX-License-Identifier: MIT
"""Extract signal measurements from Verilog output. No audio hardware required."""

import hashlib
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from numeric import POINTS, RATES, SCALE, N, cases, codes
from scipy import signal
from scipy.io import wavfile


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rms(x):
    return float(np.sqrt(np.mean(np.square(np.asarray(x, float)))))


def db(x):
    return None if x == 0 else round(float(20 * np.log10(x)), 5)


def harmonics(y, b):
    # All tones are periodic on this FFT grid. Include DC separately.
    y = np.asarray(y[-N:], float)
    spectrum = np.fft.rfft(y) / N
    power = abs(spectrum) ** 2
    power[1:-1] *= 2
    distortion = sum(power[k * b] for k in range(2, 11) if k * b < N // 2)
    carrier = power[b]
    power[b] = 0
    power[0] = 0
    return {
        "thd_2_to_10_in_band_dbc": db(np.sqrt(distortion / carrier)),
        "thdn_dbc": db(np.sqrt(power.sum() / carrier)),
        "fundamental_rms_dbfs": db(np.sqrt(carrier) / SCALE),
        "dc_codes": round(float(np.mean(y)), 6),
    }


def ideal_chain(fs):
    # Independent tangent-domain transfer, double precision, no LUT or fixed-point rounds.
    p = np.exp(-2 * np.pi * 10 / fs)
    rows = [[(1 + p) / 2, -(1 + p) / 2, 0, 1, -p, 0]]
    for mode, f, q, g in [
        ("high", 65, 2**-0.5, 0),
        *(("bell", f, q, g) for f, g, q in POINTS),
        ("low", 18000, 2**-0.5, 0),
    ]:
        t = np.tan(np.pi * f / fs)
        a = 10 ** (g / 40)
        denom = [1 + t * t + t / (q * a), 2 * t * t - 2, 1 + t * t - t / (q * a)]
        num = {
            "low": [t * t, 2 * t * t, t * t],
            "high": [1, -2, 1],
            "bell": [1 + t * t + a * t / q, 2 * t * t - 2, 1 + t * t - a * t / q],
        }[mode]
        rows.append(np.asarray(num + denom) / denom[0])
    return np.array(rows)


def response(rows, fs, axis):
    f = np.geomspace(20, 20000, 900)
    omega = 2 * np.pi * f / fs
    y = rows["eq-impulse"][:, 0] / (0.25 * SCALE)
    h = signal.freqz(y, worN=omega)[1]
    reference = signal.sosfreqz(ideal_chain(fs), worN=omega)[1]
    mag = 20 * np.log10(abs(h))
    phase = np.unwrap(np.angle(h))
    delay = -np.gradient(phase, omega) / fs * 1e6
    for ax, v in zip(axis, [mag, np.degrees(phase), delay], strict=True):
        ax.semilogx(f, v, label=f"{fs // 1000} kHz", linewidth=1.5)
    return {
        "impulse_peak_index": int(np.argmax(abs(y))),
        "tail_peak_codes": int(max(abs(rows["eq-impulse"][-256:, 0]))),
        "max_error_db_20_to_20000": round(
            float(max(abs(mag - 20 * np.log10(abs(reference))))), 6
        ),
        "samples": [
            [
                int(hz),
                *[
                    round(float(np.interp(hz, f, v)), 4)
                    for v in (mag, np.degrees(phase), delay)
                ],
            ]
            for hz in (50, 100, 500, 1000, 5000, 10000, 18000)
        ],
    }


def dynamics(rows, fs):
    out = {}
    for knee in (0, 6):
        v = rows[f"curve-{knee}"][:, 0].reshape(-1, 16)[:, -1]
        x = np.arange(-72, 0, 1.0)
        y = 20 * np.log10(v / SCALE)
        target = x - 0.75 * np.maximum(x + 18, 0) - np.maximum(-48 - x, 0)
        if knee:
            for center, sign, slope in [(-18, 1, 0.75), (-48, -1, 1)]:
                delta = sign * (x - center)
                idx = abs(delta) < 3
                target[idx] = x[idx] - slope * (delta[idx] + 3) ** 2 / 12
        out[f"knee_{knee}_db"] = {
            "fit_compression_ratio": round(
                float(1 / np.polyfit(x[-13:], y[-13:], 1)[0]), 4
            ),
            "fit_expansion_ratio": round(float(np.polyfit(x[6:21], y[6:21], 1)[0]), 4),
            "error_db_for_input_ge_minus60": round(
                float(max(abs(y[12:] - target[12:]))), 4
            ),
            "gain_at_threshold_db": round(float(y[-18] + 18), 4),
        }
    g = rows["gate"][:, 1].reshape(4, -1)
    closed = np.flatnonzero(g[1] < 32768)[0]
    off = np.flatnonzero(g[1] == 0)[0]
    on = np.flatnonzero(g[3] == 32768)[0]
    if closed != round(0.001 * fs) or g[2].max() != 0:
        raise AssertionError("gate hysteresis")
    out["gate"] = {
        "hold_samples": int(closed),
        "close_ms": round((off - closed + 1) * 1000 / fs, 5),
        "open_ms": round((on + 1) * 1000 / fs, 5),
    }
    for kind in ["peak", "rms"]:
        a, b, c = rows["compress-" + kind][:, 1].reshape(3, -1)
        out[kind] = {
            "first_attack_offset": int(np.flatnonzero(b < a[-1])[0]),
            "settled_attack_samples": int(np.flatnonzero(b == b[-1])[0] + 1),
            "release_start_offset": int(np.flatnonzero(c > b[-1])[0]),
            "release_complete_samples": int(np.flatnonzero(c == 32768)[0] + 1),
            "max_reduction_db": db(32768 / min(b)),
        }
    for mode in ("agc", "alc"):
        automatic = (rows[mode][:, 4].astype(int) & 131071).reshape(5, -1)
        if (
            automatic.max() > 65536
            or np.ptp(automatic[-1, -256:])
            or np.ptp(automatic[0])
        ):
            raise AssertionError("silence drift")
        out[mode] = {
            "min": int(automatic.min()),
            "max": int(automatic.max()),
            "quiet_last_gain": int(automatic[-1, -1]),
            "last_256_span": int(np.ptp(automatic[-1, -256:])),
        }
    lim = rows["limiter"]
    if max(abs(lim[:, 0])) > 4194304:
        raise AssertionError("sample ceiling")
    out["limiting"] = {
        "sample_peak": int(max(abs(lim[:, 0]))),
        "active_samples": int(np.sum((lim[:, 4].astype(int) & 262144) != 0)),
        "fourfold_reconstruction_peak": round(
            float(max(abs(signal.resample_poly(lim[:, 0], 4, 1)))), 3
        ),
    }
    for hz in (400, 6500):
        levels = rows[f"sibilance-{hz}"][:, 1]
        out[f"deess_{hz}_db"] = db(np.mean(levels[len(levels) // 2 :]) / 32768)
    if out["deess_6500_db"] >= out["deess_400_db"]:
        raise AssertionError("selectivity")
    out["combined_min_max_gain"] = [
        int(fn(rows["simultaneous"][:, 1])) for fn in (min, max)
    ]
    return out


def analyze(fs, rows, axis):
    spectra = {}
    for name, block in rows.items():
        y = block[:, 0]
        if name.startswith("flat"):
            spectra[name] = harmonics(y, int(name.split("-")[1]))
        elif name == "eq-tone":
            spectra[name] = harmonics(y, 83)
        elif name.endswith("two-tone"):
            a = abs(np.fft.rfft(y[-N:]))
            spectra[name] = {
                "third_order_dbc": db(
                    np.hypot(a[231], a[309]) / np.hypot(a[257], a[283])
                )
            }
    if rows["silence"][:, 0].any():
        raise AssertionError("nonzero silence")
    diff = {}
    for name, _, x in cases(fs):
        y = rows[name][:, 0]
        if name.startswith("flat") or name == "polarity":
            expected = x * SCALE * (-0.5 if name == "polarity" else 1)
        elif name.startswith("eq-"):
            expected = signal.sosfilt(ideal_chain(fs), codes(x).astype(float))
        else:
            continue
        error = rms(y - expected)
        diff[name] = {
            "max_codes": round(float(max(abs(y - expected))), 5),
            "rms_codes": round(error, 6),
            "signal_to_error_db": db(rms(expected) / error) if error else None,
            "error_dbfs": db(error / SCALE),
        }
    return {
        "independent_float_comparison": diff,
        "spectral": spectra,
        "silence_peak_codes": 0,
        "dynamics": dynamics(rows, fs),
        "response": response(rows, fs, axis),
        "double_trim_peak_codes": int(max(abs(rows["bounded"][:, 0]))),
        "flat_minus110_nonzero_samples": int(
            np.count_nonzero(rows["flat-479--110"][:, 0])
        ),
    }


def main(path, output):
    cfg = json.loads((path / "cases.json").read_bytes())
    if cfg["smoke"] or cfg["sha256"] != digest(path / "stimulus.txt"):
        raise ValueError("test input")
    data = np.loadtxt(path / "measured.txt", dtype=np.float64)
    end = f"PASS numeric profiles={len(cfg['profiles'])} samples={len(data)} clocks=199"
    log = (path / "numerical.log").read_text().splitlines()
    if end not in log or any("FAIL" in s for s in log):
        raise ValueError("missing result")
    records = {fs: {} for fs in RATES}
    i = 0
    for fs, name, n in cfg["profiles"]:
        records[fs][name] = data[i : i + n]
        i += n
    if i != len(data) or data.shape[1] != 5:
        raise ValueError("missing data")
    result = {
        "simulator": (path / "version").read_text().strip(),
        "result": end,
        "scope": "Digital mono strip in isolation. PCM codes. RMS relative to peak full scale. No analog or true-peak qualification.",
        "fft": "4096 samples, rectangular coherent window, THD sums harmonics 2 to 10 below Nyquist, exclude DC. Null denotes no measurable error.",
        "response_columns": ["Hz", "dB", "phase_deg_unwrapped", "group_delay_us"],
        "input_sha256": cfg["sha256"],
        "output_sha256": digest(path / "measured.txt"),
        "source_sha256": {
            f: d
            for d, f in (
                line.split() for line in (path / "inputs").read_text().splitlines()
            )
        },
        "rates": {},
    }
    fig, axis = plt.subplots(3, 1, figsize=(9, 7), sharex=True, layout="constrained")
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["svg.hashsalt"] = "betty"
    for fs, rows in records.items():
        result["rates"][fs] = analyze(fs, rows, axis)
        print(
            fs,
            result["rates"][fs]["response"]["max_error_db_20_to_20000"],
            result["rates"][fs]["dynamics"]["gate"],
        )
    axis[0].legend(ncols=3, loc="lower right")
    for a, title in zip(
        axis, ("Magnitude (dB)", "Phase (degrees)", "Group delay (µs)"), strict=True
    ):
        a.grid(alpha=0.22)
        a.set_ylabel(title)
    axis[2].set_xlabel("Frequency (Hz)")
    axis[2].set_yscale("symlog", linthresh=50)
    fig.suptitle("BETTY    /    Mono strip    •    Eight bands and cut filters")
    output.mkdir(parents=True, exist_ok=True)
    fig.savefig(output / "response.svg", metadata={"Date": None})
    svg = output / "response.svg"
    lines = svg.read_text(encoding="utf8").splitlines()
    svg.write_text(
        "".join(x.rstrip() + "\n" for x in lines), encoding="utf8", newline="\n"
    )
    (output / "numeric.json").write_text(
        json.dumps(result, allow_nan=False, indent=2) + "\n",
        encoding="ascii",
        newline="\n",
    )
    pieces = []
    for name, _, x in cases(48000):
        if name in ("eq-voice", "eq-noise", "simultaneous", "eq-sweep"):
            block = np.stack((codes(x), records[48000][name][:, 0]), axis=1)
            pieces.extend([block, np.zeros((2400, 2))])
    wavfile.write(
        output / "digital-ab.wav", 48000, (np.concatenate(pieces).astype(np.int32) << 8)
    )
    print(end)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
