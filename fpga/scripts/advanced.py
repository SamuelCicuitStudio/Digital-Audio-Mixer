# SPDX-License-Identifier: MIT
"""Reproduce all numerical studies and screen resource combinations."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import scipy
from evidence import PART, ROOT, signature

sys.path.insert(0, str(ROOT / "reference_models"))
from optional import acoustic, filters, modulation, patch, spectral, time_effects
from optional.common import RATES, SEED
from optional.schedule import evaluate


def run(budget):
    if budget["target"] != PART or not budget["internal_only"]:
        raise ValueError("Unexpected implementation record")
    rates = {}
    for rate in RATES:
        rows = [
            r
            for model in (time_effects, filters, acoustic, spectral, modulation)
            for r in model.trials(rate)
        ]
        admission = evaluate(rows, budget["rates"][str(rate)], budget["footprint"])
        rates[rate] = {
            "trials": rows,
            "admission": admission,
            "routing": patch.checks(rate),
        }
        print(
            rate,
            len(rows),
            "studies",
            ", ".join(
                k
                for k, v in admission["groups"].items()
                if v["model_fits"] and len(v["instances"]) > 1
            ),
        )
    return rates


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("budget", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    budget = json.loads(args.budget.read_bytes())
    files = [Path(__file__), *sorted((ROOT / "reference_models/optional").glob("*.py"))]
    results = {
        "kind": "numerical reference and scheduling estimate",
        "hardware_qualified": False,
        "baseline_trce_errors": budget.get("timing_errors"),
        "clock_assumption_hz": 125000000,
        "isolation": "Independent shared engine, one issue per clock assumed. No integration or timing claim.",
        "effects_integrated": False,
        "seed": SEED,
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "budget_sha256": signature(args.budget),
        "sha256": {p.relative_to(ROOT).as_posix(): signature(p) for p in files},
        "rates": run(budget),
    }
    args.output.write_text(
        json.dumps(results, indent=2, allow_nan=False) + "\n",
        encoding="ascii",
        newline="\n",
    )
