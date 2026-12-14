# SPDX-License-Identifier: MIT
"""Verify the shared arithmetic trial and optionally add the isolated ISE result."""

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = "PASS shared_dot jobs=264 clocks=19174 tail=3 reset_abort=1"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def observe(icarus, isim, xst=None):
    files = [
        "rtl/dsp/arithmetic/mix_mac.v",
        "rtl/dsp/arithmetic/round_sat.v",
        "build/dot.hex",
    ]
    files.extend(
        f"experiments/shared_dot/{f}"
        for f in ["dot_vectors.py", "run.sh", "shared_dot.v", "tb_shared_dot.v"]
    )
    hashes = {name: digest(ROOT / name) for name in files}
    logs = {}
    for engine, path in [("Icarus", icarus), ("ISim", isim)]:
        report = path / "dot.log"
        log = report.read_text(errors="replace")
        if log.splitlines().count(EXPECTED) != 1 or re.search(
            r"FAIL|ERROR:|FATAL:", log
        ):
            raise ValueError("incomplete " + engine)
        if engine == "ISim" and "ISim" not in log:
            raise ValueError("engine mismatch")
        if engine == "Icarus" and "ISim" in log:
            raise ValueError("duplicate engine")
        if (path / "sources").exists():
            recorded = {
                s: h
                for h, s in (
                    line.split() for line in (path / "sources").read_text().splitlines()
                )
            }
            if recorded != hashes:
                raise ValueError("stale simulation")
        logs[engine] = digest(report)
    measured = None
    if xst:
        syr = xst / "design.syr"
        text = syr.read_text(errors="replace")
        if "xc7a200t-2-fbg484" not in text or "shared_dot" not in text:
            raise ValueError("target")
        measured = {}
        for key in ["Slice LUTs", "Slice Registers", "DSP48E1s", "errors", "warnings"]:
            item = re.search(r"Number of " + key + r"\s*:\s*([0-9,]+)", text)
            if not item:
                raise ValueError(key)
            measured[key] = int(item[1].replace(",", ""))
        if measured["errors"]:
            raise ValueError("synthesis errors")
        measured["syr_sha256"] = digest(syr)
        period = re.search(r"Minimum period:\s*([0-9.]+)ns", text)
        measured["estimated_period_ns"] = float(period[1]) if period else None
    return {
        "scope": "Isolated signed dot engine, no scheduler, history RAM or effect chain. No I/O cells, placement or routing.",
        "result": EXPECTED,
        "rtl_and_vector_sources": hashes,
        "log_sha256": logs,
        "xst": measured,
        "hardware_tested": False,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ["icarus", "isim", "output"]:
        cli.add_argument(key, type=Path)
    cli.add_argument("--xst", type=Path)
    args = cli.parse_args()
    data = observe(args.icarus, args.isim, args.xst)
    args.output.write_text(
        json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(data["result"], data["xst"])
