# SPDX-License-Identifier: MIT
"""Check the Studio interface drafts, one existing run at a time."""
import csv
import json
from pathlib import Path
import sys

root = (Path(__file__).resolve().parents[2] / "electronics")
build = root.parent / "fpga/build"
run = build / sys.argv[1]


def require(ok, label):
    if not ok:
        raise ValueError(label)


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
print("PASS 11 Studio drafts, 278 source terminals")
