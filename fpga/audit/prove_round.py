# SPDX-License-Identifier: MIT
"""Yosys SAT checks for all elaborated BETTY round_sat widths. Run in fpga/."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

DUT = "rtl/dsp/arithmetic/round_sat.v"
MITER = "audit/round_miter.v"


def run(script):
    return subprocess.run(
        ["yosys", "-p", script], text=True, check=True, stdout=subprocess.PIPE
    ).stdout


def prove(folder):
    folder.mkdir(parents=True, exist_ok=True)
    rtl = [
        f
        for f in Path("simulation/system.f").read_text().splitlines()
        if f.startswith("rtl/")
    ]
    if DUT not in rtl:
        raise ValueError("missing DUT")
    design = folder / "tree.json"
    run(
        f"read_verilog -defer {' '.join(rtl)}; hierarchy -check -top betty_system; proc; opt; check -assert; write_json {design}"
    )
    tree = json.loads(design.read_bytes())["modules"]
    formats = set()
    for module, fields in tree.items():
        if module.split(chr(92))[-1] == "round_sat":
            params = fields["parameter_default_values"]
            formats.add(
                tuple(int(params[k], 2) for k in ("IN_BITS", "DROP", "OUT_BITS"))
            )
    if not formats or min(f for _, f, _ in formats) < 2:
        raise ValueError("empty design or unsupported drop")
    checks = []
    for w, f, n in sorted(formats):
        for bad in (0, 1):
            flag = "-verify" if not bad else "-falsify"
            cmd = (
                f"read_verilog {DUT} {MITER}; chparam -set W {w} -set F {f} -set N {n} -set BAD_TIE {bad} round_miter; "
                f"prep -top round_miter -flatten; sat {flag} -prove mismatch 0 -show value"
            )
            log = run(cmd)
            (folder / f"round_{w}_{f}_{n}_{bad}.log").write_text(log)
            match = (
                "SAT proof finished - model found: FAIL!"
                if bad
                else "SAT proof finished - no model found: SUCCESS!"
            )
            if match not in log:
                raise ValueError("missing solver verdict")
        checks.append(
            {
                "input_bits": w,
                "drop": f,
                "output_bits": n,
                "proved_all_binary_inputs": True,
                "incorrect_tie_rule_rejected": True,
            }
        )
    return {
        "scope": "Combinational integer result and clip flag. No X/Z inputs, timing, upstream overflow or FPGA equivalence.",
        "tool": subprocess.check_output(["yosys", "-V"], text=True).strip(),
        "sources": {
            p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in [*rtl, MITER]
        },
        "results": checks,
    }


if __name__ == "__main__":
    out = prove(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(
        json.dumps(out, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(len(out["results"]), "formats proved and negative controls rejected")
