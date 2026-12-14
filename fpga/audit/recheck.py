# SPDX-License-Identifier: MIT
"""Compare an unchanged checkout to the frozen ISim and Icarus evidence."""

import argparse
import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "scripts"))
from full_report import collect, signature


def recheck():
    cli = argparse.ArgumentParser()
    cli.add_argument("baseline", type=Path)
    cli.add_argument("log", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--engine", default="iverilog", choices=("isim", "iverilog"))
    args = cli.parse_args()
    record = json.loads(args.baseline.read_bytes())
    for name, value in record["sha256"].items():
        if signature(BASE / name) != value:
            raise ValueError(f"stale reference input {name}")
    actual = collect(args.log, args.engine)
    for name, value in actual.items():
        if record[name] != value:
            raise ValueError(f"{args.engine} discrepancy {name}")
    result = {
        "reference_sha256": signature(args.baseline),
        "matched_inputs": len(record["sha256"]),
        "rerun": args.engine,
        "matched_benches": actual["bench_count"],
        "matched_traces": len(actual["traces"]),
        "compared": ["PASS records", "vector hashes", "timing and queue traces"],
        "board": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print("PASS baseline", result)


if __name__ == "__main__":
    recheck()
