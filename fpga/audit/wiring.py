# SPDX-License-Identifier: MIT
"""Review proposed signal counts and optional CubeMX functions. No pin placement."""

import argparse
import csv
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

FPGA = Path(__file__).resolve().parents[1]


def check_reservations():
    study = json.loads((FPGA / "reports/audit/board.json").read_text(encoding="utf8"))
    expected = {
        (bank, use["label"]): use["pads"]
        for bank, result in study["banks"].items()
        for use in result["uses"]
    }
    counts = Counter()
    seen = set()
    with (FPGA / "contracts/board-signals.csv").open(encoding="utf8", newline="") as f:
        for row in csv.DictReader(f):
            bank = row["Bank"]
            key = bank, row["Budget group"]
            if float(row["VCCO_V"]) != study["banks"][bank]["vcco"]:
                raise ValueError(("I/O voltage", key))
            width = 0
            for net in row["Proposed signals"].split():
                field = re.fullmatch(r"([A-Z][A-Z0-9_]*)(?:\[(\d+):0\])?", net)
                if not field or field[1] in seen:
                    raise ValueError(("Invalid or repeated name", net))
                seen.add(field[1])
                width += int(field[2] or "0") + 1
            if width != int(row["Pads"]):
                raise ValueError(("Signal width", row))
            counts[key] += width
    if counts != expected:
        raise ValueError(
            ("Group mismatch", counts - Counter(expected), Counter(expected) - counts)
        )
    base = sum(v for (bank, _), v in counts.items() if bank not in {"34", "35"})
    full = sum(counts.values())
    if (base, full) != (study["pads_without_memory"], study["pads_with_memory"]):
        raise ValueError("Profile mismatch")
    print(
        f"PASS {len(counts)} groups across six banks, {base} base and {full} with DDR"
    )


def check_controller(xml):
    # Read the two USB lines, eight SAI connections and six SDIO wires from
    # the engineering guide. Do not redistribute the manufacturer's database.
    doc = (FPGA / "docs/FPGA-INTERCONNECT.md").read_text(encoding="utf8")
    routes = [
        (func, gpio, ball)
        for gpio, ball, func in re.findall(
            r"(PM[56]), ball ([A-Z]\d+), `(OTG_HS_D[MP])`", doc
        )
    ]
    routes = [("USB_" + f, g, b) for f, g, b in routes]
    routes += re.findall(
        r"(SAI[12]_(?:SCK|FS|SD)_[AB]) · (P[A-Z]\d+) / ([A-Z]\d+)", doc
    )
    routes += re.findall(r"\| (SDMMC1_\w+) \| (P[A-Z]\d+) / ([A-Z]\d+)", doc)
    required = {"USB_OTG_HS_DM", "USB_OTG_HS_DP"}
    required.update(f"SDMMC1_{name}" for name in ("CK", "CMD", "D0", "D1", "D2", "D3"))
    required.update(
        f"SAI{i}_{name}" for i in (1, 2) for name in ("FS_A", "SCK_A", "SD_A", "SD_B")
    )
    if {f for f, _, _ in routes} != required or len(routes) != len(required):
        raise ValueError(("Missing or repeated STM32 function", routes))
    with (FPGA / "contracts/controller-pins.csv").open(encoding="utf8") as f:
        extra = list(csv.DictReader(f))
    if len({r["net"] for r in extra}) != 30:
        raise ValueError("Controller proposal needs 30 distinct nets")
    routes.extend((r["function"], r["gpio"], r["ball"]) for r in extra)
    if len({b for _, _, b in routes}) != len(routes):
        raise ValueError("STM32 ball conflict")
    device = ET.parse(xml).getroot()
    valid = {
        (sig.get("Name"), pin.get("Name"), pin.get("Position"))
        for pin in device.findall("{*}Pin")
        for sig in pin.findall("{*}Signal")
    }
    if set(routes) - valid:
        raise ValueError(("Missing CubeMX pin function", set(routes) - valid))
    print(f"PASS {len(routes)} distinct USB, SAI, SDIO and control balls in {xml.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cubemx", type=Path, help="Path to STM32H7S3L8Hx.xml")
    args = parser.parse_args()
    check_reservations()
    if args.cubemx:
        check_controller(args.cubemx)
