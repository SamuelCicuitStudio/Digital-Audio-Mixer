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
        if row["role"]=="HyperRAM":
            require(row["bank"]=="34" and row["VCCO"]=="1.8" and pads[row["peer"]]==net,
                    "Wrong HyperRAM peer "+net)
        if row["role"] == "new PHY adapter":
            peer, pin = row["peer"].split(".")
            chip = {"U_LA": "U21", "U_LB": "U22", "U_NET": "U20"}[peer]
            require(pads[chip + "." + pin] == net, "Wrong PHY peer " + net)
    require({r["net"] for r in fp if r["role"]=="HyperRAM"} ==
            {"RAM_"+p for p in "DQ0 DQ1 DQ2 DQ3 DQ4 DQ5 DQ6 DQ7 CK RWDS CS_N RESET_N".split()},
            "HyperRAM bus")
    for expected,pins in (("1V8","B4 D1 E4"),("GND","B1 B3 C1 E5"),(None,"A2 A5 B5 C2 C5")):
        require(all(pads["U6."+p]==expected for p in pins.split()),"U6 supplies and RFU")
    for n,line,rail in [(287,"CS_N","1V8"),(288,"RESET_N","1V8"),(289,"CK","GND")]:
        require([pads[f"R{n}.{p}"] for p in (1,2)]==["RAM_"+line,rail],"U6 idle "+line)
    for n in range(589,593):
        require([pads[f"C{n}.{p}"] for p in (1,2)]==["1V8","GND"],f"C{n} rail")
    # Keep the operating-mode guide consistent with the C1 power paths.
    for net, endpoints in {
        "USB_DM":"J108.2 U2.B9", "USB_DP":"J108.3 U2.A9",
        "CC1":"J108.5 U5.28 C381.1", "CC2":"J108.6 U5.29 C382.1",
        "VBUS":"J108.8 J108.9 U5.23 U5.24 U5.25",
        "PD_5V":"U5.34 U5.35", "PD_SINK":"U5.20 U5.21 U5.22",
        "PD_LOCAL":"U5.32 U5.33 C588.1",
    }.items():
        require({p for p,signal in pads.items() if signal==net}==set(endpoints.split()),
                "Review docs/research/POWER.md after changes on "+net)
    require(pads["J109.1"]==pads["U60.1"]==pads["U61.1"]=="24V_IN","DC input")
    controller = csv_rows(folder / "controller-pins.csv")
    for row in controller:
        key = "U2." + row["ball"]
        net = row["net"]
        expect = {"LEVEL_WIPER": "LEVEL_ADC"}.get(net, net)
        require(pads[key] in (expect, "MCU_" + expect), "Controller contract " + key)
    for ball, contact, net in (("E12", "2", "SWDIO"), ("D13", "4", "SWCLK")):
        require(pads["U2." + ball] == pads["J202." + contact] == net, "SWD " + net)
    def pins(ref, expected):
        for pad, net in expected.items():
            require(pads[f"{ref}.{pad}"]==net, f"{ref}.{pad} expected {net}")

    pins("U80",{1:"24V_IN",2:"GND",3:"PH_RAW",4:None,5:"CHASSIS",6:None})
    pins("U81",{3:"P48",4:"P48",5:"PH_FB",11:"PH_RAW",13:"PH_RAW",14:"PH_RAW",
                 **{i:"CHASSIS" for i in (1,6,8,9,16,17)}})
    pins("U82",{2:"GND",3:"GND",12:"GND",21:"GND",22:"PD_SCL",23:"PD_SDA",24:"3V3"})
    required = {"R290":"RT0805BRD0736KL", "R291":"RT0805BRD071KL",
                "U80":"THN 15-2425WI","U81":"LT3012EFE#PBF","U82":"TCA9535PWR"}
    pins("R290",{1:"P48",2:"PH_FB"})
    pins("R291",{1:"PH_FB",2:"CHASSIS"})
    for i in range(12):
        f = f"F{i+1:02}_"
        req = f"P48_REQ{i+1:02}"
        required[f"U{116+10*i}"] = "SN74LVC138APWR"
        required[f"U{117+10*i}"] = "AQY210S"
        required[f"R{298+7*i}"] = "RC1206FR-0722KL"
        pins("U82",{4+i+(i>=8):req})
        pins(f"U{116+10*i}",{1:f+"X",2:f+"RX",3:"AFE_DISABLE",4:f+"T",5:f+"TX",6:req,
                              8:"GND",12:f+"P48_N",16:"3V3"})
        pins(f"U{117+10*i}",{1:f+"P48_LED",2:f+"P48_N",3:f+"P48_FEED",4:"P48"})
        pins(f"R{296+7*i}",{1:req,2:"GND"})
        pins(f"R{297+7*i}",{1:"3V3",2:f+"P48_LED"})
        pins(f"R{298+7*i}",{1:f+"P48_FEED",2:"CHASSIS"})
        # TI LVC138 truth table. Read the fitted nets in pin order, including
        # the two active-low strobes. Only one of the 64 combinations is valid.
        for state in range(64):
            levels = dict(zip([f+"X",f+"RX","AFE_DISABLE",f+"T",f+"TX",req],
                              [bool(state & (1<<j)) for j in range(6)], strict=True))
            a,b,c,g0,g1,g2 = (levels[pads[f"U{116+10*i}.{j}"]] for j in range(1,7))
            sinking = g2 and not (g0 or g1) and (a+2*b+4*c)==3
            require(sinking == (state == 0b100011), f+"P48 decoder")
        for j,leg in enumerate("PN"):
            raw,low = f+"XLR_"+leg,f+"ISO_"+leg
            required[f"R{299+7*i+2*j}"] = "MFP50SBBE52-6K81"
            required[f"C{598+3*i+j}"] = "UVP1J470MPD"
            pins(f"R{299+7*i+2*j}",{1:f+"P48_FEED",2:raw})
            pins(f"C{598+3*i+j}",{1:raw,2:low})
            pins(f"R{300+7*i+2*j}",{1:low,2:"GND"})
            pins("J101" if i<6 else "J102",{40-6*i-j if i<6 else 1+6*(i-6)+j:raw})
            require(list(pads.values()).count(raw)==list(pads.values()).count(low)==3,
                    f+"unexpected tap or bypass on "+leg)
        for pad, letter in ((1, "ISO_P"), (12, "ISO_N"), (9, "TRS_P"), (4, "TRS_N")):
            require(
                pads[f"U{110 + i * 10}.{pad}"] == f"F{i + 1:02}_{letter}", f"FLEX contact {i + 1} {letter}"
            )
    _, components = source_map(read(SOURCE/"BETTY-MAIN.json"))
    for ref,mpn in required.items():
        require(components[ref]["MPN"]==mpn,"Review P48 order code on "+ref)
    print("P48 source, 24 isolated XLR legs and 12 x 64 switch combinations checked")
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
                base = SOURCE if name == "BETTY" else library
                data = (base / (name + ".pretty") / (land + ".kicad_mod")).read_text(encoding="utf-8")
                checked[fp] = set(re.findall(r'\(pad\s+"([^"]+)"', data))
                require(checked[fp], f"Missing numbered pads in {fp}")
            expected = {pad.split(".", 1)[1] for pad in pads if pad.startswith(ref + ".")}
            require(checked[fp] == expected, f"{key} {ref} {fp} differs by {checked[fp] ^ expected}")
    print(f"{len(checked)} distinct footprint pad inventories checked")


def inspect_ratings(out):
    """Check the visible native fields against the original MAIN inventory.

    Studio serializes each symbol on one line. Inspect the field attributes
    separately so a later hidden field cannot mask a visible rating.
    """
    source = read(SOURCE / "BETTY-MAIN.json")["intent"]["components"]
    pending = {p["ref"]: p for p in source}
    field = re.compile(r'\(property "([^"]+)" "([^"]*)" (.*?)(?=\(property |\(pin |$)')
    for page in out.glob("*.kicad_sch"):
        with page.open(encoding="utf8") as file:
            data = file.read()
            # A page saved from the editor has multiline property bodies.
            if page.stem == "Control_4":
                data = re.sub(r"\s*\n\s*", " ", data).replace("(symbol (lib_id ", "\n(symbol (lib_id ")
            for line in data.splitlines():
                if not line.lstrip().startswith("(symbol (lib_id "):
                    continue
                match = re.search(r'\(property "Reference" "([CR]\d+)"',line)
                if not match:
                    continue
                ref = match[1]
                part = pending.pop(ref)
                expected = {"Reference":ref,"Value":part["value"]}
                keys = ["Tolerance"]
                if ref.startswith("C"):
                    keys.extend(["Voltage","Dielectric"])
                else:
                    keys.extend(["Power","Voltage"])
                    if part["value"] == "0R":
                        keys.extend(["Current","Resistance limit"])
                expected.update({name:part["fields"][name] for name in keys})
                visible = {k:v for k,v,attributes in field.findall(line) if "(hide yes)" not in attributes}
                for name,value in expected.items():
                    require(visible.get(name) == value, f"{page.name} {ref} missing or hidden {name}")
    require(not pending, "Missing passive instances " + str(list(pending)[:5]))
    print(f"Checked all visible fields on {len(source)} MAIN passives")


def check_usb_pair(out):
    """Both J108 data exits should stay straight through final Studio fan-out."""
    text = re.sub(r"\s+", " ", (out/"Control_2.kicad_sch").read_text(encoding="utf8"))
    edges = defaultdict(list)
    for values in re.findall(r"\(wire \(pts \(xy ([-.\d]+) ([-.\d]+)\) \(xy ([-.\d]+) ([-.\d]+)\)",text):
        x,y,u,v = map(float,values)
        edges[x,y].append((u,v))
        edges[u,v].append((x,y))
    for net in ("USB_DM","USB_DP"):
        terminal = re.search(r'\(hierarchical_label "' + net + r'" .*?\(at ([-.\d]+) ([-.\d]+) ',text)
        require(terminal, "Missing exit "+net)
        point = tuple(map(float,terminal.groups()))
        start = point
        seen = set()
        while True:
            seen.add(point)
            onward = [p for p in edges[point] if p not in seen]
            if not onward:
                break
            require(len(onward)==1 and onward[0][1]==start[1], "Check J108 fan-out "+net)
            point = onward[0]
        require(point[0]<start[0], "Detached USB data exit "+net)


def inspect_pages(key, out, schematic):
    report = read(out / "report.json")
    pages = {p["id"]: p for p in report["sheets"]}
    require(report["nativeConnectivity"] == "pass", key + " native connectivity")
    require(not schematic["erc"]["errors"], key + " electrical errors")
    require(not report["readability"]["printedConflicts"], key + " printed conflicts")
    if key != "MAIN":
        count = 4 if key in ("TOP","BOT") else 1
        require(len(pages)==count and all(p["paper"]=="A4" for p in pages.values()), key+" paper size")
        if key=="NET":
            page, = pages.values()
            require(len(page["directLinks"])==9 and not page["labelLinks"]
                    and not page["metrics"]["wireCrossings"], "NET must expose all nine wires")
        return
    inspect_ratings(out)
    check_usb_pair(out)
    for code in ("BETTY-MAIN","Map_Supervisor"):
        require(pages[code]["paper"] in ("A3","A4"), code+" overview too large")
    blocks = {p["id"]: p for p in report["blocks"]}
    for warning in report["warnings"]:
        require(warning["code"] not in ("passive_rating_not_visible", "missing_source_ratings"),
                "Check component fields " + str(warning))
    for sheet, owner in (("Capture0","U30"), ("Capture1","U31"), ("Playback0","U32"),
                         ("Playback1","U33"), ("Network_Detail","U20"), ("Link_A_Detail","U21"),
                         ("Link_B_Detail","U22"), ("Fabric_Detail","U1")):
        page = pages[sheet]
        require(set(page["positions"]) == {owner} and not page["metrics"]["wireCrossings"],
                "Inspect local wiring on " + sheet)
        if sheet.startswith(("Capture","Playback")):
            require(page["paper"] == "A4", sheet + " converter must fit on A4")
        if owner=="U1":
            require({"U6","C589","C590","C591","C592","R287","R288","R289"} <= set(blocks[owner]["references"]),
                    "U6 or local support missing on Fabric_Detail")
        if owner in ("U20","U21","U22"):
            n = int(owner[1:]) - 20
            require({f"J{105+n}", f"Y{2+n}"} <= set(blocks[owner]["references"]), "PHY " + owner)
    for page,owner,expected in (
        ("Control_1","U2",{f"C{n}" for n in range(472,475)}),
        ("Control_2","U5",{"J108","C381","C382","C383","C586","C587","C588"}),
        ("Inhibit_1","U70",{"U71","U72","U73","C347","C348","C349","C350"}),
        ("Headphones_2","U242",{"U243","J103","C341","C342","C343","C344","R226"})):
        require(set(pages[page]["positions"]) == {owner} and expected <= set(blocks[owner]["references"])
                and not pages[page]["metrics"]["wireCrossings"], "Check wiring on " + page)
    for name,block in blocks.items():
        if name.startswith(("U","J")):
            require(block.get("reading",{}).get("notes"), "No design context for "+name)
    for channel in range(1,13):
        prefix = f"{channel:02}"
        for name in ("Flex"+prefix, "Filter"+prefix,"Feed"+prefix):
            require(pages[name]["paper"] in ("A3","A4"), name+" sheet too large")
        page = pages["Feed"+prefix]
        require(not page["metrics"]["wireCrossings"], "Phantom feed "+prefix)
        pair = {f"U{100+10*channel+i}" for i in (4,5)}
        page = pages["Filter"+prefix]
        require(set(page["positions"])==pair and not page["metrics"]["wireCrossings"], "Feedback "+prefix)
    locations = {b:p["id"] for p in pages.values() for b in p.get("positions",{})}
    targets = csv_rows(SOURCE/"bypass.csv")
    require(len(targets)==len({r["capacitor"] for r in targets})==139,"Bypass register")
    for item in targets:
        owner = item["proposed_pin"].split(".")[0]
        bank = "U1" if owner=="U6" else owner
        require(owner in blocks[bank]["references"] and item["capacitor"] in blocks[bank]["references"],
                "Bypass separated from target " + item["capacitor"])
    print("Checked the MAIN overviews, 36 FLEX pages, device notes and 139 bypass locations")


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
            inspect_pages(key, out, check)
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
