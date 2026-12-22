# SPDX-License-Identifier: MIT
"""Verify both sides of the C2 mezzanine against the physical design and KiCad."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from netlist import CORE, HERE, check_xml, compare, expected, require, rows

MAIN = CORE.parent / "MAIN"
SOCKETS = {"J301": "J401", "J302": "J402"}
ARRAYS = set(SOCKETS) | set(SOCKETS.values())
# SHA-256 of sorted "reference pad short-net" lines (empty net for NC, LF
# between rows). Calculated on the 6,910 original KiCad handoff terminals.
UNSPLIT = "a44d2b34d5a0e96b59e7c6985f2cdc5d2a347c34db6612f8fe49febc84dce85a"


def carrier(source):
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    require((data["name"], data["revision"]) == ("BETTY-MAIN", "C2"), "Expected MAIN C2")
    parts, pins = {}, {}
    for group in ("devices", "components"):
        for item in data["intent"][group]:
            ref = item.get("reference", item.get("ref"))
            fields = item["fields"]
            require(ref and ref not in parts, f"Invalid or repeated reference {ref}")
            require(all(fields.get(f) for f in ("MPN", "Footprint", "Manufacturer")), ref)
            parts[ref] = (fields["MPN"], fields["Footprint"], bool(item.get("dnp")))
            if group == "components":
                a, b = item["between"]
                pads = [(1, a), (2, b)]
                owner = item.get("support")
                require(not owner or owner in parts, f"{ref} without MAIN owner {owner}")
            else:
                pads = [(p["number"], p.get("net")) if isinstance(p, dict)
                        else (p[0], p[2]) for p in item["pins"]]
            for pad, signal in pads:
                key = (ref, str(pad))
                require(key not in pins, f"Repeated pad {key}")
                pins[key] = signal
    owners = {p["reference"] for p in rows("ownership.csv") if p["board"] == "MAIN"}
    require(len(owners) == 1459 and set(parts) == owners | set(SOCKETS), "Wrong MAIN partition")
    require({r for r, fields in parts.items() if fields[2]} == {"U86", "D14"}, "Power hold changed")
    for j in SOCKETS:
        require(parts[j][:2] == ("SEAF-50-05.0-L-06-2-A-K-TR", "BETTY:SEAF_50_05_0_06_A"), j)
    # Check the specific cable pins independently of the array assignments.
    w08 = {2: "USB_DM", 3: "USB_DP", 5: "CC1", 6: "CC2", 8: "CHASSIS", 10: "HOST_TX_P",
           11: "HOST_TX_N", 13: "PCIE_RX_P", 14: "PCIE_RX_N", 16: "HOST_REF_P",
           17: "HOST_REF_N", 19: "HOST_RESET_N"}
    cable = {("J108", str(i)): w08.get(i, "GND") for i in [*range(1, 31), "SH"]}
    cable.update({("J113", "1"): "VBUS", ("J113", "2"): "GND"})
    compare(cable, {k: n for k, n in pins.items() if k[0] in ("J108", "J113")}, "W08/W13")
    return parts, pins


def mate(main, core):
    require(not main.keys() & core.keys(), "Terminal owned by two boards")
    groups = []
    for pins in (main, core):
        by_net = defaultdict(set)
        for (ref, pad), net in pins.items():
            if net and ref not in ARRAYS:
                by_net[net].add(f"{ref}.{pad}")
        groups.append(by_net)
    contacts, roles, shared = set(), Counter(), set()
    for p in rows("contacts.csv"):
        ref, peer, site, net, role = (p[k] for k in ("MAIN", "CORE", "site", "signal", "role"))
        key = ref, site
        require(SOCKETS[ref] == peer and key not in contacts, f"Repeated or incorrect pair {key}")
        contacts.add(key)
        roles[role] += 1
        if role in ("active", "rail", "return"):
            shared.add(net)
            for group, end in zip(groups, ("main_endpoint", "core_endpoint")):
                require(group[net], f"Empty {end} for {net}")
                if role == "active":
                    require(group[net] == set(p[end].split()), f"Incorrect {end} on {net}")
            landing = net
        elif role == "reserve":
            require(net == "5V_NATIVE" and site in ("D2", "D3", "D4", "D5"), key)
            landing = None
        else:
            require(groups[1][net] == {p["core_endpoint"]}, f"Wrong spare pad for {net}")
            landing = "GND" if role == "GTP_RX_GND" else None
        require(main[key] == landing, f"MAIN {key} expected {landing}")
        require(core[peer, site] == (None if role == "reserve" else net), f"CORE {peer}.{site}")
    require(roles == dict(active=113, rail=32, reserve=8, GPIO_1V8=183, MCU_GPIO_REVIEW=92,
                          GTP_FLOAT=8, GTP_RX_GND=6, **{"return": 158}), roles)
    require(shared == groups[0].keys() & groups[1].keys() and len(shared) == 118, "Missing crossing")
    require(contacts == {key for key in main if key[0] in SOCKETS}, "Unclassified contact")
    # Collapse only the four new arrays and the deliberately broken-out
    # unused balls. All pre-split signal endpoints, including NCs, must survive.
    escapes = {(b["part"], b["ball"]) for b in rows("balls.csv")
               if b["route"] in ("GPIO_1V8", "MCU_GPIO_REVIEW", "GTP_FLOAT", "GTP_RX_GND")}
    lines = sorted(f"{r} {p} {'' if (r, p) in escapes else n or ''}"
                   for (r, p), n in (main | core).items() if r not in ARRAYS)
    require(len(escapes) == 289 and len(lines) == 6910, "Original terminal count changed")
    require(hashlib.sha256("\n".join(lines).encode()).hexdigest() == UNSPLIT,
            "Changes to original connector, passive or device pins require review")
    print("Matched all 600 sites, 118 shared nets, 289 expansion signals and 6,910 original terminals.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=HERE.parent / "source/BETTY-MAIN.json")
    parser.add_argument("--main", type=Path, default=MAIN)
    parser.add_argument("--core", type=Path, default=CORE)
    parser.add_argument("--intent-only", action="store_true")
    args = parser.parse_args()
    main_parts, main_pins = carrier(args.source)
    core_parts, core_pins = expected(args.core / "source.json")
    mate(main_pins, core_pins)
    if not args.intent_only:
        check_xml(args.core / "netlist.xml", core_parts, core_pins)
        check_xml(args.main / "netlist.xml", main_parts, main_pins)
