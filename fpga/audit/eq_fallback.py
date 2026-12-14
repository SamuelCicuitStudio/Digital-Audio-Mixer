# SPDX-License-Identifier: MIT
"""Compare fixed phase offsets in scratch designs. Run from fpga/."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SOURCES = [
    Path(x)
    for x in Path("simulation/system.f").read_text().splitlines()
    if x.startswith("rtl/")
]
EQ = Path("rtl/dsp/filters/strip_eq.v")
MIX = Path("rtl/mixer/system_mixer.v")
MONO = Path("simulation/system/tb_mono.v")
SYSTEM = Path("simulation/system/tb_system.v")
# Maximum bells, capture phase, number of programmed bells.
CASES = [(8, 230, 8), (8, 206, 8), (8, 230, 6), (6, 230, 6), (6, 190, 6)]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sources():
    files = SOURCES + [
        EQ,
        MIX,
        MONO,
        SYSTEM,
        Path("simulation/system.f"),
        Path("tests/vectors/mono.py"),
        Path("audit/eq_fallback.py"),
    ]
    files += [
        Path(f"reference_models/{m}.py")
        for m in ("fixed_point/strip", "floating_point/strip", "floating_point/mono")
    ]
    return {str(p.as_posix()): sha(p) for p in files}


def replace(s, old, new, expected=1):
    if s.count(old) != expected:
        raise ValueError(old)
    return s.replace(old, new)


def prepare(root):
    # Keep the reference model and 585-word transaction. Move the edits
    # from bell 8 to bell 6 and pad the unused slots with identities.
    root.mkdir()
    for points in (6, 8):
        folder = root / str(points)
        script = Path("tests/vectors/mono.py")
        code = script.read_text()
        if points == 6:
            code = replace(code, "2800, 5600, 11000", "2800")
            code = replace(code, "if i == 7", "if i == 5")
        folder.mkdir()
        code = replace(code, "Path(__file__).resolve().parents[2]", "Path.cwd()")
        code = replace(
            code, 'out = ROOT / "build"', 'out = Path(__file__).parent / "build"'
        )
        vector_file = folder / "mono.py"
        vector_file.write_bytes(code.encode("utf8"))
        subprocess.run([sys.executable, vector_file], check=True)
    (root / "sources.json").write_text(json.dumps(sources(), indent=2))
    for bands, phase, points in CASES:
        dest = root / f"b{bands}_p{phase}_n{points}"
        dest.mkdir()
        for p in (root / str(points) / "build/vectors").glob("mono.*"):
            shutil.copyfile(p, dest / p.name)
        for ext in ("arp", "net", "cfg", "dac"):
            name = "system." + ext
            shutil.copyfile(Path("build/vectors") / name, dest / name)
        eq = EQ.read_text()
        if bands == 6:
            eq = replace(
                eq,
                "slot <= slot+1'b1;",
                "slot <= (MONO && slot==7) ? 4'd10 : slot+1'b1;",
            )
        mixer = MIX.read_text()
        for old, count in ((244, 3), (242, 1), (231, 1), (230, 2)):
            mixer = replace(mixer, str(old), str(old - 230 + phase), count)
        # Fixed t=225 in the bench can only observe a subset of the work.
        # Check the entire strip completion vector on every single cycle.
        clocks = 199 - 12 * (8 - bands)
        mono = replace(
            MONO.read_text(),
            "t==201 && dut.done!==12'hfff",
            f"dut.done!==(t=={clocks + 2} ? 12'hfff : 12'h000)",
        )
        mono = replace(mono, "clocks=199", f"clocks={clocks}")
        mono = replace(mono, "bands=8", f"bands={bands} active={points}")
        system = replace(
            SYSTEM.read_text(), "616 : 432", f"{phase + 386} : {phase + 202}"
        )
        system = replace(system, "bands=8", f"bands={bands}")
        for p, data in ((EQ, eq), (MIX, mixer), (MONO, mono), (SYSTEM, system)):
            (dest / p.name).write_bytes(data.encode("ascii"))
        files = [
            str((dest / p.name if p in (EQ, MIX) else p).as_posix()) for p in SOURCES
        ]
        (dest / "files.f").write_bytes(("\n".join(files) + "\n").encode("ascii"))
        inputs = {p.name: sha(p) for p in sorted(dest.iterdir())}
        (dest / "inputs.json").write_text(json.dumps(inputs, indent=2))


def verify(root, folder):
    if sources() != json.loads((root / "sources.json").read_text()):
        raise ValueError("checkout changed")
    inputs = json.loads((folder / "inputs.json").read_text())
    for name, digest in inputs.items():
        if sha(folder / name) != digest:
            raise ValueError(name)
    return inputs


def simulate(root, folder):
    verify(root, folder)
    for name in ("mono", "system"):
        top = "tb_" + name
        subprocess.run(
            [
                "iverilog",
                "-g2001",
                "-s",
                top,
                "-o",
                folder / name,
                "-f",
                folder / "files.f",
                folder / (top + ".v"),
            ],
            check=True,
        )
        log = folder / (name + ".log")
        with log.open("w") as f:
            subprocess.run(["vvp", name], cwd=folder, stdout=f, check=True)
        output = log.read_text()
        print(folder, output.strip(), flush=True)
        if "FAIL" in output or output.count("PASS " + name) != 1:
            raise ValueError(folder)
    verify(root, folder)


def synth(root):
    for bands in (8, 6):
        folder = root / f"b{bands}_p230_n6"
        verify(root, folder)
        command = (
            "read_verilog -defer rtl/dsp/arithmetic/round_sat.v "
            f"rtl/dsp/filters/filter_dot.v {folder}/strip_eq.v; "
            "hierarchy -top strip_eq -chparam MONO 1; "
            "synth_xilinx -family xc7 -top strip_eq -noiopad -noclkbuf -flatten; "
            f"tee -o {folder}/stat.json stat -json"
        )
        subprocess.run(["yosys", "-ql", folder / "map.log", "-p", command], check=True)
        verify(root, folder)


def report(root, out):
    results = []
    costs = {}
    for bands, phase, points in CASES:
        folder = root / f"b{bands}_p{phase}_n{points}"
        inputs = verify(root, folder)
        logs = {k: (folder / (k + ".log")).read_text() for k in ("mono", "system")}
        for name, text in logs.items():
            # Some vvp versions append a source location after $finish.
            logs[name] = re.sub(
                rf"(?m)^.*?/tb_{name}\.v:\d+: \$finish called at \d+ \(1ps\)\n?\Z",
                "",
                text,
            )
        clocks = 199 - 12 * (8 - bands)
        mono = (
            f"PASS mono channels=12 bands={bands} active={points} rates=3 samples=3456 "
            f"live_edits=12 isolated=1 clocks={clocks}"
        )
        peak = phase + 386
        system = [
            f"SYSTEM rate={rate} slots={125000000 // rate} peak={peak} margin={125000000 // rate - peak}"
            for rate in (48000, 96000, 192000)
        ]
        system.append(
            f"PASS system frames=60 mono=12 bands={bands} usb_to_network=1 sources=180 peak={peak} outputs=14"
        )
        if logs["mono"].splitlines() != [mono] or logs["system"].splitlines() != system:
            raise ValueError(logs)
        results.append(
            {
                "max_bells": bands,
                "mono_active_bells": points,
                "wet_capture_phase": phase,
                "strip_cycles": clocks,
                "steady_cycles": peak - 184,
                "peak_cycles": peak,
                "margin_192k": 651 - peak,
                "bench_records": [mono] + system,
                "fixture": {k: v for k, v in inputs.items() if k != "files.f"},
            }
        )
        if phase == 230 and points == 6:
            stats = json.loads((folder / "stat.json").read_text())
            cells = stats["modules"][chr(92) + "strip_eq"]["num_cells_by_type"]
            if not cells.get("DSP48E1"):
                raise ValueError(cells)
            costs[bands] = {
                "lut_primitives": sum(
                    n for k, n in cells.items() if re.fullmatch("LUT[1-6]", k)
                ),
                "ff": sum(n for k, n in cells.items() if k.startswith("FD")),
                "cells": cells,
            }
    if results[2]["fixture"]["mono.out"] != results[3]["fixture"]["mono.out"]:
        raise ValueError("different six-bell reference")
    summary = {
        "scope": "Temporary EQ sequencer and mixer schedule experiments. Mono checks wet PCM and dynamics. System uses unity DSP and the original two-scene route test. No ISE timing, physical clock or change to live RTL.",
        "versions": (root / "versions").read_text().splitlines(),
        "cases": results,
        "isolated_mono_strip_eq_xc7": costs,
        "sources": sources(),
    }
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="ascii", newline="\n")
    print("PASS", len(results), "cases", costs)


if __name__ == "__main__":
    mode, root, *args = sys.argv[1:]
    root = Path(root)
    if mode == "prepare":
        prepare(root)
    elif mode == "synth":
        synth(root)
    elif mode == "simulate":
        simulate(root, Path(args[0]))
    elif mode == "report":
        report(root, Path(args[0]))
    else:
        raise ValueError(mode)
