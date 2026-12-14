# SPDX-License-Identifier: MIT
"""Extract aggregate counts from the installed ISE MIG 7 Series v2.0 catalog."""

import hashlib
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET


def inventory(root):
    files = {}

    def read(path):
        f = root / path
        if not f.exists():
            f = root / f.name
        files[f.name] = hashlib.sha256(f.read_bytes()).hexdigest()
        return ET.parse(f)

    package = "fpga_tlib/artix7/7a/xc7a200tfbg484"
    pads = read(package + "_pkg.xml")
    part = read(package + "_tlib.xml")
    if pads.getroot().get("type") != "xc7a200tfbg484":
        raise ValueError("wrong package")
    banks = {}
    for b in pads.iter("BankInfo"):
        names = [p.get("IOType") for p in b]

        def count(tag, labels=names):
            return sum(tag in n for n in labels)

        pairs = {m[1] for n in names if (m := re.match(r"IO_L(\d+)P_T", n))}
        complements = {m[1] for n in names if (m := re.match(r"IO_L(\d+)N_T", n))}
        if pairs != complements:
            raise ValueError((pairs - complements, complements - pairs))
        banks[b.get("Bank")] = {
            "user": len(names),
            "pairs": len(pairs),
            "DQS_pairs": count("DQS") // 2,
            "MRCC_pairs": count("MRCC") // 2,
            "SRCC_pairs": count("SRCC") // 2,
            "VREF_pads": count("VREF"),
        }
    for b in part.iter("BankInfo"):
        if int(b.get("Numberofpins")) != banks.get(b.get("Bank"), {}).get("user", 0):
            raise ValueError("catalog mismatch")
    groups = [
        [b.text for b in group if b.text != "NIL"]
        for group in part.iter("AdjacentBanks")
    ]
    exemplars = {}
    for flavor in ("j", "k"):
        m = read(f"mem_tlib/ddr3_sdram/components/mt41{flavor}128m16xx-15e.xml")
        widths = [
            int(i)
            for i in m.find(".//Sets[@name='DataWidth']").get("values").split(",")
        ]
        voltage = m.find(".//SignalGroup[@name='Data']").get("IOVoltage")
        if 16 not in widths:
            raise ValueError("x16 missing")
        exemplars[voltage] = {
            "catalog_widths_only": widths,
            "signals": [p.get("name") for p in m.iter("SignalName")],
        }
    result = {
        "library": "ISE 14.7 MIG 7 Series v2.0 Artix-7 FBG484",
        "source_sha256": files,
        "groups": groups,
        "banks": banks,
        "totals": {k: sum(b[k] for b in banks.values()) for k in banks["16"]},
        "examples": exemplars,
        "scope": "Catalog entries only. Pair capabilities overlap. No generated core, validated pinout, timing model, memory choice or electrical qualification.",
    }
    if result["totals"]["user"] != 285 or set(exemplars) != {"1.5V", "1.35V"}:
        raise ValueError("unexpected inventory")
    return result


if __name__ == "__main__":
    data = inventory(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(
        json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(data["totals"])
