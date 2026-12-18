# SPDX-License-Identifier: MIT
"""Compare named logical connections with the declared internal interface."""

import hashlib
import json
import sys
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def inspect(folder):
    spec = "contracts/betty-system-v0.1.json"
    design = read(spec)
    evidence = read("reports/audit/structure-AE.json")
    rtl = {
        p
        for p in Path("simulation/system.f").read_text().splitlines()
        if p.startswith("rtl/")
    }
    sources = {
        p: h
        for h, p in (s.split() for s in (folder / "sources").read_text().splitlines())
    }
    if sources.keys() != rtl | {"simulation/system.f", spec}:
        raise ValueError("manifest")
    for path, h in sources.items():
        if sha(path) != h or (path in rtl and evidence["files"][path] != h):
            raise ValueError(path)
    hierarchy = read(folder / "hier.json")
    top = hierarchy["modules"][design["top"]]
    wanted = {p["name"]: p for g in design["groups"] for p in g["ports"]}
    if top["ports"].keys() != wanted.keys():
        raise ValueError("different names")
    pins = {}
    for name, p in top["ports"].items():
        w = wanted[name]
        bits = p["bits"]
        if (
            w["direction"] != p["direction"]
            or len(bits) != w["bits"]
            or len(set(bits)) != len(bits)
            or any(type(bit) is not int for bit in bits)
            or p.get("offset")
            or p.get("upto")
        ):
            raise ValueError(name)
        direct = []
        logic = set()
        covered = set()
        for label, cell in top["cells"].items():
            for port, wires in cell["connections"].items():
                if cell["port_directions"][port] != p["direction"]:
                    continue
                common = set(bits).intersection(wires)
                if not common:
                    continue
                covered.update(common)
                if label.startswith("$"):
                    logic.add(cell["type"])
                else:
                    if wires != bits[: len(wires)]:
                        raise ValueError((name, label, port))
                    suffix = "" if len(wires) == len(bits) else f"[{len(wires) - 1}:0]"
                    direct.append(label + "." + port + suffix)
        if covered != set(bits):
            raise ValueError(f"unconnected bits on {name}")
        pins[name] = {"named": sorted(direct), "local_cell_types": sorted(logic)}
    return {
        "scope": "Immediate named submodule connections and local logic types from Yosys before technology mapping. No physical pads or timing claims.",
        "tool": hierarchy["creator"],
        "top": design["top"],
        "source_sha256": sources,
        "ports": pins,
    }


if __name__ == "__main__":
    report = inspect(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(
        json.dumps(report, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print("PASS", len(report["ports"]), "ports including all bits")
