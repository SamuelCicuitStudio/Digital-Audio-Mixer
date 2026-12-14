# SPDX-License-Identifier: MIT
"""Compare the continuous magnitude screen to sampled checks and a tangent model."""

import argparse
import hashlib
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path("reference_models").resolve()))
from eq_precision import SCREEN, screen
from floating_point.mono import SCALE, Bell

WIDER = Fraction(10232929, 10000000)


def response(points, fs, hz):
    # Independent prewarped analog target plus complex evaluation of stored rows.
    z = np.exp(-2j * np.pi * hz / fs)
    db = np.zeros_like(hz, dtype=float)
    for p in points:
        v = np.tan(np.pi * hz / fs) / np.tan(np.pi * p.hz / fs)
        a = 10 ** (p.db / 40)
        t = (1 - v * v) ** 2
        target = (t + (v * a / p.q) ** 2) / (t + (v / (a * p.q)) ** 2)
        b, c, d, f, g = np.asarray(p.row(fs)) / SCALE
        value = (b + c * z + d * z * z) / (1 - f * z - g * z * z)
        db += 10 * np.log10(abs(value) ** 2 / target)
    if not np.isfinite(db).all():
        raise ValueError("nonfinite response")
    return abs(db)


def trial(points, fs, freq, limit):
    threshold = 10 * math.log10(limit)
    result = screen(fs, points, limit)
    sample_error = float(response(points, fs, freq).max())
    values = {
        "status": result.status,
        "sampled_db": sample_error,
        "nodes": result.nodes,
    }
    if result.status == "outside":
        witness = result.frequency(fs)
        actual = float(response(points, fs, witness))
        if actual <= threshold - 1e-6:
            raise ValueError(("witness disagreement", fs, points, witness, actual))
        values.update(x=str(result.witness), frequency_hz=witness, error_db=actual)
    elif result.status != "within" or sample_error > threshold + 1e-6:
        raise ValueError(("certificate disagreement", fs, points, sample_error, result))
    return values


def study(fs, limit):
    freq = np.geomspace(20, 20000, 49)
    failures = []
    n = nodes = 0
    for centre in freq:
        for q in (0.3, 0.7, 1, 2.5, 6, 12):
            h = np.clip(centre * 2 ** (np.arange(-16, 17) / (16 * q)), 20, 20000)
            for gain in (-15, -9, -3, 0, 3, 9, 15):
                p = Bell(float(centre), gain, q)
                r = trial([p], fs, h, limit)
                n += 1
                nodes = max(nodes, r["nodes"])
                if r["status"] == "outside":
                    failures.append({"point": vars(p), **r})
    normal = [
        Bell(float(hz), db, q)
        for hz, db, q in zip(
            np.geomspace(30, 16000, 8),
            (-4, 2, 4, 3, -3, 6, -5, 1),
            (2, 1, 0.8, 1.2, 6, 2, 1, 4),
            strict=True,
        )
    ]
    stress = [Bell(float(freq[1]), -15, 12)] * 8
    probes = np.geomspace(20, 20000, 8193)
    return {
        "rate": fs,
        "rows": n,
        "within": n - len(failures),
        "outside": len(failures),
        "outside_but_33_probes_within": sum(
            p["sampled_db"] <= 10 * math.log10(limit) for p in failures
        ),
        "max_single_nodes": nodes,
        "outside_rows": failures,
        "mixed_eight": {
            "points": [vars(p) for p in normal],
            **trial(normal, fs, probes, limit),
        },
        "repeated_eight": {
            "point": vars(stress[0]),
            **trial(stress, fs, probes, limit),
        },
    }


def main():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("output", type=Path)
    args = a.parse_args()
    files = [
        "audit/bell_bounds.py",
        "reference_models/eq_precision.py",
        *(
            f"reference_models/floating_point/{x}.py"
            for x in ["mono", "strip", "design"]
        ),
    ]
    report = {
        "power_ratio_limits": [str(SCREEN), str(WIDER)],
        "limits_db": [10 * math.log10(v) for v in (SCREEN, WIDER)],
        "scope": "Static bell coefficient response from DC through Nyquist. Binary64 target rows treated as exact rational inputs. Excludes state rounding and transitions. Outside witnesses need not be worst points.",
        "sha256": {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in files},
        "rates": [study(fs, SCREEN) for fs in [48000, 96000, 192000]],
        "wider": [study(fs, WIDER) for fs in [48000, 96000, 192000]],
    }
    args.output.write_text(
        json.dumps(report, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    for r in report["rates"] + report["wider"]:
        print(
            r["rate"],
            r["within"],
            r["outside"],
            r["outside_but_33_probes_within"],
            r["mixed_eight"]["status"],
            r["repeated_eight"]["status"],
        )


if __name__ == "__main__":
    main()
