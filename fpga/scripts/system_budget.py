# SPDX-License-Identifier: MIT
"""Derive capacity and timing margins from the matching implementation and tests."""

import argparse
import json
import re
from pathlib import Path

from evidence import PART, signature

LIMITS = {
    "Slice LUTs": 134600,
    "Slice Registers": 269200,
    "DSP48E1s": 740,
    "RAMB36 equivalent": 365,
    "bonded IOBs": 285,
    "BUFG/BUFGCTRLs": 32,
    "MMCME2_ADVs": 10,
    "PLLE2_ADVs": 10,
}


def evaluate(impl, regression):
    if impl["target"] != PART or regression["target"] != PART:
        raise ValueError("Wrong device")
    routed = impl["implementation"]
    if routed["timing_errors"] or routed["xst_errors"]:
        raise ValueError("Unqualified core")
    for name, digest in impl["source_sha256"].items():
        if name.startswith("rtl/") and regression["sha256"].get(name) != digest:
            raise ValueError("Regression uses a different core")
    current = regression["other"]["system"]
    if current["vectors"] != impl["vectors"] or current["result"] != impl["result"]:
        raise ValueError("Integration vectors or results changed")
    area = dict(routed["mapped"])
    area["RAMB36 equivalent"] = (
        area["RAMB36E1/FIFO36E1s"] + area["RAMB18E1/FIFO18E1s"] / 2
    )
    footprint = {
        k: {
            "used": area[k],
            "available": maximum,
            "percent": round(100 * area[k] / maximum, 3),
            "remaining_to_70_percent": (maximum * 7 // 10) - area[k],
        }
        for k, maximum in LIMITS.items()
    }
    rate_rows = {}
    for line in regression["traces"]:
        if not line.startswith("SYSTEM "):
            continue
        fs, clocks, worst, margin = map(
            int,
            re.fullmatch(
                r"SYSTEM rate=(\d+) slots=(\d+) peak=(\d+) margin=(\d+)", line
            ).groups(),
        )
        if clocks != 125000000 // fs or worst != clocks - margin or margin < 0:
            raise ValueError("Deadline mismatch")
        tdm = fs * 256
        rate_rows[fs] = {
            "short_interval": clocks,
            "observed_peak": worst,
            "deadline_margin": margin,
            "minimum_processing_hz_no_reserve": worst * fs,
            "peak_at_125mhz_us": round(worst / 125, 4),
            "tdm8_hz": tdm,
            "meets_internal_serial_period": all(
                tdm * domain["period_ns"] <= 10**9
                for domain in routed["serial_clocks"].values()
            ),
            "physical_tested": False,
        }
    if set(rate_rows) != {48000, 96000, 192000}:
        raise ValueError("Rate missing")
    return {
        "target": PART,
        "internal_core_period_ns": routed["clock_ns"],
        "internal_only": True,
        "footprint": footprint,
        "rates": dict(sorted(rate_rows.items())),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("implementation", type=Path)
    cli.add_argument("regression", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    reports = [args.implementation, args.regression]
    data = evaluate(*(json.loads(p.read_bytes()) for p in reports))
    data["inputs_sha256"] = {p.name: signature(p) for p in reports + [Path(__file__)]}
    args.output.write_text(
        json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(json.dumps(data["footprint"], indent=2))
