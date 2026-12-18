# SPDX-License-Identifier: MIT
"""Inventory the checked-out system. Preserve elaborated counts and direct cell costs."""

import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def read(directory, report):
    rtl = Path("simulation/system.f").read_text().splitlines()
    files = [Path(x) for x in rtl if x.startswith("rtl/")]
    project = Path("projects/ise/system.xise")
    design = ET.parse(project)
    key = "{http://www.xilinx.com/XMLSchema}name"
    declared = [
        (project.parent / node.get(key)).resolve().relative_to(root)
        for node in design.findall(".//{*}file")
        if node.get(key).endswith(".v") and "rtl/" in node.get(key)
    ]
    if sorted(files) != sorted(declared) or len(set(files)) != len(files):
        raise ValueError("ISE and simulation manifests disagree")
    data = json.loads((directory / "hier.json").read_text())["modules"]
    counts = Counter()
    edges = Counter()
    aliases = {}
    fixed = set()
    omitted = set()
    for k, v in data.items():
        aliases[k] = v["attributes"].get("hdlname", k).lstrip(chr(92))

    def visit(module):
        parent = aliases[module]
        counts[parent] += 1
        for cell in data[module]["cells"].values():
            child = cell["type"]
            if child not in data:
                continue
            typ = aliases[child]
            line = re.match(r".*?\.v:\d+", cell["attributes"]["src"]).group(0)
            edges[(parent, typ, line)] += 1
            for port, d in data[child]["ports"].items():
                value = cell["connections"].get(port, [])
                if not value:
                    omitted.add((line, typ, port))
                elif d["direction"] == "input" and all(
                    isinstance(b, str) for b in value
                ):
                    fixed.add((line, typ, port, "".join(value[::-1])))
            visit(child)

    visit("betty_system")
    assert counts["betty_strip"] == 12 and counts["link_stream"] == 2
    modules = {
        m: p.as_posix()
        for p in Path("rtl").rglob("*.v")
        for m in re.findall(r"^module\s+(\w+)", p.read_text(), re.MULTILINE)
    }
    assert set(counts) <= modules.keys()
    lint = (directory / "lint.log").read_text()
    if "%Error" in lint:
        raise ValueError("lint failure")
    warns = Counter(re.findall("^%Warning-(\\w+):", lint, re.MULTILINE))
    if re.search(
        r"^\s+\$[a-z]*latch\s+\d", (directory / "hier.log").read_text(), re.MULTILINE
    ):
        raise ValueError("possible unintended latch")
    result = {
        "tools": (directory / "tools").read_text().splitlines(),
        "top": "betty_system",
        "manifest_matches_ise": True,
        "lint_warnings": warns,
        "elaborated_instances": counts,
        "source_by_module": modules,
        "outside_top": sorted(modules.keys() - counts.keys()),
        "edges": [
            {"parent": p, "child": c, "site": s, "total": n}
            for (p, c, s), n in sorted(edges.items())
        ],
        "constant_inputs": sorted(fixed),
        "omitted_ports": sorted(omitted),
        "files": {
            p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(files + [project, Path("simulation/system.f")])
        },
    }
    mapped = json.loads((directory / "xc7.json").read_text())
    costs = defaultdict(Counter)

    def add(module, scale=1):
        name = module.lstrip(chr(92)).split(chr(92))
        typ = name[1] if name[0].startswith("$paramod") else name[0]
        costs[typ]["instances"] += scale
        for part, count in mapped["modules"][module]["num_cells_by_type"].items():
            key = part if part in mapped["modules"] else chr(92) + part
            if key in mapped["modules"] and not re.match(
                r"^(LUT|FD|RAM|DSP|MUX|INV|CARRY|SRL)", part.lstrip(chr(92))
            ):
                add(key, count * scale)
            else:
                primitive = part.lstrip(chr(92))
                name = next(
                    (
                        k
                        for k in (
                            "LUT",
                            "FD",
                            "RAMB36",
                            "RAMB18",
                            "RAM",
                            "DSP48",
                            "SRL",
                            "CARRY",
                            "MUX",
                        )
                        if primitive.startswith(k)
                    ),
                    primitive,
                )
                costs[typ][name] += count * scale

    add(chr(92) + "betty_system")
    if costs["betty_strip"]["instances"] != 12:
        raise ValueError(costs.keys())
    result["xc7_direct_cost_by_type"] = costs
    result["cost_scope"] = (
        "Independent Yosys xc7, hierarchical, no pads or global clock buffers. Costs exclude children, sum all specializations and instances. No placement or timing."
    )
    report.parent.mkdir(exist_ok=True, parents=True)
    report.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="ascii",
        newline="\n",
    )
    print(
        "PASS",
        len(modules),
        "declared",
        len(counts),
        "types in design",
        sum(counts.values()),
        "instances",
        sum(warns.values()),
        "lint warnings",
    )


if __name__ == "__main__":
    read(Path(sys.argv[1]), Path(sys.argv[2]))
