# SPDX-License-Identifier: MIT
"""Replay all reachable map IDs and prove that LINK never activates ID zero."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

BASE = "51d20777b564158488f9199d179ec8e530ca2b3d94b6cb9aa349489bfc2db7ba"
SOURCE = Path("rtl/betty_link/management/map_lease.v")
BENCH = Path("audit/map_limit.v")
RUNNER = Path("audit/map_limit.py")
PROPERTY = """
    // Lease and staged state must jointly rule out an increment to zero.
    assign invariant = (!armed || staged) &&
        (active==0 || lease!=0) &&
        (!staged || (lease!=0 && active!=16'hffff)) &&
        (!applied || (active!=0 && !staged && !armed));
endmodule
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def execute(folder, command, log):
    result = subprocess.run(
        command, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    )
    (folder / log).write_bytes(result.stdout)
    if result.returncode:
        raise RuntimeError((command, result.stdout[-300:]))
    return result.stdout.decode().splitlines()


def run(folder, source, previous):
    folder.mkdir()
    (folder / "map.v").write_bytes(source)
    (folder / "tb.v").write_bytes(BENCH.read_bytes())
    execute(
        folder,
        [
            "iverilog",
            "-g2001",
            "-Wall",
            "-s",
            "tb_map_limit",
            "-o",
            "sim",
            "map.v",
            "tb.v",
        ],
        "compile.log",
    )
    lines = execute(folder, ["vvp", "sim"], "run.log")
    results = [s for s in lines if s.startswith("BOUNDARY")]
    expected = (
        [
            "BOUNDARY epoch=0 requested=1 acks=11 applied=1 active=1",
            "BOUNDARY epoch=1 requested=0 acks=11 applied=1 active=0",
        ]
        if previous
        else [
            "BOUNDARY epoch=0 requested=1 acks=00 applied=0 active=0",
            "BOUNDARY epoch=1 requested=0 acks=00 applied=0 active=65535",
        ]
    )
    final = "PASS map_limit sequential=65535 stale=1 restored=1 withdrawn=1"
    if (
        results != expected
        or lines.count(final) != 1
        or any(s.startswith(("FAIL", "ERROR", "FATAL")) for s in lines)
    ):
        raise ValueError(lines[-6:])
    code = source.decode()
    port = "output reg ack,reject,applied,staged,armed"
    if code.count(port) != 1 or code.count("endmodule") != 1:
        raise ValueError("unexpected map module")
    proof = code.replace(port, port + ", output wire invariant").replace(
        "endmodule", PROPERTY
    )
    (folder / "proof.v").write_bytes(proof.encode())
    checks = {}
    for name, signal in [("reset", "rst"), ("step", "invariant")]:
        counterexample = previous and name == "step"
        command = (
            "read_verilog proof.v; prep -top map_lease; "
            f"sat -seq 2 -prove-skip 1 -set-at 1 {signal} 1 -prove invariant 1 "
            + ("-falsify" if counterexample else "-verify")
        )
        output = execute(folder, ["yosys", "-p", command], name + ".log")
        sat = [s for s in output if s.startswith("SAT proof finished")]
        expected_status = "FAIL" if counterexample else "SUCCESS"
        if len(sat) != 1 or expected_status not in sat[0]:
            raise ValueError(sat)
        checks[name] = {"command": command, "result": sat[0]}
    return {
        "map_sha256": sha(source),
        "observations": results,
        "test": final,
        "instrumented": sha(proof.encode()),
        "induction": checks,
    }


def compare(out):
    out.mkdir()
    ref = subprocess.check_output(["git", "show", f"{BASE}:fpga/{SOURCE.as_posix()}"])
    actual = SOURCE.read_bytes()
    return {
        "scope": "map_lease with independent commands. No physical line, session allocator, synchronized clocks or packet authentication.",
        "baseline_commit": BASE,
        "tools": {
            "iverilog": execute(out, ["iverilog", "-V"], "iv.log")[0],
            "yosys": execute(out, ["yosys", "-V"], "yosys.log")[0],
        },
        "hashes": {p.as_posix(): sha(p.read_bytes()) for p in (BENCH, RUNNER)},
        "X": run(out / "X", ref, True),
        "Y": run(out / "Y", actual, False),
    }


if __name__ == "__main__":
    data = compare(Path(sys.argv[1]))
    Path(sys.argv[2]).write_bytes((json.dumps(data, indent=2) + "\n").encode())
    print("PASS map lease", data["Y"]["observations"])
