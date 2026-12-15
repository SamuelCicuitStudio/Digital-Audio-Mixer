# SPDX-License-Identifier: MIT
"""Check a complete single-engine run against the pre-run input manifest."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from full_report import ROOT, collect, signature

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", choices=["isim", "iverilog"])
    parser.add_argument("log", type=Path)
    parser.add_argument("sources", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--simulation-inputs",
        action="store_true",
        help="Check all RTL, benches, file lists, three runner scripts and generated vectors instead of directory contents including Markdown.",
    )
    args = parser.parse_args()
    recorded = {
        f: h
        for h, f in (r.split(maxsplit=1) for r in args.sources.read_text().splitlines())
    }
    actual = {
        p.relative_to(ROOT).as_posix(): signature(p)
        for name in ("rtl", "simulation")
        for p in sorted((ROOT / name).rglob("*"))
        if p.is_file()
    }
    if args.simulation_inputs:
        actual = {
            name: sha for name, sha in actual.items() if name.endswith((".v", ".f"))
        }
        vectors = sorted((ROOT / "build/vectors").glob("*"))
        if not vectors:
            raise ValueError("Missing generated inputs")
        for p in [
            *(
                ROOT / "scripts" / name
                for name in ("verify_all.sh", "verify.sh", "sim.sh")
            ),
            *vectors,
        ]:
            if p.is_file():
                actual[p.relative_to(ROOT).as_posix()] = signature(p)
    if recorded != actual:
        raise ValueError("Source changed")
    result = collect(args.log, args.engine)
    result.update(
        {
            "engine": args.engine,
            "implementation_included": False,
            "hardware_tested": False,
            "sha256": actual,
        }
    )
    args.output.write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print("PASS", args.engine, result["bench_count"])
