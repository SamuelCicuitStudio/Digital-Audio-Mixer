# SPDX-License-Identifier: MIT
"""Cross-check two simulations, a routed lane and an independent FIR cost sweep."""

import argparse
import hashlib
import json
from pathlib import Path

from summarize import BUILD, PART, export, field, results

BENCHES = (
    "probe",
    "round_sat",
    "arithmetic",
    "mac_width",
    "filters",
    "fir_limits",
    "meter",
    "foundations",
    "decay",
)


def simulations(path, engine):
    log = (path / "status.txt").read_text().splitlines()
    if not log or log[-1] != "PASS " + engine or any("FAIL" in row for row in log):
        raise ValueError(f"Incomplete {engine} simulation")
    tests = []
    for bench in BENCHES:
        ok = [line for line in log if line.startswith(f"PASS {bench} ")]
        runtime = (path / f"{bench}.runtime").read_text()
        if len(ok) != 1 or ok[0] not in runtime or "FAIL" in runtime:
            raise ValueError(f"Missing or failing bench {bench}")
        tests.append(ok[0])
    hashes = {}
    for manifest in ("vectors.json", "phase1.json"):
        record = json.loads((path / manifest).read_bytes())
        for stem in (
            ["vectors"]
            if manifest == "vectors.json"
            else ["lane", "filters", "meter", "decay"]
        ):
            vector = path / (stem + ".hex")
            expected = record["sha256"] if stem == "vectors" else record[stem]["sha256"]
            if hashlib.sha256(vector.read_bytes()).hexdigest() != expected:
                raise ValueError(f"Wrong {stem} test vectors")
            if vector.read_bytes() != (BUILD / "vectors" / vector.name).read_bytes():
                raise ValueError(
                    "Regenerate and rerun both simulators on current vectors"
                )
        hashes[manifest] = record
    return tests, hashes


def sweep(path):
    estimates = {}
    for size in (3, 8, 16):
        xst = (path / str(size) / "design.syr").read_text()
        if (
            field(r"Target Device\s+:\s+(\S+)", xst) != PART
            or f"stream_fir(TAPS={size})" not in xst
            or "Number of errors   :    0 " not in xst
        ):
            raise ValueError(f"FIR run mismatch at {size} taps")
        estimates[str(size)] = {
            item: int(field("Number of " + item + r":\s+(\d+)", xst))
            for item in ("Slice Registers", "Slice LUTs", "DSP48E1s")
        }
    return estimates


def report(isim, iverilog, routed, taps):
    tests, vectors = simulations(isim, "isim")
    if (tests, vectors) != simulations(iverilog, "iverilog"):
        raise ValueError("Simulator results differ")
    return {
        "target": PART,
        "tool": "ISE 14.7",
        "board_tested": False,
        "simulators": [
            "ISim Lite" if "ISim Lite" in (isim / "status.txt").read_text() else "ISim",
            "Icarus Verilog",
        ],
        "benches": tests,
        "vectors": vectors,
        "betty_foundations": results(routed, "betty_foundations"),
        "standalone_fir_xst_no_pads": sweep(taps),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("isim", "iverilog", "routed", "taps", "output"):
        cli.add_argument(name, type=Path)
    options = cli.parse_args()
    data = report(options.isim, options.iverilog, options.routed, options.taps)
    export(data, options.output)
    print("PASS report", options.output)
