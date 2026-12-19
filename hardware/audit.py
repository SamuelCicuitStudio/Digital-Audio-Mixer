# SPDX-License-Identifier: MIT
"""Read only. Compare the published KiCad net partitions, parts, contract and wiring."""

import csv
import json
from pathlib import Path
from collections import defaultdict, Counter
import argparse
import re
import xml.etree.ElementTree as ET

BASE = Path(__file__).resolve().parent
SOURCE = BASE / "source"


def read(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))


def csv_rows(file):
    with file.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def source_map(board):
    pads, parts = {}, {}

    def part(ref, entry):
        require(ref not in parts, "Duplicate " + ref)
        parts[ref] = entry["fields"]
        require(all(parts[ref].get(k) for k in ("Manufacturer", "MPN", "Datasheet")), "Order identity " + ref)

    for dev in board["intent"]["devices"]:
        ref = dev["reference"]
        part(ref, dev)
        for pin in dev["pins"]:
            p, n = (pin[0], pin[2]) if isinstance(pin, list) else (pin["number"], pin.get("net"))
            key = f"{ref}.{p}"
            require(key not in pads, "Repeated contact " + key)
            pads[key] = n
    for item in board["intent"]["components"]:
        ref = item["ref"]
        part(ref, item)
        for p, n in enumerate(item["between"], 1):
            pads[ref + "." + str(p)] = n
    return pads, parts


def groups(pads):
    bins = defaultdict(set)
    for pad, net in pads.items():
        bins[net or ("open", pad)].add(pad)
    return {frozenset(group) for group in bins.values()}


def check_xml(folder, pads, parts):
    root = ET.parse(folder / "netlist.xml")
    actual = {}
    for net in root.findall("./nets/net"):
        for node in net.findall("node"):
            key = node.get("ref") + "." + node.get("pin")
            require(key not in actual, "Export repeats " + key)
            actual[key] = net.get("code")
    require(
        actual.keys() == pads.keys(),
        f"{folder.name} differing pins {sorted(actual.keys() ^ pads.keys())[:8]}",
    )
    diff = groups(actual) ^ groups(pads)
    require(not diff, f"{folder.name} split or merged nets {list(diff)[:2]}")
    refs = set()
    for comp in root.findall("./components/comp"):
        ref = comp.get("ref")
        refs.add(ref)
        for field in ("Manufacturer", "MPN", "Datasheet"):
            val = comp.findtext("./fields/field[@name='" + field + "']")
            require(val == parts[ref][field], f"{ref} lost {field} ({val})")
    require(refs == parts.keys(), "Missing references " + str(set(parts) ^ refs))


def contracts(pads):
    folder = BASE.parent / "fpga/contracts"
    fp = csv_rows(folder / "physical-pins.csv")
    for row in fp:
        net = row["net"]
        key = "U1." + row["ball"]
        require(pads[key] == (None if net == "NC" else net), "Physical contract " + key)
        if row["role"] == "new PHY adapter":
            peer, pin = row["peer"].split(".")
            chip = {"U_LA": "U21", "U_LB": "U22", "U_NET": "U20"}[peer]
            require(pads[chip + "." + pin] == net, "Wrong PHY peer " + net)
    controller = csv_rows(folder / "controller-pins.csv")
    for row in controller:
        key = "U2." + row["ball"]
        net = row["net"]
        expect = {"LEVEL_WIPER": "LEVEL_ADC"}.get(net, net)
        require(pads[key] in (expect, "MCU_" + expect), "Controller contract " + key)
    for ball, contact, net in (("E12", "2", "SWDIO"), ("D13", "4", "SWCLK")):
        require(pads["U2." + ball] == pads["J202." + contact] == net, "SWD " + net)
    for i in range(12):
        for pad, letter in ((1, "XLR_P"), (12, "XLR_N"), (9, "TRS_P"), (4, "TRS_N")):
            require(
                pads[f"U{110 + i * 10}.{pad}"] == f"F{i + 1:02}_{letter}", f"FLEX contact {i + 1} {letter}"
            )
    print(
        f"Pin contracts: {len(fp)} FPGA assignments and reserves, {len(controller)} STM32 additions, 12 FLEX sockets"
    )


def lands(library, records):
    checked = {}
    for key, (pads, parts) in records.items():
        for ref, part in parts.items():
            fp = part.get("Footprint")
            if not fp:
                continue
            if fp not in checked:
                name, land = fp.split(":")
                data = (library / (name + ".pretty") / (land + ".kicad_mod")).read_text(encoding="utf-8")
                checked[fp] = set(re.findall(r'\(pad\s+"([^"]+)"', data))
                require(checked[fp], f"Missing numbered pads in {fp}")
            expected = {pad.split(".", 1)[1] for pad in pads if pad.startswith(ref + ".")}
            require(checked[fp] == expected, f"{key} {ref} {fp} differs by {checked[fp] ^ expected}")
    print(f"{len(checked)} distinct footprint pad inventories checked")


def check(folder, library):
    manifest = read(SOURCE / "BETTY.json")
    require(set(manifest["boards"]) == {"TOP", "BOT", "NET", "USB", "HP", "MAIN"}, "Board set changed")
    allpads, allparts = {}, {}
    for key, filename in manifest["boards"].items():
        data = read(SOURCE / ("BETTY-MAIN.json" if key == "MAIN" else filename))
        pads, parts = source_map(data)
        allpads[key] = pads
        allparts[key] = parts
        total = f"{key:<5} {len(parts):4} parts {len(pads):4} pads"
        if folder:
            out = folder / key
            check_xml(out, pads, parts)
            check = read(out / "summary.json")
            count = check["sourcePinsChecked"]
            if key == "MAIN":
                # For explicit multi-block inputs Studio defers its original intent
                # check. Run the same check against the saved pre-lowering graph.
                import sys

                sys.path.insert(0, str(BASE.parent.parent / "TraceForgerouter" / "schematic-authoring"))
                from studio.integrity import pin_check

                count = pin_check(data, out / "netlist.xml")
            require(count == len(pads), "Studio pin count " + key)
            require(check["status"] not in ("blocked", "draft"), "No full run " + key)
            total += f" {check['pages']:2} pages {check['drawing']}"
        print(total)
    if library:
        lands(library, {key: (allpads[key], parts) for key, parts in allparts.items()})
    contracts(allpads["MAIN"])
    wired = set()
    expected_contacts = Counter()
    for c in manifest["cables"]:
        pair = c["from"], c["to"]
        for a, b, n in c["pins"]:
            expected_contacts[(c["id"], f"{pair[0]}.{a}", n, f"{pair[1]}.{b}", n)] += 1
            for end, p in zip(pair, (a, b)):
                pcb, ref = end.split(".")
                require(allpads[pcb][ref + "." + str(p)] == n, "Mismatch " + end + "." + str(p))
                require((end, p) not in wired, "Duplicate harness pin")
                wired.add((end, p))
    require(len(wired) == 210, "Cable count")
    if folder:
        contacts = csv_rows(folder / "harness.csv")
        require(len(contacts) == 105, "Studio harness size")
        columns = ("cable", "from", "fromNet", "to", "toNet")
        published = Counter(tuple(row[k] for k in columns) for row in contacts)
        require(published == expected_contacts, f"Harness mismatch {list((expected_contacts - published))[:3]}")
    print("105 inter-board contacts, both ends accounted for")
    print("Missing footprints by part number")
    missing = Counter(
        p["MPN"] for entries in allparts.values() for p in entries.values() if not p.get("Footprint")
    )
    for pn, count in sorted(missing.items()):
        print(f"  {pn}: {count}")
    print("MAIN single-terminal signals for review")
    names = Counter(n for n in allpads["MAIN"].values() if n)
    orphan = {n for n, count in names.items() if count == 1}
    print(" ".join(sorted(orphan)))
    require(
        orphan == {k + "_G" for k in ("LA", "LB", "NET")}, "Review single-ended connections " + str(orphan)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--folder", type=Path, default=BASE / "studio")
    parser.add_argument("--footprints", type=Path, help="Optional KiCad footprint library root")
    args = parser.parse_args()
    check(None if args.source_only else args.folder, args.footprints)
