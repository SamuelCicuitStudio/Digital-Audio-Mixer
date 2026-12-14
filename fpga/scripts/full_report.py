# SPDX-License-Identifier: MIT
"""Cross-check both complete simulator runs and retain portable evidence."""

import argparse
import json
import re
from pathlib import Path

from evidence import ROOT, bench, signature
from phase1_report import simulations
from summarize import BUILD, PART


def collect(path, engine, extras=()):
    log = path.read_text(errors="replace")
    if "FAIL" in log or not log.rstrip().endswith("PASS all " + engine):
        raise ValueError("Incomplete " + engine)

    def directory(heading):
        matches = re.findall(heading + " in .*/(" + engine + r"\.\w+)", log)
        if len(matches) != 1:
            raise ValueError("Ambiguous simulator directory")
        return BUILD / matches[0]

    first, _ = simulations(directory("Simulation"), engine)
    suite = directory("Verification")
    suites = [suite, *extras]
    results = {}
    for f in sorted((ROOT / "simulation").glob("*.f")):
        copies = [d for d in suites if (d / (f.stem + ".log")).is_file()]
        if len(copies) != 1:
            raise ValueError("Need exactly one complete run for " + f.stem)
        results[f.stem] = bench(copies[0], f.stem, engine)
    traces = []
    for name in ("chain", "system", "fifo", "gateway"):
        suite = next(d for d in suites if (d / (name + ".log")).is_file())
        for row in (suite / (name + ".log")).read_text(errors="replace").splitlines():
            if row.startswith(name.upper() + " "):
                traces.append(row)
    if len(traces) != 11:
        raise ValueError("Missing timing or queue traces")
    return {
        "bench_count": len(first) + len(results),
        "foundations": first,
        "other": results,
        "traces": sorted(traces),
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("isim", type=Path)
    cli.add_argument("iverilog", type=Path)
    cli.add_argument("output", type=Path)
    for engine in ("isim", "iverilog"):
        cli.add_argument("--extra-" + engine, type=Path, action="append", default=[])
    args = cli.parse_args()
    data = collect(args.isim, "isim", args.extra_isim)
    if data != collect(args.iverilog, "iverilog", args.extra_iverilog):
        raise ValueError("Simulator disagreement")
    files = [
        p
        for folder in ("rtl", "simulation", "reference_models", "tests", "scripts")
        for p in (ROOT / folder).rglob("*")
        if p.suffix in (".v", ".py", ".sh", ".f")
    ]
    data.update(
        {
            "target": PART,
            "simulators": ["ISE 14.7 ISim", "Icarus Verilog"],
            "implementation_included": False,
            "hardware_tested": False,
            "sha256": {
                f.relative_to(ROOT).as_posix(): signature(f) for f in sorted(files)
            },
        }
    )
    args.output.write_text(
        json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print("PASS simulation comparison", data["bench_count"])


if __name__ == "__main__":
    main()
