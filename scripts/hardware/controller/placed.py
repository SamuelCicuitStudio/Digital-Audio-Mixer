# SPDX-License-Identifier: MIT
"""Use KiCad's pcbnew Python to compare the installed MAIN and CORE footprints."""
import argparse
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

import pcbnew as pcb
from landings import MECH, PARTS, installed, read
from netlist import CORE, compare, require


def inspect(folder, name):
    size = next(r for r in read(MECH / "tables/board-sizes.csv") if r["id"] == name)
    board = pcb.LoadBoard(str(folder / f"BETTY-{name}.kicad_pcb"))
    require(board.GetCopperLayerCount() == (6 if name == "MAIN" else 10), name)
    origin = board.GetDesignSettings().GetAuxOrigin()
    box = board.GetBoardEdgesBoundingBox()
    require(abs(box.GetLeft()-origin.x) <= pcb.FromMM(.026) and
            abs(box.GetTop()-origin.y) <= pcb.FromMM(.026), "Assembly origin differs from board")

    def case(at):
        return (round(float(size["X0"]) + pcb.ToMM(at.x-origin.x), 3),
                round(float(size["D1"]) - pcb.ToMM(at.y-origin.y), 3))

    xml = ET.parse(folder / "netlist.xml")
    nets = {(pin.get("ref"), pin.get("pin")): net.get("name")
            for net in xml.findall("nets/net") for pin in net.findall("node")}
    placements = {r["reference"]: r for r in read(folder / "locations.csv")}
    parts = {f.GetReference(): f for f in board.GetFootprints()}
    require(len(parts) == len(list(board.GetFootprints())) and parts.keys() == placements.keys(),
            f"Stale or duplicate placements on {name}")
    holes = Counter()
    for ref, f in parts.items():
        row = placements[ref]
        dx, dy = f.GetPosition().x-origin.x, f.GetPosition().y-origin.y
        require(all(abs(a-b) < .0001 for a, b in (
            (pcb.ToMM(dx), float(row["x_mm"])), (pcb.ToMM(dy), float(row["y_mm"])))),
            f"{name} {ref} moved")
        require((f.GetLayer() == pcb.B_Cu) == (row["face"] == "B") and
                abs((f.GetOrientationDegrees()-float(row["angle_deg"])+180) % 360-180) < .001,
                f"{name} {ref} orientation")
        if ref.startswith("H"):
            drill, = f.Pads()
            holes[case(drill.GetPosition()) + (round(pcb.ToMM(drill.GetDrillSize().x), 3),)] += 1
            continue
        require(bool(f.GetAttributes() & pcb.FP_DNP) == (ref in {"D14", "U86", "U95"}), ref)
        for pad in f.Pads():
            if pad.GetNumber():
                require(pad.GetNetname() == nets[ref, pad.GetNumber()], f"{name} {ref}.{pad.GetNumber()}")
    target = Counter((float(r["X"]), float(r["D"]), float(r["diameter_mm"]))
                     for r in read(MECH / "tables/board-mounts.csv") if r["owner"] == name and
                     r["feature"] in ("M2.5 mezzanine", "floor post"))
    compare(target, holes, f"{name} mounting")
    axes = {r["key"]: r for r in read(MECH / "tables/board-connectors.csv") if r["board"] == name}
    positions = {}
    for i in (1, 2):
        ref = ("J30" if name == "MAIN" else "J40") + str(i)
        footprint = parts[ref]
        require(footprint.GetValue() == PARTS[name], f"Unexpected array at {ref}")
        require(footprint.GetLayer() == (pcb.F_Cu if name == "MAIN" else pcb.B_Cu), ref)
        desired = dict(installed(name, axes[f"ARRAY{i}"], size))
        locators, pads, apertures = [], {}, []
        for pad in footprint.Pads():
            xy = case(pad.GetPosition())
            if pad.GetNumber():
                require(pad.GetNumber() not in pads, f"Duplicate contact on {ref}")
                pads[pad.GetNumber()] = (*xy, round(pcb.ToMM(pad.GetSize().x), 3))
            elif pad.GetAttribute() == pcb.PAD_ATTRIB_NPTH:
                locators.append((*xy, round(pcb.ToMM(pad.GetDrillSize().x), 3)))
            elif pad.IsOnLayer(pcb.F_Paste if name == "MAIN" else pcb.B_Paste):
                apertures.append((*xy, round(pcb.ToMM(pad.GetSize().x), 3)))
        require(sorted(locators) == sorted(desired.pop(key) for key in ("NPTH1", "NPTH2")), ref)
        compare(desired, pads, ref)
        require(len(pads) == 300 and sorted(apertures) == sorted(
            (x, d, .889) for x, d, _ in pads.values()), f"{ref} stencil or land mismatch")
        positions.update({(i, key): value for key, value in pads.items()})
    print(f"{name} checked {len(parts) - len(holes)} placements and {len(holes)} mounts.")
    return positions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", type=Path, default=CORE.parent / "MAIN")
    parser.add_argument("--core", type=Path, default=CORE)
    args = parser.parse_args()
    compare(inspect(args.main, "MAIN"), inspect(args.core, "CORE"), "Installed contacts")
    print("All 600 installed contact centres and diameters coincide across the stack.")
