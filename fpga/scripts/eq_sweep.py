# SPDX-License-Identifier: MIT
"""Compare ideal bell response against the control compiler over the full UI range."""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reference_models"))
from floating_point.mono import SCALE, Bell


def sweep(fs):
    worst = {"error_db": -1}
    radius = 0
    centres = np.geomspace(20, 20000, 49)
    count = 0
    centre_error = 0
    for centre in centres:
        for q in (0.3, 0.7, 1, 2.5, 6, 12):
            f = np.clip(centre * 2 ** (np.arange(-16, 17) / (16 * q)), 20, 20000)
            z = np.exp(-2j * np.pi * f / fs)
            t = np.tan(np.pi * f / fs) / np.tan(np.pi * centre / fs)
            for gain in (-15, -9, -3, 0, 3, 9, 15):
                codes = Bell(centre, gain, q).row(fs)
                b0, b1, b2, n1, n2 = np.asarray(codes) / SCALE
                radius = max(radius, abs(np.roots([1, -n1, -n2])).max())
                h = (b0 + b1 * z + b2 * z * z) / (1 - n1 * z - n2 * z * z)
                actual = 20 * np.log10(abs(h))
                a = 10 ** (gain / 40)
                ideal = 10 * np.log10(
                    ((1 - t * t) ** 2 + (t * a / q) ** 2)
                    / ((1 - t * t) ** 2 + (t / (a * q)) ** 2)
                )
                err = abs(actual - ideal)
                i = int(np.argmax(err))
                centre_error = max(centre_error, abs(actual[16] - gain))
                if err[i] > worst["error_db"]:
                    worst = {
                        "error_db": float(err[i]),
                        "centre_hz": float(centre),
                        "q": q,
                        "gain_db": gain,
                        "frequency_hz": float(f[i]),
                    }
                count += 1
    if radius >= 1 or not np.isfinite(worst["error_db"]):
        raise ValueError("Invalid response")
    return {
        "rate_hz": fs,
        "bells": count,
        "points_per_bell": 33,
        "max_radius": float(radius),
        "max_centre_error_db": float(centre_error),
        "worst": worst,
    }


if __name__ == "__main__":
    data = [sweep(rate) for rate in (48000, 96000, 192000)]
    out = ROOT / "build" / "eq_sweep.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n")
    for result in data:
        print(result)
