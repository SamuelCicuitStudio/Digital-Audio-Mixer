# SPDX-License-Identifier: MIT
"""Independent generic synthesis characterization. Cell counts have no area units."""

import argparse
import hashlib
import json
from collections import Counter
from functools import cache
from pathlib import Path

TOPS = (
    "stream_biquad",
    "sample_gain",
    "linked_dynamics",
    "bus_mac",
    "route_table",
    "link_rx",
)
GATES = {"$_AND_", "$_OR_", "$_XOR_", "$_MUX_", "$_NOT_"}


def characterize(folder, name):
    net = json.loads((folder / (name + ".json")).read_bytes())["modules"][name]
    coarse = json.loads((folder / (name + ".coarse.json")).read_bytes())["design"]
    logic = json.loads((folder / (name + ".logic.json")).read_bytes())["design"]
    counts = Counter()
    srams = []
    upstream = {}
    loads = Counter()
    for cell in net["cells"].values():
        kind = cell["type"]
        counts[kind] += 1
        pins = cell["connections"]
        inputs = []
        for pin, arr in pins.items():
            if cell["port_directions"][pin] == "input":
                inputs.extend(arr)
                if pin not in ("C", "CLK", "WR_CLK", "RD_CLK"):
                    loads.update(b for b in arr if isinstance(b, int))
        if kind in GATES:
            out = pins["Y"]
            if len(out) != 1 or out[0] in upstream:
                raise ValueError("logic drivers")
            upstream[out[0]] = inputs
        elif kind == "$mem_v2":
            p = cell["parameters"]
            srams.append(
                {
                    key.lower(): int(p[key], 2)
                    for key in [
                        "WIDTH",
                        "SIZE",
                        "RD_PORTS",
                        "WR_PORTS",
                        "RD_CLK_ENABLE",
                        "WR_CLK_ENABLE",
                    ]
                }
            )
        elif not kind.startswith("$_") or "DFF" not in kind:
            raise ValueError("unclassified cell " + kind)

    @cache
    def hops(bit):
        return 0 if bit not in upstream else 1 + max(hops(p) for p in upstream[bit])

    if counts != Counter(logic["num_cells_by_type"]) or logic["num_processes"]:
        raise ValueError("incomplete or inconsistent statistics")
    return {
        "coarse": coarse["num_cells_by_type"],
        "logic": dict(sorted(counts.items())),
        "primitive_logic": len(upstream),
        "ff_bits": sum(n for t, n in counts.items() if "DFF" in t),
        "abstract_arrays": srams,
        "array_bits": sum(m["width"] * m["size"] for m in srams),
        "max_gate_levels_between_boundaries": max(map(hops, upstream)),
        "max_nonclock_pin_loads": max(loads.values()),
    }


def generate(folder):
    recorded = {
        f: h
        for h, f in (
            line.split(maxsplit=1)
            for line in (folder / "sources").read_text().splitlines()
        )
    }
    actual = {
        p.as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(Path("rtl").rglob("*.v"))
    }
    if actual != recorded:
        raise ValueError("RTL mismatch")
    return {
        "scope": "Isolated default parameters, flattened. Yosys ABC simple gates. Register pins, ports and abstract memories bound logic cones. Asynchronous memory access time and function are excluded from logic depth. No Liberty, floorplan, DFT or timing. No actual size, performance or power.",
        "tool": (folder / "version").read_text().strip(),
        "sha256": actual,
        "modules": {n: characterize(folder, n) for n in TOPS},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    result = generate(args.folder)
    args.report.write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    for name, entry in result["modules"].items():
        print(
            name,
            *[
                entry[key]
                for key in [
                    "primitive_logic",
                    "ff_bits",
                    "array_bits",
                    "max_gate_levels_between_boundaries",
                    "max_nonclock_pin_loads",
                ]
            ],
        )
