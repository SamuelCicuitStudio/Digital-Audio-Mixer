# SPDX-License-Identifier: MIT
"""Check the sticky FLEX fault on RTL, xc7 guard primitives and the system TDM pins."""

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(folder, label, args):
    path = folder / (label + ".log")
    with path.open("wb") as stream:
        subprocess.run(args, stdout=stream, stderr=subprocess.STDOUT, check=True)
    return path.read_text(errors="replace")


def simulate(folder, label, top, sources, expected):
    output = folder / label
    run(
        folder,
        label + "-compile",
        ["iverilog", "-g2001", "-s", top, "-o", output, *sources],
    )
    rows = run(folder, label, ["vvp", output]).splitlines()
    # Icarus $finish returns zero even if a test assertion failed.
    if (
        not rows
        or rows[0] != expected
        or any(
            not re.fullmatch(
                r"audit/flex_fault(?:_path)?\.v:\d+: \$finish called at \d+ \(1ps\)",
                row,
            )
            for row in rows[1:]
        )
    ):
        raise ValueError((label, rows[:6]))


def exercise(folder):
    folder.mkdir()
    data = os.environ.get("YOSYS_DATDIR")
    if not data:
        data = subprocess.check_output(["yosys-config", "--datdir"], text=True).strip()
    cells = Path(data) / "xilinx/cells_sim.v"
    dut = "rtl/top/betty_system.v"
    guard = "audit/flex_fault.v"
    path = "audit/flex_fault_path.v"
    manifest = "simulation/system.f"
    source = [
        s for s in Path(manifest).read_text().splitlines() if s.startswith("rtl/")
    ]
    if source.count(dut) != 1 or len(set(source)) != len(source):
        raise ValueError("unexpected simulation manifest")
    inputs = [*source, path, guard, manifest, "audit/flex_containment.py"]
    before = {name: sha(name) for name in inputs}
    library_hash = sha(cells)
    yosys = run(folder, "yosys", ["yosys", "-V"]).strip()
    iverilog = run(folder, "iverilog", ["iverilog", "-V"]).splitlines()[0]
    # A fixed relative path in the generated Verilog keeps the hash reproducible.
    mapped = folder / "mapped.v"
    if '"' in str(mapped) or "\\" in str(mapped):
        raise ValueError("use a Linux directory without quotes")
    run(
        folder,
        "mapping",
        [
            "yosys",
            "-p",
            (
                f"read_verilog -defer {dut}; synth_xilinx -top flex_guard -family xc7 "
                f'-noiopad -noclkbuf; write_verilog -noattr "{mapped}"'
            ),
        ],
    )
    mapped_text = mapped.read_text()
    drivers = re.findall(r"\.Q\(state\[(\d+)\]\)", mapped_text)
    if sorted(drivers) != ["0", "1", "2"]:
        raise ValueError("Revisit state injection for this mapping")
    guard_result = (
        "PASS flex_fault origins=7 tick=2 commands=4 cases=56 held=728 resets=56"
    )
    simulate(folder, "rtl", "tb_flex_fault", [dut, guard], guard_result)
    simulate(folder, "mapped", "tb_flex_fault", [cells, mapped, guard], guard_result)
    path_result = "PASS flex_fault_path tick=9 first_silent_frame=10 checked_bits=7168 old_set_bits=12"
    simulate(folder, "system", "tb_flex_fault_path", [*source, path], path_result)
    # Keep the sticky guard intact but remove both combinational inhibits.
    # Waiting for the registered mask alone must miss the fault at the enqueue edge.
    text = Path(dut).read_text()
    if text.count(" && !flex_fault") != 2:
        raise ValueError("unexpected fault gates")
    mutant = folder / "unprotected.v"
    mutant.write_text(text.replace(" && !flex_fault", ""))
    expected = "FAIL flex_fault_path tick=9 cycle=0 p=8 dac=00 pcm=00 status=00010087"
    simulate(
        folder,
        "negative",
        "tb_flex_fault_path",
        [*(mutant if name == dut else name for name in source), path],
        expected,
    )
    if before != {name: sha(name) for name in inputs} or library_hash != sha(cells):
        raise ValueError("sources changed during test")
    return {
        "scope": "Digital fault injection. RTL and Yosys xc7 primitives for the guard, RTL only for whole-system pins. No delay annotation, licensed map or hardware.",
        "tools": [yosys, iverilog],
        "guard_rtl_and_primitives_each": guard_result,
        "system_rtl": path_result,
        "negative_control": {
            "change": "Remove both immediate sample inhibits but retain registered containment",
            "expected_failure": expected,
            "mutant_sha256": sha(mutant),
        },
        "limits": [
            "State 7 only. Legal-to-legal upsets are outside this fault model.",
            "Serial frame 9 is already underway. Frames 10 through 12 silent with the tested clock phase and occupancy.",
            "No analog inhibit, real host, cable or external supervisor.",
        ],
        "mapped_guard_sha256": sha(mapped),
        "xc7_simulation_library_sha256": library_hash,
        "inputs_sha256": before,
    }


if __name__ == "__main__":
    output = Path(sys.argv[1])
    evidence = exercise(output)
    (output / "report.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(evidence["guard_rtl_and_primitives_each"])
    print(evidence["system_rtl"])
    print("PASS rejected late inhibition")
