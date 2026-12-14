# SPDX-License-Identifier: MIT
"""Join observations for a timing-failed build, without admitting any workload."""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from system_budget import LIMITS, PART, signature


def screen(mapped, timing, regression):
    if (
        timing["top"] != "betty_system"
        or timing["report_sha256"]["mapped.mrp"] != mapped["report_sha256"]
    ):
        raise ValueError("different routed study")
    if not timing["trce_errors"]:
        raise ValueError("use the passing implementation exporter")
    if any(
        regression["sha256"].get(name) != value
        for name, value in mapped["inputs"].items()
        if name.startswith("rtl/")
    ):
        raise ValueError("RTL changed between simulation and MAP")
    resources = {key: row["used"] for key, row in mapped["resources"].items()}
    resources["RAMB36 equivalent"] = (
        resources["RAMB36E1/FIFO36E1s"] + resources["RAMB18E1/FIFO18E1s"] / 2
    )
    sizes = {**LIMITS, "occupied Slices": 33650}
    footprint = {
        key: {
            "used": resources[key],
            "available": total,
            "percent": round(resources[key] * 100 / total, 3),
            "remaining_to_70_percent": total * 7 // 10 - resources[key],
        }
        for key, total in sizes.items()
    }
    clock = timing["periods"]["TS_core_clk"]
    if not re.search(r'"core_clk" 8 ns', clock["constraint"]):
        raise ValueError("period changed")
    times = {}
    for message in regression["traces"]:
        if message.startswith("SYSTEM "):
            rate, limit, peak, margin = map(
                int,
                re.fullmatch(
                    r"SYSTEM rate=(\d+) slots=(\d+) peak=(\d+) margin=(\d+)", message
                ).groups(),
            )
            if rate in times or limit != 125000000 // rate or margin != limit - peak:
                raise ValueError("bad schedule")
            times[rate] = {
                "short_interval": limit,
                "observed_peak": peak,
                "deadline_margin": margin,
                "peak_utilization_at_target_percent": round(100 * peak / limit, 3),
                "minimum_processing_hz_no_reserve": rate * peak,
                "peak_at_target_us": round(peak / 125, 4),
                "screened_margin_at_route_estimate": int(
                    1e9 / (rate * clock["minimum_period_ns"])
                )
                - peak,
                "tdm8_hz": rate * 256,
                "qualified": False,
            }
    if set(times) != {48000, 96000, 192000}:
        raise ValueError("missing rate")
    return {
        "target": PART,
        "internal_only": True,
        "qualified": False,
        "timing_errors": timing["trce_errors"],
        "scope": "Engineering screen on a failed route. The target clock is hypothetical. Capacity margins do not authorize hardware or real-time features. 70 percent is a review guideline, not a device limit.",
        "footprint": footprint,
        "rates": dict(sorted(times.items())),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["mapped", "timing", "regression", "output"]:
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    reports = [args.mapped, args.timing, args.regression]
    result = screen(*(json.loads(p.read_bytes()) for p in reports))
    result["inputs_sha256"] = {p.name: signature(p) for p in [*reports, Path(__file__)]}
    args.output.write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(result["timing_errors"], result["rates"][192000])
