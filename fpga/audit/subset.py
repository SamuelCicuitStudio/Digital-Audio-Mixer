# SPDX-License-Identifier: MIT
"""Export a targeted, single-simulator check on an immutable code snapshot."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from evidence import bench, signature


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("output", type=Path)
    cli.add_argument("runs", type=Path, nargs="+")
    cli.add_argument("--engine", choices=["iverilog", "isim"], default="iverilog")
    args = cli.parse_args()
    cases = {}
    sources = {}
    for run in args.runs:
        for f in (ROOT / "simulation").glob("*.f"):
            if (run / (f.stem + ".log")).exists():
                if f.stem in cases:
                    raise ValueError(f"duplicate {f.stem}")
                cases[f.stem] = bench(run, f.stem, args.engine)
                for n in f.read_text().splitlines() + [f"simulation/{f.name}"]:
                    if not n:
                        continue
                    sources[n] = signature(ROOT / n)
    if not cases:
        raise ValueError("no cases")
    result = {
        "engine": args.engine,
        "matched_cases": cases,
        "sha256": sources,
        "physical_tested": False,
        "routed": False,
    }
    diagnostics = [
        line
        for run in args.runs
        for test in cases
        if (run / (test + ".log")).exists()
        for line in (run / (test + ".log")).read_text(errors="replace").splitlines()
        if line.startswith("DIAG ")
    ]
    if diagnostics:
        result["diagnostics"] = diagnostics
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="ascii",
        newline="\n",
    )
    print("PASS", sorted(cases))


if __name__ == "__main__":
    main()
