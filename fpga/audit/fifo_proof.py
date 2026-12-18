# SPDX-License-Identifier: MIT
"""Prove the digital state transitions of the two-clock BETTY frame FIFO."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

RTL = "rtl/synchronization/frame_fifo.v"
CHECKER = "audit/fifo_proof.v"
FILES = [RTL, CHECKER, "audit/fifo_proof.py"]


def digests():
    return {name: hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in FILES}


def setup(width):
    names = "wp rp wgray rgray w1 w2 r1 r2 local_reset.sw.chain local_reset.sr.chain storage*"
    ports = " ".join("frame_fifo/w:" + name for name in names.split())
    return f"""read_verilog {RTL}
chparam -set WIDTH {width} frame_fifo
prep -top frame_fifo -flatten
memory_map
opt_clean
expose {ports}
setattr -mod -unset top frame_fifo
read_verilog {CHECKER}
chparam -set WIDTH {width} fifo_proof
prep -top fifo_proof -flatten
clk2fflogic
opt_clean
check -assert
"""


def witness(length, both):
    # Assert clear at time 1. Release with the clocks low, then drive
    # both domains each cycle. Enable reads only in the wrap witness.
    edges = " ".join(
        f"-set-at {t} {clock} 1"
        for t in range(3, length + 1, 2)
        for clock in ("observe", "wclk", "rclk")
    )
    claim = "no_wrap" if both else "no_full"
    return (
        f"sat -seq {length} -set clear 0 -set-at 1 clear 1 -set push 1 "
        f"-set pop {int(both)} -set observe 0 -set wclk 0 -set rclk 0 {edges} "
        f"-prove-skip {length - 1} -prove {claim} 1 -falsify "
        "-show wp,rp,full,empty,overflow,no_wrap,no_full,fill,put,take"
    )


def execute(folder, name, width, cases):
    script = folder / (name + ".ys")
    log = folder / (name + ".log")
    script.write_text(setup(width) + "\n".join(cases.values()) + "\n")
    subprocess.run(["yosys", "-ql", str(log), str(script)], check=True)
    text = log.read_text()
    observations = re.findall(
        r"Solving problem with (\d+) variables and (\d+) clauses.*?"
        r"SAT proof finished - (no model found: SUCCESS|model found: FAIL)!",
        text,
        re.DOTALL,
    )
    if len(observations) != len(cases):
        raise ValueError("Missing SAT result")
    results = {}
    for key, (variables, clauses, verdict) in zip(cases, observations):
        command = cases[key]
        negative = "-falsify" in command
        if negative != verdict.startswith("model found"):
            raise ValueError(key)
        record = {
            "width": width,
            "variables": int(variables),
            "clauses": int(clauses),
            "verdict": "counterexample as expected" if negative else "proved",
        }
        if negative:
            t = int(command.split()[2])
            # The shorter witness also appears as an intermediate step of the
            # longer run. Keep each result confined to its own solver output.
            segment = text.split("SAT proof finished - ")[len(results) + 1]
            last = {
                signal: int(value)
                for signal, value in re.findall(
                    rf"^\s*{t}\s+\\(\w+)\s+(\d+)\s", segment, re.MULTILINE
                )
            }
            expected = (
                {"full": 1, "overflow": 1, "fill": 8, "no_full": 0}
                if key == "overflow"
                else {"wp": 0, "put": 1, "take": 1, "no_wrap": 0}
            )
            if not expected.items() <= last.items():
                raise ValueError((key, last))
            record.update(last_step=t, observed=last)
        results[key] = record
        print(key, record["verdict"])
    return results


def run(folder):
    sources = digests()
    integration = json.loads(Path("reports/audit/diagnostic-clocks-AE.json").read_bytes())
    if integration["sha256"][RTL] != sources[RTL]:
        raise ValueError("Recheck the integrated crossing inventory")
    folder.mkdir(exist_ok=True, parents=True)
    proofs = execute(
        folder,
        "induction",
        384,
        {
            "clear": "sat -seq 1 -set clear 1 -prove reset_ok 1 -verify",
            "step": (
                "sat -seq 2 -set-at 1 observe 0 -set-at 1 wclk 0 -set-at 1 rclk 0 "
                "-set-at 2 observe 1 -set-at 1 invariant 1 -prove-skip 1 "
                "-prove step 1 -verify"
            ),
        },
    )
    examples = execute(
        folder,
        "reachability",
        1,
        {"overflow": witness(23, False), "wrap": witness(37, True)},
    )
    if digests() != sources:
        raise ValueError("Proof inputs changed during the run")
    return {
        "scope": "Eight frames, binary state, ideal clock edges, common clear. "
        "No skew, metastability, physical reset or eventual service guarantee.",
        "engine": subprocess.check_output(["yosys", "-V"], text=True).strip(),
        "sha256": sources,
        "induction": proofs,
        "negative_controls": examples,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    args = cli.parse_args()
    report = run(args.folder)
    (args.folder / "fifo.json").write_text(json.dumps(report, indent=2) + "\n")
