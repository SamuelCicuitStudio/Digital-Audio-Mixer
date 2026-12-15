# SPDX-License-Identifier: MIT
"""Verify the generated Main RTL against reference audio, captures and hierarchy."""

import json
import re
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from pa_system import ROOT, prepare, require
from stage_check import corruptions, digest, manifest, verify_file


def check_inputs(folder):
    sources = manifest(folder / "sources", ROOT)
    inputs = manifest(folder / "inputs", folder)
    baseline = ROOT / "reports/audit/main-stage-U.json"
    reference = json.loads(baseline.read_text())
    additions = {
        "experiments/main_pair/" + p
        for p in (
            "pa_system.py",
            "pa_run.sh",
            "pa_profile.v",
            "pa_wires.vh",
            "pa_upload.vh",
        )
    }
    late = {
        "reference_models/fixed_point/" + f + ".py" for f in ("arithmetic", "filters")
    }
    expected = (
        set(reference["sources_sha256"]) - {"experiments/main_pair/stage.sh"} - late
    )
    require(
        set(sources) == expected | additions,
        ("source set", set(sources) ^ (expected | additions)),
    )
    for name in late:
        sources[name] = digest(ROOT / name)
    require(
        set(inputs) == set(reference["inputs_sha256"]) | {"keep.f"}, "input manifest"
    )
    with TemporaryDirectory() as td:
        target = Path(td)
        prepare(target)
        for name in ("profiles.hex", "keep.f", "trial_top.v", "tb_line_dsp.v"):
            require(digest(target / name) == inputs[name], ("regeneration", name))
    for name in ("profiles.hex", "line.hex", "system.arp"):
        require(inputs[name] == reference["inputs_sha256"][name], ("stimulus", name))
    return sources, inputs, reference


def independent(folder, iv):
    lines = (iv / "iv.log").read_text().splitlines()
    require(
        lines[:2]
        == [
            "LINE rate=192000 pc=0 frames=76 checked=312 peak=616",
            "PASS full_line rounds=1 checks=312",
        ],
        "independent run",
    )
    require(not any("FAIL" in s or "ERROR" in s for s in lines), "simulation failure")
    counts = {}
    for file, col in [("pa.log", 1), ("strip.log", 0)]:
        expected = [
            l.split()
            for l in (folder / file).read_text().splitlines()
            if l.split()[col] == "6"
        ]
        observed = [l.split() for l in (iv / file).read_text().splitlines()]
        require(expected and expected == observed, ("192 kHz cross-check", file))
        counts[file] = len(observed)
    for file in ("profiles.hex", "system.arp", "line.hex"):
        require(digest(iv / file) == digest(folder / file), ("fixture", file))
    return counts


def costs(mapping, folder):
    hashed = manifest(mapping / "map.inputs", ROOT)
    paths = (folder / "keep.f").read_text().splitlines()
    require(len(hashed) == len(paths) + 3, "mapping inputs")
    for name in paths:
        require(name in hashed, ("mapped file", name))
    for name in ["keep.f", "trial_top.v"]:
        require(
            hashed[(mapping / name).resolve().relative_to(ROOT).as_posix()]
            == digest(folder / name),
            ("common file", name),
        )
    design = json.loads((mapping / "hier.json").read_text())["modules"]
    require(len(design["betty_system"]["ports"]) == 36, "top interface")
    counts = Counter()

    def descend(key):
        module = design[key]
        counts[module["attributes"].get("hdlname", key).lstrip(chr(92))] += 1
        for cell in module["cells"].values():
            require("latch" not in cell["type"].lower(), "latch")
            if cell["type"] in design:
                descend(cell["type"])

    descend("betty_system")
    for module, n in (
        ("betty_strip", 12),
        ("link_path", 2),
        ("main_pair", 1),
        ("pa_profile", 1),
        ("main_node", 1),
        ("main_stage", 1),
    ):
        require(counts[module] == n, ("hierarchy", module, counts[module]))
    require(
        "Found and reported 0 problems." in (mapping / "hier.log").read_text(),
        "structural errors",
    )
    prior = json.loads((ROOT / "reports/audit/structure-W.json").read_text())
    tool = (mapping / "map.version").read_text().strip()
    require(prior["tools"][0] == tool, "tool mismatch")
    for name, expected in prior["files"].items():
        if name.startswith("rtl/"):
            require(digest(ROOT / name) == expected, ("W comparison", name))
    mapped = json.loads((mapping / "xc7.json").read_text())
    raw = mapped["design"]["num_cells_by_type"]
    current = Counter()
    before = Counter()
    for group in ("LUT", "FD", "DSP48", "RAMB18", "RAMB36", "CARRY", "SRL"):
        current[group] = sum(
            n for part, n in raw.items() if part.lstrip(chr(92)).startswith(group)
        )
        before[group] = sum(
            c.get(group, 0) for c in prior["xc7_direct_cost_by_type"].values()
        )
        require(current[group] > 0 or before[group] == 0, ("empty cell count", group))
    return {
        "tool": tool,
        "top_ports": 36,
        "instances": counts,
        "unmodified_W": before,
        "experiment": current,
        "difference": {k: v - before[k] for k, v in current.items()},
        "primitives": raw,
    }


def evaluate(folder, iv, mapping):
    sources, inputs, reference = check_inputs(folder)
    guard = manifest(folder / "guard.sources", ROOT)
    require(
        set(guard)
        == {
            "rtl/dsp/dynamics/strip_bank.v",
            "experiments/main_pair/pa_profile.sh",
            "experiments/main_pair/pa_profile.v",
            "experiments/main_pair/tb_pa_profile.v",
        },
        "upload test sources",
    )
    sources.update(guard)
    for name in ("guard.iv", "guard.vl"):
        require(
            (folder / name).read_text().splitlines()[0]
            == "PASS pa_profile legal=90 denied=28",
            name,
        )
    for name in ("profiles.hex", "line.hex", "system.arp"):
        require(digest(folder / "dense" / name) == inputs[name], ("dense", name))
    results = [verify_file(folder, False), verify_file(folder / "dense", True)]
    require(results == reference["layouts"], "original U audio and queue hashes")
    negative = corruptions(folder)
    require(negative == reference["rejected_trace_mutations"], "sensitivity")
    for name in [
        "experiments/main_pair/" + p for p in ("pa_check.py", "pa_map.sh", "pa_iv.sh")
    ] + ["reports/audit/main-stage-U.json", "reports/audit/structure-W.json"]:
        sources[name] = digest(ROOT / name)
    versions = (folder / "guard.version").read_text().splitlines()
    warnings = Counter(
        re.findall(r"^%Warning-([A-Z0-9_]+):", (folder / "lint.log").read_text(), re.MULTILINE)
    )
    return {
        "scope": "Separate B31 candidate on W. Static profile loaded before first tick. Ideal digital timing. No in-service handover, placement, route, pin or hardware result.",
        "simulators": [versions[0], (folder / "version").read_text().strip()],
        "upload_tests_per_engine": {"permitted": 90, "denied": 28},
        "layouts": results,
        "matches_U_traces": True,
        "independent_192kHz_matching_records": independent(folder, iv),
        "rejected_trace_mutations": negative,
        "logic_only": costs(mapping, folder),
        "verilator_warnings": warnings,
        "sources_sha256": sources,
        "inputs_sha256": inputs,
    }


if __name__ == "__main__":
    main, iv, mapping, output = map(Path, sys.argv[1:])
    data = evaluate(main, iv, mapping)
    output.write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n",
        encoding="ascii",
        newline="\n",
    )
    print(
        "PASS",
        data["independent_192kHz_matching_records"],
        data["logic_only"]["difference"],
    )
