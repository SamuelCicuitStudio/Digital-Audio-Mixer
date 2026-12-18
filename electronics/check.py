# SPDX-License-Identifier: MIT
"""Check exported KiCad edges and the Studio drafts, one existing run at a time."""
import csv
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parent
build = root.parent / "fpga/build"
run = build / sys.argv[1]


def require(ok, label):
    if not ok:
        raise ValueError(label)


with (root / "boards.csv").open() as f:
    boards = list(csv.DictReader(f))
require(len(boards) == 10, "board count")
for board in boards:
    name = board["board"]
    svg = ET.parse(build / (name+"-edge.svg")).getroot()
    pcb = (root / "outlines" / (name+".kicad_pcb")).read_text()
    require(pcb.count('(layer "Edge.Cuts")') == 1, name)
    for axis in ("width", "height"):
        # KiCad crops SVG page size to plot grid.
        require(abs(float(svg.get(axis).removesuffix("mm")) - float(board[axis])) < 0.05, name)
with (root / "interfaces.csv").open() as f:
    positions = list(csv.DictReader(f))
ports = {r["group"] for r in positions}
require(len(positions) == 139 and len(ports) == 11, "interfaces")
for port in sorted(ports):
    path = run / ("level" if port == "JLEVEL" else port)
    info = json.loads((path / "summary.json").read_text())
    size = 2*sum(r["group"] == port for r in positions)
    require(info["drawing"] == "verified" and info["drawingWarnings"] == 0, port)
    require(info["sourcePinsChecked"] == info["terminals"] == size, port)
    require(info["pages"] == 1 and not info["visibility"]["printedConflicts"], port)
    sheet = root / "sheets" / info["root"]
    require(sheet.read_text(encoding="utf8") == (path / sheet.name).read_text(encoding="utf8"), port)
    require(info["root"] == "Betty"+port+".kicad_sch", port)
print("PASS 10 KiCad edge exports, 11 Studio drafts, 278 source terminals")
