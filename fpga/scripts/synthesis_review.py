# SPDX-License-Identifier: MIT
"""Portable XST review. All timing fields here are estimates before routing."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from evidence import PART, ROOT, field, signature


def review(folder):
    report = (folder / "design.syr").read_text(errors="replace")
    if (
        field(r"Top Module Name\s+:\s+(\S+)", report) != "betty_system"
        or field(r"Target Device\s+:\s+(\S+)", report) != PART
    ):
        raise ValueError("Wrong top or part")
    if int(field(r"Number of errors\s*:\s*(\d+)", report)):
        raise ValueError("Failed synthesis")
    sources = [
        line
        for line in (ROOT / "simulation/system.f").read_text().splitlines()
        if line.startswith("rtl/")
    ]
    actual = re.findall(
        r'^verilog work "../../([^"]+)"', (folder / "design.prj").read_text(), re.MULTILINE
    )
    if sources != actual:
        raise ValueError("Wrong source set")
    counts = Counter(re.findall(r"^\s*WARNING:(\S+)", report, flags=re.MULTILINE))
    total = int(field(r"Number of warnings\s*:\s*(\d+)", report))
    if sum(counts.values()) != total:
        raise ValueError("Missing warning category")

    def amount(key):
        return int(field(re.escape(key) + r":\s*([\d,]+)", report).replace(",", ""))

    return {
        "target": PART,
        "tool": "ISE 14.7 XST",
        "top": "betty_system",
        "phase": "synthesis only",
        "timing_closed": False,
        "board_tested": False,
        "estimated_period_ns": float(field(r"Minimum period:\s+([\d.]+)ns", report)),
        "estimated_path": [
            field(key + r":\s+(\S+)", report) for key in ("Source", "Destination")
        ],
        "estimated_utilization": {
            k: amount(k)
            for k in (
                "Number of Slice Registers",
                "Number of Slice LUTs",
                "Number used as Logic",
                "Number used as Memory",
                "Number of Block RAM/FIFO",
                "Number of bonded IOBs",
                "Number of DSP48E1s",
                "Number of BUFG/BUFGCTRLs",
            )
        },
        "errors": 0,
        "warnings": total,
        "categories": dict(sorted(counts.items())),
        "sources_sha256": {file: signature(ROOT / file) for file in sources},
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    data = review(args.folder)
    args.output.write_text(
        json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(data["phase"], data["estimated_utilization"])
