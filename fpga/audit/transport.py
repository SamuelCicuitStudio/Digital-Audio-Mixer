# SPDX-License-Identifier: MIT
"""Enumerate the two directions of each cable and check fixed receive windows."""

import argparse
import json
import sys
from pathlib import Path

from flight_report import check, digest

sys.path.insert(0, str(Path("reference_models").resolve()))
from control import ROWS, WINDOWS, compile_line, link_margins

RATES = (48000, 96000, 192000)
PROFILES = {
    **{f"raw_{r}": (r, 1, 0, 0) for r in (491520000, 614400000, 768000000)},
    **{f"8b10b_{r}": (r, 1.25, 0, 0) for r in (491520000, 614400000, 768000000)},
    "untagged_1G": (1000000000, 1, 38, 64),
}


def trial(fs, args):
    bps, coding, pad, grant_pad = args
    params = {
        "rate": fs,
        "capacity": bps,
        "coding": coding,
        "framing": pad,
        "grant_framing": grant_pad,
    }
    demand = int((345 + pad + grant_pad) * 8 * fs * coding)
    limits = {}
    if demand > bps:
        reason = "link bandwidth exceeded"
    else:
        limits = link_margins(**params)
        reason = next(
            ("link " + k + " deadline exceeded" for k, v in limits.items() if v < 0),
            "eligible for adapter study",
        )
    count = 0
    for units in range(2, 7):
        for pc in range(units):
            for mask in [0, 63, 4095]:
                masks = dict.fromkeys(range(units), mask)
                returns = [
                    12 * u + i
                    for u in masks
                    for i in range(12)
                    if not ((mask >> i) & 1)
                ]
                scenes = {u: {r: [] for r in ROWS} for u in masks}
                try:
                    compile_line(
                        masks, pc, scenes, returns=returns, previous=scenes, **params
                    )
                except ValueError as e:
                    if reason != str(e):
                        raise
                else:
                    if not reason.startswith("eligible"):
                        raise ValueError("transport admitted in error")
                count += 1
    return {
        "bps_required": demand,
        "remaining_ns": {k: round(float(v), 3) for k, v in limits.items()},
        "status": reason,
        "compilations": count,
    }


def segments():
    rows = []
    for n in range(2, 7):
        for gateway in range(n):
            for i in range(1, n):
                for toward_b in (True, False):
                    upstream = i if toward_b else n - i
                    carries_pc = (gateway < i) == toward_b
                    # Masks identical at all units. The PC fills every output slot.
                    valid = [
                        mask * upstream + (12 - mask) * n * carries_pc
                        for mask in (0, 6, 12)
                    ]
                    if max(valid) > n * 12:
                        raise ValueError("double counted slot")
                    rows.append(
                        [n, gateway, i - 1, i, "B" if toward_b else "A", *valid]
                    )
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("flight", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    measured = check(a.flight, Path("."))
    for fs in RATES:
        v = measured["rates"][fs]
        if (v["first"], v["last"], v["crc_ok"], v["grant_first"], v["grant_last"]) != (
            4,
            328,
            330,
            472,
            491,
        ):
            raise ValueError("new schedule")
        if "shared_delay" not in v:
            raise ValueError("run audit/flight.sh with +split for both sweeps")
        if WINDOWS != (
            ("audio", 325, v["audio_delay"]),
            ("grant", 20, v["grant_delay"]),
        ):
            raise ValueError("receive windows changed")
    profiles = {
        name: {
            "capacity_bps": args[0],
            "coding": args[1],
            "pad_bytes": list(args[2:]),
            "rates": {str(fs): trial(fs, args) for fs in RATES},
        }
        for name, args in PROFILES.items()
    }
    report = {
        "scope": "Offline checks. Fixed 72-slot records, no additional traffic or adapter latency. No PHY tested.",
        "method": (
            "Two boxes. At each rate insert a shared delay of 0..176 cycles in each "
            "direction. shared_delay gives the last passing delay per test. Repeat "
            "with audio at its measured limit and grant delay swept independently. "
            "grant_delay outside shared_delay applies only with on-time audio. "
            "Each case lasts 15 ticks including four checked after settling."
        ),
        "flight": measured,
        "inputs": {
            s: digest(Path(s))
            for s in (
                "reference_models/control.py",
                "reference_models/fixed_point/fabric.py",
                "audit/transport.py",
                "audit/flight_report.py",
            )
        },
        "profiles": profiles,
        "columns": [
            "boxes",
            "gateway_position",
            "segment_left",
            "segment_right",
            "toward",
            "occupied_all_outputs",
            "occupied_six_each",
            "occupied_all_inputs",
        ],
        "segments": segments(),
    }
    a.output.write_text(
        json.dumps(report, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(
        len(report["segments"]),
        "directed segments,",
        sum(v["compilations"] for p in profiles.values() for v in p["rates"].values()),
        "admission cases",
    )


if __name__ == "__main__":
    main()
