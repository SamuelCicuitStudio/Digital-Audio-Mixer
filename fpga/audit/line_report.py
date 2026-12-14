# SPDX-License-Identifier: MIT
"""Compare Verilator's nine full-line runs with an independent Icarus trial."""

import hashlib
import json
import sys
from pathlib import Path


def collect(directory, scenarios):
    log = (directory / "run.log").read_text()
    checks = []
    for r in scenarios:
        fs = 48000 << (r // 3)
        position = (0, 2, 5)[r % 3]
        text = f"LINE rate={fs} pc={position} frames=76 checked=312 peak=616"
        if log.splitlines().count(text) != 1:
            raise ValueError(text)
        checks.append(text)
    result = f"PASS full_line rounds={len(checks)} checks={312 * len(checks)}"
    if result not in log.splitlines() or "FAIL" in log or "Error:" in log:
        raise ValueError(log)
    files = {}
    for line in (directory / "sources").read_text().splitlines():
        digest, f = line.split()
        if hashlib.sha256(Path(f).read_bytes()).hexdigest() != digest:
            raise ValueError("changed source " + f)
        files[f] = digest
    required = {
        "audit/full_line.v",
        "audit/line_vectors.py",
        "simulation/system.f",
        *(
            x
            for x in Path("simulation/system.f").read_text().splitlines()
            if x.startswith("rtl/")
        ),
    }
    if files.keys() != required:
        raise ValueError("source list")
    for vector in ["system.cfg", "system.arp", "line.hex"]:
        files[vector] = hashlib.sha256((directory / vector).read_bytes()).hexdigest()
    return {
        "version": (directory / "version").read_text().splitlines()[0],
        "result": result,
        "traces": checks,
    }, files


def compare(whole, subset, output):
    vl, files = collect(whole, range(9))
    iv, other = collect(subset, [7])
    if (
        files != other
        or "Icarus" not in iv["version"]
        or "Verilator" not in vl["version"]
    ):
        raise ValueError("simulator pair or source mismatch")
    result = {
        "verilator": vl,
        "icarus": iv,
        "sha256": files,
        "scope": "Six complete systems. Ideal common clocks with fractional core periods. Ordered line, fixed timing identity at block 2, independent PC choice. No physical layer.",
        "sample_frames_per_case": 76,
        "checked_frames_after_warmup": 52,
        "terms": 86,
        "rows": 14,
        "meter_points_per_unit": 50,
        "physical_tested": False,
    }
    output.write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(vl["result"], iv["result"])


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
