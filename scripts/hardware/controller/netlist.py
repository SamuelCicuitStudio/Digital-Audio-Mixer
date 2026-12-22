# SPDX-License-Identifier: MIT
"""Compare CORE intent and native KiCad XML with the controller pin contract."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
import xml.etree.ElementTree as ET

HERE = (Path(__file__).resolve().parents[3] / "hardware/controller")
CORE = HERE.parent / "studio" / "CORE"


def rows(file):
    with (HERE / file).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def compare(expected, actual, what):
    errors = [(key, expected.get(key, "<missing>"), actual.get(key, "<missing>"))
              for key in sorted(expected.keys() | actual.keys())
              if key not in expected or key not in actual or expected[key] != actual[key]]
    require(not errors, f"{what} - {len(errors)} differences (pin, expected, actual) {errors[:8]}")


def core_contacts(table, pins):
    """Check every CORE landing and its local fanout before MAIN exists."""
    pairs = {"J401": "J301", "J402": "J302"}
    roles = {"active": 106, "FX3": 21, "GPIO_1V8": 163, "MCU_GPIO_REVIEW": 92,
             "return": 158, "rail": 32, "reserve": 28}
    require(Counter(p["role"] for p in table) == roles, "C3 contact allocation changed")
    endpoints = defaultdict(set)
    for (ref, pad), net in pins.items():
        if ref not in pairs and net:
            endpoints[net].add(f"{ref}.{pad}")
    sites, signals = {}, set()
    for p in table:
        key = p["CORE"], p["site"]
        role, net = p["role"], p["signal"]
        require(key not in sites and pairs.get(key[0]) == p["MAIN"], key)
        sites[key] = None if role == "reserve" else net
        if role == "reserve":
            require(net == "NC" and p["core_endpoint"] == "leave open", key)
        elif role in ("rail", "return"):
            allowed = {"GND"} if role == "return" else {"5V", "3V3", "1V8", "3V3_A"}
            require(net in allowed and endpoints[net], (key, net))
        else:
            require(net not in signals and endpoints[net] and
                    endpoints[net] == set(p["core_endpoint"].split()),
                    (key, net, p["core_endpoint"], endpoints[net]))
            signals.add(net)
    require(set(sites) == {(ref, f"{row}{col}") for ref in pairs
                           for row in "ABCDEF" for col in range(1, 51)}, "Incomplete array")
    return sites


def expected(source):
    """Match two independently reviewed tables before considering a native export."""
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    require(data["name"] == "BETTY-CORE" and data["revision"] == "C3", "Unexpected project")
    components, pins = {}, {}

    def assign(ref, pad, signal):
        key = ref, str(pad)
        require(key not in pins, f"Repeated pin {key}")
        pins[key] = signal

    def part(ref, spec):
        require(ref not in components, f"Repeated part {ref}")
        fields = spec["fields"]
        require(all(fields.get(key) for key in ("MPN", "Manufacturer", "Footprint")), ref)
        components[ref] = (fields["MPN"], fields["Footprint"], bool(spec.get("dnp")))

    for device in data["intent"]["devices"]:
        ref = device["reference"]
        part(ref, device)
        for p in device["pins"]:
            if isinstance(p, dict):
                require(bool(p.get("net")) != bool(p.get("nc")), (ref, p))
                assign(ref, p["number"], p.get("net"))
            else:
                assign(ref, p[0], p[2])
    for device in data["intent"]["components"]:
        ref = device["ref"]
        part(ref, device)
        a, b = device["between"]
        assign(ref, 1, a)
        assign(ref, 2, b)
        target = device.get("supportPin")
        if target:
            require(pins[tuple(target.split("."))] == a and b == "GND", (ref, target, a, b))

    ownership = {r["reference"] for r in rows("ownership.csv") if r["board"] == "CORE"}
    require(len(ownership) == 138 and set(components) == ownership | {"J401", "J402"},
            "Missing owner, carrier part or connector duplication")
    require({ref for ref, (_, _, hold) in components.items() if hold} == set(),
            "Unexpected held part on CORE")
    balls = {(p["part"], p["ball"]): p["signal"] or None for p in rows("balls.csv")}
    contacts = core_contacts(rows("contacts.csv"), pins)
    require(len(balls) == 709 and len(contacts) == 600 and len(pins) == 1839, "Incomplete tables")
    for table, refs in ((balls, {"U1", "U2"}), (contacts, {"J401", "J402"})):
        compare(table, {k: n for k, n in pins.items() if k[0] in refs}, "Interface")
    require(list(balls.values()).count(None) == 15, "Expected three special NCs and twelve floating transceiver pins")
    require(list(contacts.values()).count(None) == 28, "Expected 28 reserved contacts")
    return components, pins


def check_terminal_export(folder, refs):
    """Check that a connector handoff still describes the exported KiCad nets."""
    root = ET.parse(folder / "netlist.xml")
    actual, saved = {}, {}
    for net in root.findall("./nets/net"):
        nodes = net.findall("node")
        for node in nodes:
            if node.attrib["ref"] not in refs:
                continue
            key = node.attrib["ref"], node.attrib["pin"]
            require(key not in actual, f"Duplicate XML contact {key}")
            nc = "no_connect" in node.attrib.get("pintype", "").split("+")
            require(not nc or len(nodes) == 1, f"Shared NC contact {key}")
            actual[key] = None if nc else net.attrib["name"].split("/")[-1]
    with (folder / "handoff/terminals.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["Reference"] not in refs:
                continue
            key = row["Reference"], row["Pad"]
            require(key not in saved and row["Connection"] in ("NC","connected"), key)
            saved[key] = None if row["Connection"] == "NC" else row["Net"].split("/")[-1]
    require({key[0] for key in actual} == set(refs), f"Missing connector in {folder}")
    compare(actual, saved, f"Stale terminal export in {folder}")
    return actual


def check_xml(path, components, pins):
    """Use full scoped names to detect net splits even with equal short names."""
    root = ET.parse(path).getroot()
    found, actual, scope = {}, {}, defaultdict(set)
    for component in root.findall("./components/comp"):
        ref = component.attrib["ref"]
        require(ref not in found, f"Repeated physical part {ref}")
        found[ref] = (component.findtext("./fields/field[@name='MPN']"),
                      component.findtext("footprint"),
                      component.find("./property[@name='dnp']") is not None)
    compare(components, found, "Parts and footprints")
    for net in root.findall("./nets/net"):
        name = net.attrib["name"]
        nodes = net.findall("node")
        for node in nodes:
            key = node.attrib["ref"], node.attrib["pin"]
            require(key not in actual, f"Repeated terminal {key}")
            if "no_connect" in node.attrib.get("pintype", "").split("+"):
                require(len(nodes) == 1, f"Multiple pins on open {name}")
                actual[key] = None
            else:
                short = name.rsplit("/", 1)[-1]
                actual[key] = short
                scope[short].add((name, net.attrib["code"]))
    compare(pins, actual, "Electrical connections")
    split = {n: groups for n, groups in scope.items() if len(groups) != 1}
    require(not split, f"Split nets {split}")
    print(f"KiCad XML matched {len(found)} parts, {len(actual)} pins and {len(scope)} connected nets.")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--source", type=Path, default=CORE / "source.json")
    args.add_argument("--xml", type=Path, default=CORE / "netlist.xml")
    args.add_argument("--intent-only", action="store_true")
    opts = args.parse_args()
    parts, terminal = expected(opts.source)
    print("CORE source checked against 709 balls and 600 contacts, including all open sites.")
    if not opts.intent_only:
        check_xml(opts.xml, parts, terminal)
