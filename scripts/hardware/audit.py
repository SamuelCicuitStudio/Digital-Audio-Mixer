# SPDX-License-Identifier: MIT
"""Read only. Compare the published KiCad net partitions, parts, contract and wiring."""

import csv
import json
from pathlib import Path
from collections import defaultdict, Counter
import argparse
import re
import xml.etree.ElementTree as ET

BASE = (Path(__file__).resolve().parents[2] / "hardware")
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

    models = [board["intent"]] if "intent" in board else [b["model"] for b in board["blocks"]]
    for dev in (d for model in models for d in model["devices"]):
        ref = dev["reference"]
        if "fields" in dev:
            part(ref, dev)
        else:
            part(ref, {"fields": {**dev["ic_fields"], "Footprint": dev["footprint"]}})
        for pin in dev["pins"]:
            p, n = (pin[0], pin[2]) if isinstance(pin, list) else (pin["number"], pin.get("net"))
            key = f"{ref}.{p}"
            require(key not in pads, "Repeated contact " + key)
            pads[key] = n
    for item in (c for model in models for c in model["components"]):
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


def carrier_contracts(boards, cables):
    """Catch a consistent but incorrect swap on both ends of a cable."""
    layout = {
        "W01": ("TOP.J8", "MAIN.J101", [(i, 41-i) for i in range(1, 41)]),
        "W02": ("BOT.J8", "MAIN.J102", [(i, i) for i in range(1, 41)]),
        "W03": ("HP.J2", "MAIN.J103", [(i, i) for i in range(1, 4)]),
        "W04": ("HP.J3", "MAIN.J104", [(i, i) for i in range(1, 4)]),
        "W05": ("NET.J2", "MAIN.J105", [(i, i) for i in range(1, 10)]),
        "W08": ("USB.J2", "MAIN.J108", [(31-i, i) for i in range(1, 31)] + [("SH", "SH")]),
        "W09": ("RPS.J2", "MAIN.J109", [(2, 1), (3, 2)]),
        "W13": ("USB.J4", "MAIN.J113", [(1, 1), (2, 2)]),
    }
    require(Counter(c["id"] for c in cables) == Counter(layout.keys()), "Cable IDs")
    for cable in cables:
        start, end, pins = layout[cable["id"]]
        require((cable["from"], cable["to"]) == (start, end) and
                Counter((a, b) for a, b, _ in cable["pins"]) == Counter(pins),
                f'{cable["id"]} orientation or mating connector')

    def expect(board, ref, mapping):
        for pin, net in mapping.items():
            pad = f"{ref}.{pin}"
            require(pad in boards[board] and boards[board][pad] == net,
                    f"{board} {pad} expected {net}")

    for board, first, side in (("TOP", 1, "L"), ("BOT", 7, "R")):
        row = []
        for j in range(6):
            prefix = f"F{first+j:02}_"
            pins = {"1": "CHASSIS", "G": "CHASSIS", "S": "GND",
                    "2": prefix+"XLR_P", "3": prefix+"XLR_N",
                    "T": prefix+"TRS_P", "R": prefix+"TRS_N"}
            expect(board, f"J{j+1}", pins)
            row.extend(pins[k] for k in "231TRS")
        plus, minus = f"MAIN_{side}_P", f"MAIN_{side}_N"
        expect(board, "J7", {1: "CHASSIS", 2: plus, 3: minus, "G": "CHASSIS"})
        row.extend([plus, minus, "CHASSIS", "GND"])
        expect(board, "J8", {**dict(enumerate(row, 1)), "MP": None})

    expect("HP", "J1", {"T": "HP_L", "R": "HP_R", "S": "HP_RETURN",
                        "TN": None, "RN": None, "SN": None})
    expect("HP", "J2", {1: "HP_L", 2: "HP_RETURN", 3: "HP_R", "MP": None})
    for ref in ("RV1", "J3"):
        expect("HP", ref, {1: "LEVEL_LOW", 2: "LEVEL_WIPER", 3: "LEVEL_REF"})
    expect("USB", "J4", {1: "VBUS", 2: "GND"})
    expect("USB", "J1", {"A1": "GND", "B1": "GND", "A12": "GND", "B12": "GND",
                         "SH": "CHASSIS"})
    expect("USB", "J2", {"SH": "GND", 23: "CHASSIS", 21: "HOST_TX_P"})
    expect("MAIN", "J108", {"SH": "GND", 8: "CHASSIS", 10: "HOST_TX_P"})
    expect("MAIN", "J109", {1: "AC_24V", 2: "GND"})
    for board, ref, phy, prefix in (("NET", "J1", "U20", "NET"),
                                    ("MAIN", "J106", "U21", "LA"),
                                    ("MAIN", "J107", "U22", "LB")):
        pairs = [f"{prefix}_LINE_{pair}{sign}" for pair in "ABCD" for sign in "PN"]
        jack = dict(zip((1, 2, 3, 6, 4, 5, 7, 8), pairs))
        expect(board, ref, {**jack, "SH": prefix+"_G"})
        expect("MAIN", phy, dict(zip((1, 2, 4, 5, 7, 8, 10, 11), pairs)))
        if board == "NET":
            expect(board, "J2", {**jack, 9: "NET_G"})
    print("Carrier orientation, twelve combo jacks, stereo, LEVEL, three PHY pair maps and DC checked")


def check_contact_table(markdown, contacts):
    """Verify the printed endpoints against the already checked two-sided harness."""
    table = markdown.partition("| Cable | Carrier contact | MAIN contact | Net | What to trace |")[2]
    rows = table.strip().partition("\n\n")[0].splitlines()[1:]
    seen = set()
    for line in rows:
        cells = [s.strip() for s in line.strip("|").split("|")]
        require(len(cells) == 5, "Malformed contact review row " + line)
        cable, at, main, net, _ = cells
        require(contacts.get((cable, at, net, main, net)) == 1, "Wrong review contact " + line)
        require(at not in seen, "Repeated review contact " + at)
        seen.add(at)
    # All power and host signals plus the shield. One return pair per row
    # and the relevant headphone, LEVEL and network reference contacts.
    required = {at for cable, at, net, _, _ in contacts
                if cable in {"W09", "W13"} or (cable == "W08" and net != "GND")}
    required.update("TOP.J8.3 TOP.J8.6 BOT.J8.3 BOT.J8.6 HP.J2.2 HP.J3.2 NET.J2.9 USB.J2.SH".split())
    require(required <= seen, "Missing review contacts " + str(sorted(required - seen)))
    print(f"Checked {len(seen)} printed contact assignments against the harness")


def check_i2c1(pads, parts, policy):
    """Decode the power-on straps before allowing the STM32 to address I2C1."""
    # TI TPS25751 tables 8-5/8-6 and TCA9535 table 6-2. All addresses are
    # seven-bit target IDs. R/W is the extra bit on the wire.
    for net, expected in {
        "PD_SCL": "U2.B1 U5.9 U40.26 U82.22 U83.22 U84.22 R258.1",
        "PD_SDA": "U2.C2 U5.8 U40.25 U82.23 U83.23 U84.23 R257.1",
        "PD_OPT1": "U5.2 R285.1", "PD_OPT2": "U5.3 R286.1",
    }.items():
        require({p for p, signal in pads.items() if signal == net} == set(expected.split()),
                "Recheck I2C1 bus ownership on " + net)
    require(pads["R257.2"] == pads["R258.2"] == "3V3", "I2C1 pull-up supply")
    require(pads["R285.2"] == pads["R286.2"] == "GND", "U5 no longer strapped for SafeMode 0/0")
    require(parts["U5"]["MPN"] == "TPS25751DREFR" and
            policy["i2ct"] == dict(bus="I2C1", address_index=2, address_7bit=0x21,
                                    preserve_after_patch=True), "Recheck U5 default and patched address")
    # LMK03328 is a separate target. Use the Table 8-8 / EVM factory
    # prefix, subject to the actual EEPROM image and R10 readback.
    require(parts["U40"]["MPN"] == "LMK03328RHSR" and pads["U40.9"] == pads["U40.24"] == "GND"
            and pads["U40.13"] == "3V3", "U40 soft-pin address or PDN changed")
    addresses = {"U5": 0x21, "U40": 0x54}
    levels = {"GND": 0, "3V3": 1}
    for ref in ("U82", "U83", "U84"):
        require(parts[ref]["MPN"] == "TCA9535PWR", "Review address decoding " + ref)
        bits = [pads[f"{ref}.{pin}"] for pin in (21, 2, 3)]  # A0, A1, A2
        require(all(n in levels for n in bits), ref + " floating or unverified address strap")
        addr = 0x20 + sum(levels[n] << i for i, n in enumerate(bits))
        for target, used in addresses.items():
            require(addr != used, f"I2C1 collision at 0x{addr:02X} between {target} and {ref}")
        addresses[ref] = addr
    require([addresses[r] for r in ("U82", "U83", "U84")] == [0x20, 0x23, 0x22],
            "Review phantom and AUX row addresses")
    print("I2C1 U82 0x20, U5 0x21, U84 0x22, U83 0x23. Verify U40 EEPROM and PD patch.")


def main_startup(pads):
    """Independent of the generator. ST AN5935 fig. 2 (LDO), table 4 and fig. 3."""
    src = read(SOURCE / "BETTY-CORE.json")["intent"]
    parts = {p["ref"]:p for p in src["components"]}
    rails = {
        "GND": "G2 H1 H2 E8 K4",
        "VCAP": "L7 K11 F11 E6 D8",
        "3V3_A": "J6 K5",
        "3V3": "C1 F7 F8 F9 F10 D9 G6 G7 G9 H6 H10 H12 J7 J9 J11 K6 K8 K10 K12 L8 L9 L10 M10",
    }
    for rail, balls in rails.items():
        for ball in balls.split():
            require(pads["U2."+ball] == rail, f"U2.{ball} requires {rail} for LDO boot")
    require(pads["U2.G1"] is None, "U2.G1 must remain open in LDO mode")
    require({p for p,n in pads.items() if n=="VCAP"} ==
            {"U2."+b for b in rails["VCAP"].split()} | {"C472.1","C473.1","C474.1","C531.1"},
            "VCAP may only feed the regulator bank and DVDD")
    for ref in ("C472","C473","C474"):
        require(parts[ref]["value"]=="2.2u" and parts[ref]["between"]==["VCAP","GND"], ref+" LDO stability")
    expected = Counter((ball,value) for value, balls in (
        ("100n","F7 F9 F10 G6 H6 H10 K6 K8 K10 L9 J7 F8 D8 J6 K5 C1 L8 L10 M10 H12 J11 K12"),
        ("1u","F8 J6 K5 C1 L8 H12"), ("4.7u","F7 J7")) for ball in balls.split())
    actual = Counter()
    seen = set()
    for row in csv_rows(SOURCE/"bypass.csv"):
        if not row["proposed_pin"].startswith("U2."):
            continue
        pin,ref = row["proposed_pin"], row["capacitor"]
        part = parts[ref]
        label = "Reference target" if pin=="U2.K5" else "Bypass target"
        require(ref not in seen and part["support"]=="U2" and part["fields"][label]==pin and
                part["value"]==row["value"] and row["supply"]==pads[pin] and
                part["between"]==[pads[pin],"GND"], f"Incorrect U2 bypass {ref} at {pin}")
        seen.add(ref)
        actual[pin.split(".")[1],row["value"]]+=1
    require(actual==expected, f"U2 bypass differences {expected-actual} / {actual-expected}")
    # Keep AMD UG475 p.22's 1 kOhm limit at the upper tolerance edge.
    resistor=parts["R233"]
    require(pads["U1.U22"]=="PUDC_B" and resistor["between"]==["PUDC_B","1V8"] and
            resistor["value"]=="910R" and resistor["fields"]["MPN"]=="RC0603FR-07910RL" and
            resistor["fields"]["Tolerance"]=="1%", "Check PUDC_B strap resistance and bank")
    print("LDO supply, 30 STM32 bypass assignments, 3 regulator capacitors and PUDC_B checked")


def phy_corners(high, low, address, tolerance=.017):
    """Static strap voltages as fractions of VDDIO, and external output loads.

    1% plus a temperature allowance for 100 ppm/K across the -40 to +85 C
    study. DS181 IL is signed here. No FPGA pulls, board leakage or noise.
    """
    from itertools import product
    inputs, addrs, loads = [], [], []
    limits = lambda ohms: (ohms*(1-tolerance),ohms*(1+tolerance))
    for v, leak, internal, top, bottom, pull in product(
            (1.71,1.89), (-15e-6,15e-6), (6750,11250),
            limits(high), limits(low), limits(address)):
        inputs.append((v/top+leak)/(1/top+1/bottom+1/internal)/v)
        addrs.append(max(0,leak)/(1/pull+1/internal)/v)
        # Conservative bound on current from an output driving either rail.
        loads.append(v/min(top,bottom,pull)+abs(leak))
    return min(inputs), max(inputs), max(addrs), max(loads)


def check_phy_startup(pads, parts):
    """DP83867IR RGZ, SNLS484J sections 6, 7.5.1, 9.2.1.2 and 9.3."""
    on = defaultdict(set)
    for pin, net in pads.items():
        on[net].add(pin)

    def resistor(ref, signal, rail, value):
        part = parts[ref]
        require([pads[ref+".1"], pads[ref+".2"]] == [signal, rail] and
                part["MPN"] == "RC0603FR-07"+value+"L" and part["Tolerance"] == "1%",
                f"{ref} expected {value} from {signal} to {rail}")

    for i, stem in enumerate(("NET", "LA", "LB")):
        u, y, c = f"U{20+i}", f"Y{2+i}", f"C{366+i}"
        require(parts[u]["MPN"] == "DP83867IRRGZR", u+" needs the 48-pin RGZ pin map")
        for rail, pins in (("1V0_PHY", (6,24,31,42)), ("2V5", (3,9)), ("1V8", (19,30,41)),
                           ("GND", (49,)), (None, (13,14,39,40,45,46,47,48))):
            require(all(pads[f"{u}.{pin}"] == rail for pin in pins), u+" power, XO or strap defaults")
        clk = stem+"_25M"
        require(parts[y]["MPN"] == "ECS-2520MV-250-CN-TR" and
                parts[y]["Footprint"] == "Oscillator:Oscillator_SMD_ECS_2520MV-xxx-xx-4Pin_2.5x2.0mm" and
                [pads[f"{y}.{p}"] for p in range(1,5)] == ["1V8","GND",clk,"1V8"] and
                on[clk] == {y+".3", u+".15"}, y+" must drive only its own XI from 1V8")
        require(parts[c].get("Bypass target") == y+".4" and parts[c]["MPN"] == "CC0603KRX7R9BB104" and
                [pads[c+".1"],pads[c+".2"]] == ["1V8","GND"], c+" 100 nF at "+y+".4")
        r = 247+3*i
        resistor(f"R{r}", stem+"_BIAS", "GND", "11K")
        require(on[stem+"_BIAS"] == {u+".12", f"R{r}.1"}, u+" RBIAS")
        hi, lo = f"R{603+2*i}", f"R{604+2*i}"
        resistor(hi, stem+"_RX_CTRL", "1V8", "4K75")
        resistor(lo, stem+"_RX_CTRL", "GND", "2K")
        extra = {"RX_CTRL": {hi+".1",lo+".1"}}
        for k, suffix in enumerate(("RX_D0","RX_D2")):
            ref = f"R{609+2*i+k}"
            resistor(ref, stem+"_"+suffix, "GND", "10K")
            extra[suffix] = {ref+".1"}
        for k, suffix in enumerate(("MDIO","INT_N"),1):
            ref = f"R{r+k}"
            resistor(ref, stem+"_"+suffix, "1V8", "2K2")
            extra[suffix] = {ref+".1"}
        # Each PHY can use address zero only with separate management buses.
        # RX_D0 / RX_D2 must sample mode 1 and RX_CTRL mode 3.
        for p, suffix in ((16,"MDC"),(17,"MDIO"),(33,"RX_D0"),(35,"RX_D2"),
                          (38,"RX_CTRL"),(43,"RESET_N"),(44,"INT_N")):
            net = stem+"_"+suffix
            ends = on[net] - extra.get(suffix,set())
            require(u+"."+str(p) in ends and len(ends)==2 and any(t.startswith("U1.") for t in ends),
                    net+" unexpected endpoint or strap load")
    vmin, vmax, address, current = phy_corners(4750,2000,10000)
    require(.225 < vmin <= vmax < .284 and address < .098 and current < .001, "PHY strap margins")
    print(f"Three PHYs, XI, bypass, bias and interrupts checked. RX_CTRL {vmin:.3%} to {vmax:.3%}, "
          f"address <= {address:.3%}, external load <= {1000*current:.3f} mA")


def contracts(pads):
    main_startup(pads)
    # ESP32-C5-MINI-1U-N4 datasheet v1.4 table 3-2, top view.
    radio={1:"GND",2:"GND",3:"3V3",45:"RADIO_EN",42:"GND",43:"GND"}
    radio.update({i:"GND" for i in range(46,66) if i!=49})
    for pin,ball,name in zip((19,20,21,22,23,24),"E14 D15 D12 A14 B15 B14".split(),
                             "SD_D1 SD_D0 SD_CK SD_CMD SD_D3 SD_D2".split()):
        radio[pin]=name
        require(pads["U2."+ball]==name,"SDMMC1 "+ball)
    require(pads["U2.M7"]=="RADIO_EN","U2 independent radio reset")
    require({int(p[3:]):n for p,n in pads.items() if p.startswith("U3.")} ==
            {i:radio.get(i) for i in range(1,66)}, "MINI-1U pad mismatch")
    print("Radio: 65 pads, SDMMC1, PG6 and unused ANT2 checked")
    folder = BASE.parent / "fpga/contracts"
    fp = csv_rows(folder / "physical-pins.csv")
    expansion = {r["ball"]:r for r in csv_rows(BASE/"controller/balls.csv")
                 if r["part"]=="U1" and r["route"]=="GPIO_1V8"}
    require(len(expansion)==183 and set(expansion)=={r["ball"] for r in fp if r["role"]=="hold"},
            "FPGA expansion inventory")
    sites = {r["MAIN"]+"."+r["site"]: r for r in csv_rows(BASE/"controller/contacts.csv")}
    for row in fp:
        net = row["net"]
        key = "U1." + row["ball"]
        if row["role"] == "hold":
            pin = expansion[row["ball"]]
            site = sites[pin["main_contacts"]]
            require(net == "NC" and row["function"] == pin["function"] and
                    site["role"] == "GPIO_1V8" and site["core_endpoint"] == key and
                    pads[key] == pin["signal"] == site["signal"], "FPGA breakout " + key)
            continue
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
        "VBUS":"J113.1 U5.23 U5.24 U5.25 U5.32 U5.33 C588.1",
        "PD_5V":"U5.34 U5.35 U86.4 C685.1 C686.1 C687.1 C688.1",
        "PD_SINK":"U5.20 U5.21 U5.22 U91.1 U91.2 U91.3 U91.6 R592.1 R594.1 C755.1 C689.1",
        "PD_PROTECTED":"U91.18 U91.19 U91.20 D14.2 C690.1",
        "PD_ALLOW":"U5.5 U91.13 R597.1",
        "PD_BOOT_SCL":"U5.17 U85.6 R561.1", "PD_BOOT_SDA":"U5.16 U85.5 R560.1",
        "AC_24V":"J109.1 D13.2 U86.2 C684.1 R562.1",
        "AC_SENSE":"U82.17 R292.1 R562.2",
        "PH_RTN":"U87.3 U87.8 U87.17 R564.2 R566.2 R567.2 C691.2",
    }.items():
        require({p for p,signal in pads.items() if signal==net}==set(endpoints.split()),
                "Review docs/research/POWER.md after changes on "+net)
    require(pads["D13.1"]==pads["D14.1"]==pads["U60.1"]==pads["U61.1"]=="24V_IN","DC input")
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

    # Validate the actual direction straps as well as end-to-end pad names.
    # Both SAI ports receive the same marker. Each data lane has one driver.
    for ref,strap in (("U10","0011"),("U11","1110"),("U12","0111"),("U15","0011"),("U43","1110")):
        pins(ref,{9:"GND",10:"GND",15:"1V8",16:"3V3"})
        pins(ref,{n:"3V3" if bit=="1" else "GND" for n,bit in zip((1,2,7,8),strap)})
    for net,ends in {
        "DIV_CLK":"U40.42 U41.2 U42.2", "CARRY4":"U41.15 U42.10",
        "FRAME_3V3":"U42.15 U43.3 U43.4", "LOCK_3V3":"U40.1 U41.1 U42.1 U43.5",
        "ADC_BCLK":"U40.14 U1.C18 U30.29 U31.29 U32.9 U33.9",
        "ADC_FS":"U43.14 U1.F13 U30.24 U31.24 U32.10 U33.10",
        "MCLK":"U40.20 U30.34 U31.34 U32.8 U33.8", "CORE_CLK":"U40.39 U1.D17",
        "USB_BCLK":"U40.17 U1.B17 U15.14", "USB_FS":"U43.13 U1.C15 U15.13",
        "MCU_USB_BCLK":"U15.3 U2.F4 U2.P14", "MCU_USB_FS":"U15.4 U2.E2 U2.N13",
        "MCU_USB_PLAY0":"U2.M12 U10.5", "MCU_USB_PLAY1":"U2.M6 U10.6",
        "USB_PLAY0":"U10.12 U1.E13", "USB_PLAY1":"U10.11 U1.E14",
        "USB_REC0":"U1.D16 U10.14", "USB_REC1":"U1.E16 U10.13",
        "MCU_USB_REC0":"U10.3 U2.E1", "MCU_USB_REC1":"U10.4 U2.F5",
        "SUP_CS_N":"U1.N14 U11.13", "MCU_SUP_CS_N":"U11.4 U2.M3",
    }.items():
        require({p for p,n in pads.items() if n==net}==set(ends.split()), "C1 clock or control path "+net)
    print("C1 clock tree, both SAI ports, SPI select and translator straps checked")

    from pin_contract import PADS
    pins("U2",PADS)
    pins("U2",{"E5":"FAN_PWM_N","F3":"FAN_TACH","M2":"BAY_NTC"})
    pins("J110",{1:"GND",2:"FAN_5V",3:"FAN_TACH",4:"FAN_PWM"})
    pins("J111",{1:"BAY_NTC",2:"GND"})
    pins("U90",{2:"FAN_PWM_N",3:"GND",4:"FAN_DRIVE",5:"3V3"})
    for ref,left,right in (("F1","5V","FAN_5V"),("R573","FAN_PWM_N","GND"),
                           ("R574","FAN_DRIVE","FAN_PWM"),("R575","FAN_TACH","3V3"),
                           ("R576","BAY_NTC","3V3_A"),("C697","3V3","GND"),
                           ("C698","FAN_5V","GND"),("C699","BAY_NTC","GND"),
                           ("C700","24V_IN","GND"),("C701","24V_IN","GND")):
        pins(ref,{1:left,2:right})
    pins("U2",{"R13":"WIFI_SETUP_N"})
    pins("SW1",{1:"WIFI_SETUP_N",2:"GND"})
    pins("R572",{1:"WIFI_SETUP_N",2:"3V3"})
    require({p for p,n in pads.items() if n=="WIFI_SETUP_N"}==
            {"U2.R13","SW1.1","R572.1"}, "Setup must stay local to U2")
    pins("U88",{1:"STORE_CS_N",2:"STORE_IO1",3:"STORE_IO2",4:"GND",5:"STORE_IO0",
                6:"STORE_CLK",7:"STORE_IO3",8:"3V3",9:"GND"})
    pins("U89",{1:"3V3",2:"3V3",3:"LOAD_TCK",4:"LOAD_TMS",5:"LOAD_TDI",6:"LOAD_TDO",
                7:"3V3",8:"GND",9:"LOAD_OE_N",10:"GND",11:"CFG_TDO",12:"CFG_TDI",
                13:"CFG_TMS",14:"CFG_TCK",15:"1V8",16:"3V3"})
    pins("R571",{1:"LOAD_OE_N",2:"3V3"})
    print("Update NOR, TAP directions and default inhibit checked")
    # The stereo engineer feed must originate from U33 OUT7/8. A useful
    # check requires the real leg endpoints, not just four named ports.
    pins("U33", {31:"MIX_L_P",30:"MIX_L_N",29:"MIX_R_P",28:"MIX_R_N",
                 27:"CUE_L_P",26:"CUE_L_N",25:"CUE_R_P",24:"CUE_R_N"})
    pins("U242",{1:"MAIN_L_P",12:"MAIN_L_N",9:"MAIN_R_P",4:"MAIN_R_N",
                  16:"MON_L_P",13:"MON_L_N",8:"MON_R_P",5:"MON_R_N",
                  6:"LINE_EN",7:"LINE_EN",14:"LINE_EN",15:"LINE_EN"})
    pins("U243",{1:"HP_L_P",5:"HP_R_P",6:"HP_R_N",7:"HP_R",8:"PHONES_EN",9:"HP_L",10:"HP_L_N"})
    pins("J103",{1:"HP_L",2:"HP_RETURN",3:"HP_R"})
    pins("U43",{6:"OUT_PERMIT",11:"AUDIO_PERMIT",13:"USB_FS",14:"ADC_FS"})
    pins("U82",{17:"AC_SENSE",18:"LINE_REQ",19:"HP_REQ",20:"PH_SP3"})
    pins("U246",dict(enumerate("LINE_REQ OUT_PERMIT PHONES_EN GND HP_REQ OUT_PERMIT LINE_EN 3V3".split(),1)))
    _, components = source_map(read(SOURCE/"BETTY-MAIN.json"))
    require(components["U246"]["MPN"]=="SN74LVC2G08DCUR","Review output gate truth table")
    for n,net in ((293,"LINE_REQ"),(294,"HP_REQ"),(589,"LINE_EN"),(590,"PHONES_EN"),(591,"OUT_PERMIT")):
        pins(f"R{n}",{1:net,2:"GND"})
    for i,side in enumerate("LR"):
        for first,src,tail,cap in ((240,"MIX","MON",328),(244,"CUE","LISTEN",705)):
            base = f"{src}_{side}_"
            dest = f"{tail}_{side}_"
            pins(f"U{first+i}",{1:dest+"OP_P",2:base+"N",3:"DAC1_MID",
                               5:"DAC1_MID",6:base+"P",7:dest+"OP_N"})
            for j,leg in enumerate("PN"):
                pins(f"C{cap+i*8+j*2}",{1:dest+"LP_"+leg,2:dest+leg})
                if first==244:
                    r = 218+i*4+j*2
                    pins(f"R{r}",{1:dest+leg,2:"HP_"+side+"_"+leg})
                    pins(f"R{r+1}",{1:"HP_"+side+"_"+leg,2:"GND" if not j else "HP_"+side})
    for key,endpoints in {
        "LINE_EN":"U246.7 R589.1 U242.6 U242.7 U242.14 U242.15",
        "PHONES_EN":"U246.3 R590.1 U243.8",
        "OUT_PERMIT":"U43.6 U246.2 U246.6 R591.1",
        "LINE_REQ":"U82.18 R293.1 U246.1", "HP_REQ":"U82.19 R294.1 U246.5",
    }.items():
        require({p for p,n in pads.items() if n==key}==set(endpoints.split()),"Unexpected endpoint on "+key)
    print("U33 OUT5/6 house and OUT7/8 private cue, DC isolation and independent permits checked")
    # Both dual-output TRACO modules can see the AC or PD branch. Keep their
    # output references distinct. Only U61 bonds its common to signal GND.
    for r,n in [(285,"PD_OPT1"),(286,"PD_OPT2"),(597,"PD_ALLOW"),(596,"PD_ILIM")]:
        pins("R"+str(r),{1:n,2:"GND"})
    pins("U5",{2:"PD_OPT1",3:"PD_OPT2",5:"PD_ALLOW"})
    for ref,rail in [("C381","CC1"),("C382","CC2"),("C687","PD_5V"),
                     ("C688","PD_5V"),("C689","PD_SINK"),("C690","PD_PROTECTED")]:
        pins(ref,{1:rail,2:"GND"})
    pins("J108",{1:"GND",4:"GND",7:"GND",8:"CHASSIS"})
    pins("J113",{1:"VBUS",2:"GND"})
    pins("U91",{4:None,5:None,7:"PD_UV",8:"PD_OV",9:"GND",10:"PD_SLEW",11:"PD_ILIM",
                12:None,13:"PD_ALLOW",14:None,15:None,16:"GND",17:None,21:"GND"})
    # MAIN-POWER-REVIEW uses these dividers and the TPS26630 ILIM resistor.
    # A negotiated 3 A contract must not be treated as 3 A at the mixer.
    for ref,top,bottom in [
        ("R592","PD_SINK","PD_UV"), ("R593","PD_UV","GND"),
        ("R594","PD_SINK","PD_OV"), ("R595","PD_OV","GND"),
        ("R596","PD_ILIM","GND"), ("R597","PD_ALLOW","GND"),
    ]:
        pins(ref,{1:top,2:bottom})
    pins("U5",{30:"PD_DRAIN",31:"GND",39:"GND",40:"PD_DRAIN"})
    pins("U86",{1:None,2:"AC_24V",3:"GND",4:"PD_5V",5:None})
    pins("U60",{1:"24V_IN",5:"5V",8:"5V",9:"5V",14:"24V_IN",16:"24V_IN",
                **{n:"GND" for n in range(17,21)}})
    pins("U61",{1:"24V_IN",2:"GND",3:"AVP5",4:"GND",5:"AVN5",6:None})
    pins("U80",{1:"24V_IN",2:"GND",3:"PH_RAW",4:None,5:"CHASSIS",6:None})
    pins("U81",{3:"PH_REG",4:"PH_REG",5:"PH_FB",11:"PH_RAW",13:"PH_RAW",14:"PH_RAW",
                 **{i:"CHASSIS" for i in (1,6,8,9,16,17)}})
    pins("U82",{2:"GND",3:"GND",12:"GND",21:"GND",22:"PD_SCL",23:"PD_SDA",24:"3V3"})
    required = {"R290":"RT0805BRD0736KL", "R291":"RT0805BRD071KL",
                "U91":"TPS26630PWPR", "R592":"RT0805BRD07100KL", "R593":"RT0805BRD0710KL",
                "R594":"RT0805BRD07174KL", "R595":"RT0805BRD0710KL",
                "R596":"RT0805BRD076K49L", "R597":"RT0805BRD0710KL",
                "U61":"THN 15-2421WI","U80":"THN 15-2425WI",
                "U81":"LT3012EFE#PBF","U82":"TCA9535PWR"}
    pins("U87",{1:"PH_REG",2:"PH_REG",5:"PH_OV",7:"PH_ON",9:"CHASSIS",11:"PH_LIMIT",
                 12:"PH_SLEW",15:"P48",16:"P48"})
    pins("U85",{1:"GND",2:"GND",3:"GND",4:"GND",7:"PD_LDO33",8:"PD_LDO33"})
    pins("R563",{1:"PH_REG",2:"PH_OV"})
    pins("R564",{1:"PH_OV",2:"PH_RTN"})
    pins("R290",{1:"PH_REG",2:"PH_FB"})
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
        for pad, letter in ((1, "ISO_P"), (12, "ISO_N"), (9, "LINE_P"), (4, "LINE_N"), (6, "LINE_T"), (7, "LINE_T")):
            require(
                pads[f"U{110 + i * 10}.{pad}"] == f"F{i + 1:02}_{letter}", f"FLEX contact {i + 1} {letter}"
            )
        num=i+1
        g,buf,amp,sw=(f"U{300+10*num+j}" for j in range(4))
        required.update({g:"SN74LVC138APWR",buf:"SN74LVC2G125DCUR",amp:"OPA1622IDRCR",
                         sw:"MAX14778ETP+"})
        pins("U83" if i<6 else "U84",{4+i%6:f+"HP_SEL",13+i%6:f+"HP_ARM"})
        pins(g,{1:f+"TX",2:f+"T",3:f+"X",4:f+"RX",5:req,6:f+"HP_SEL",12:f+"HP_N"})
        pins(buf,{1:f+"HP_SEL",2:f+"T",3:f+"HP_EN",4:"GND",5:f+"HP_ARM",6:f+"LINE_T",7:f+"HP_N",8:"3V3"})
        pins(amp,{1:f+"EAR_AP",2:"AVP5",3:"GND",4:"AVN5",5:f+"EAR_BP",6:f+"EAR_BN",
                  7:f+"EAR_B",8:f+"HP_EN",9:f+"EAR_A",10:f+"EAR_AN",11:"AVN5"})
        pins(sw,{1:f+"TRS_N",2:f+"VP",3:"GND",4:f+"VN",5:f+"TRS_P",
                 6:None,7:f+"LINE_P",8:f+"TIP",9:None,10:f+"T",11:f+"LINE_T",12:f+"HP_EN",
                 13:"3V3",14:f+"HP_EN",15:f+"LINE_T",16:f+"T",17:None,18:f+"RING",
                 19:f+"LINE_N",20:None,21:f+"VN"})
        for offset,(rail,pn) in enumerate(((f+"VP","CC0603KRX7R9BB104"),(f+"VN","CC0603KRX7R9BB104"),
                                           ("3V3","CC0603KRX7R8BB105"))):
            ref=f"C{719+3*i+offset}"
            pins(ref,{1:rail,2:"GND"})
            required[ref]=pn
        for offset,(net,rail) in enumerate((("HP_SEL","GND"),("HP_ARM","GND"),("HP_N","3V3"),
                                             ("LINE_T","GND"),("HP_EN","GND"))):
            pins(f"R{380+i*15+offset}",{1:f+net,2:rail})
        for j,side in enumerate(("A","B")):
            out=f+"EAR_"+side
            edges=[(f+"DRIVE_P",out+"P"),(out+"P","GND"),(f+"DRIVE_N",out+"N"),
                   (out+"N",out),(out,f+("RING" if j else "TIP"))]
            for offset,(start,end) in enumerate(edges):
                ref=f"R{385+15*i+5*j+offset}"
                pins(ref,{1:start,2:end})
                required[ref]="RC0603FR-07"+("2R2" if offset==4 else "10K")+"L"
            require(list(pads.values()).count(f+"TRS_"+"PN"[j])==2, f+"TRS tap")
        for state in range(128):
            tx,t,x,rx,p48,mode,arm=[bool(state & (1<<j)) for j in range(7)]
            grant=mode and not (rx or p48) and tx+2*t+4*x==3
            listen=grant and arm
            line=t and not mode
            require(listen==(state==99) and not (line and listen),f+"listen state")
            # Both mux halves are enabled by T, with HP_EN as bit 1.
            address = int(line) + 2*int(listen)
            for contacts in ((6,7,8,9),(20,19,18,17)):
                leg = pads[f"{sw}.{contacts[address]}"] if t else None
                which = 0 if contacts[0]==6 else 1
                target = ("TIP","RING")[which] if state==99 else ("LINE_P","LINE_N")[which] if t and not mode else None
                require(leg == (f+target if target else None), f+"TRS route")
    require(not any(ref.startswith("K") for ref in components) and
            not any((n or "").endswith("_COIL") for n in pads.values()), "Mechanical signal switching")
    print("12 solid-state selectors, both polarities, 12 x 128 headphone states checked")
    for ref,mpn in required.items():
        require(components[ref]["MPN"]==mpn,"Review power circuit order code on "+ref)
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


def pd_capacitance(parts):
    """Check initial tolerances against TPS25751D table 6.4, before derating."""
    def window(rail, refs, rating, scale="u"):
        low, high = 0., 0.
        for ref in refs.split():
            p = parts[ref]
            fields = p["fields"]
            require(p["between"] == [rail,"GND"] and float(fields["Voltage"].removesuffix("V")) >= rating,
                    f"{ref} check voltage and orientation on {rail}")
            value = p["value"]
            factor = {"p":1e-6, "n":1e-3, "u":1.}
            nominal = float(value[:-1]) * factor[value[-1]] / factor[scale]
            spread = float(fields["Tolerance"].removesuffix("%")) / 100
            low += nominal * (1 - spread)
            high += nominal * (1 + spread)
        return low, high

    for rail, refs, rating, minimum, maximum in [
        ("3V3","C383",6.3,5,float("inf")), ("PD_LDO33","C586 C683",6.3,5,25),
        ("PD_LDO15","C587",4,4.5,12), ("VBUS","C588",25,1,10),
    ]:
        low, high = window(rail, refs, rating)
        require(minimum <= low and high <= maximum, "U5 initial capacitance on " + rail)

    for rail, ref in (("CC1","C381"), ("CC2","C382")):
        low, high = window(rail, ref, 6.3, "p")
        require(low >= 200 and high <= 480, f"CC shunt out of range at {ref}")
        print(f"{rail} shunt {low:.1f}-{high:.1f} pF, at most {480-high:.1f} pF left to receptacle")

    # Include both sides of U91 when conducting. D14 remains absent.
    sink_lo, sink_hi = window("PD_SINK","C689 C755",25)
    _, downstream = window("PD_PROTECTED","C690",25)
    local_lo, _ = window("PD_5V","C687 C688",10)
    source_lo, source_hi = window("PD_5V","C685 C686 C687 C688",10)
    require(sink_lo >= 47 and sink_hi + downstream <= 100, "Check PPHV input and protected load")
    require(local_lo >= 10 and source_lo >= 120 and source_hi <= 500,
            "Check PP5V direct capacitance and TSR 3 loading")
    print(f"U5 initial tolerance only. PPHV with U91 on up to {sink_hi+downstream:.2f} uF, "
          f"PP5V {source_lo:.1f}-{source_hi:.1f} uF. Derating and inrush open.")


def inspect_ratings(out):
    """Check the visible native fields against the original MAIN inventory.

    Studio serializes each symbol on one line. Inspect the field attributes
    separately so a later hidden field cannot mask a visible rating.
    """
    source = [item for b in ("MAIN","CORE")
              for item in read(SOURCE / f"BETTY-{b}.json")["intent"]["components"]]
    pending = {p["ref"]: p for p in source}
    pd_capacitance(pending)
    # TI TPS25751D 6.4. Check the proposed parts independently of the
    # drawing. A moved positive terminal or support block changes startup.
    radial = "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm"
    smd = "Capacitor_SMD:C_0603_1608Metric"
    for ref,rail,value,mpn,voltage,tolerance,land in [
        ("C381","CC1","330p","CC0603JRNPO9BN331","50V","5%",smd),
        ("C382","CC2","330p","CC0603JRNPO9BN331","50V","5%",smd),
        ("C687","PD_5V","220u","EEU-FR1C221","16V","20%",radial),
        ("C688","PD_5V","1u","CC0603KRX7R8BB105","25V","10%",smd),
        ("C689","PD_SINK","68u","EEU-FR1V680","35V","20%",radial),
    ]:
        p = pending[ref]
        require(p["between"] == [rail,"GND"] and p["support"] == "U5"
                and p["kind"] == ("CP" if land == radial else "C")
                and p["value"] == value and all(p["fields"][k] == v for k,v in {
                    "MPN":mpn,"Voltage":voltage,"Tolerance":tolerance,"Footprint":land}.items()),
                "Check U5 local capacitance, polarity or part at "+ref)
    field = re.compile(r'\(property "([^"]+)" "([^"]*)" (.*?)(?=\(property |\(pin |$)')
    for page in [*out.glob("*.kicad_sch"), *(out.parent/"CORE").glob("*.kicad_sch")]:
        with page.open(encoding="utf8") as file:
            data = file.read()
            # A page saved from the editor has multiline property bodies.
            if re.search(r"\(symbol\s*\n\s*\(lib_id ", data):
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
    print(f"Checked all visible fields on {len(source)} MAIN and CORE passives")


def wire_graph(text):
    """Only drawn segments connect here. Net names cannot bridge a gap."""
    edges = defaultdict(list)
    for values in re.findall(r"\(wire \(pts \(xy ([-.\d]+) ([-.\d]+)\) \(xy ([-.\d]+) ([-.\d]+)\)",text):
        x,y,u,v = map(float,values)
        edges[x,y].append((u,v))
        edges[u,v].append((x,y))
    return edges


def check_power_symbols(page):
    """Studio return and supply library symbols are upright at zero degrees."""
    text = re.sub(r"\s+", " ", page.read_text(encoding="utf8"))
    rails = {}
    for instance in text.split('(symbol (lib_id "')[1:]:
        lib = instance.split('"', 1)[0]
        if lib not in ("SCStudio_Power:Return", "SCStudio_Power:Rail",
                       "StudioPower:GND", "StudioPower:VCC"):
            continue
        position = re.search(r'\(at ([-.\d]+) ([-.\d]+) ([-.\d]+)\)', instance)
        name = re.search(r'\(property "Value" "([^"]+)"', instance)
        require(position and name, page.name + " malformed power symbol")
        x, y, angle = map(float, position.groups())
        require(angle == 0 and "(mirror x)" not in instance.split("(property", 1)[0],
                f"{page.name} {name[1]} at {x}, {y} must point up for supply or down for return")
        rails[x, y] = name[1]
    if page.stem in ("Host_Detail", "BETTY-USB"):
        check_w08_returns(page.name, text, rails)


def check_w08_returns(name, text, rails):
    """Read both the stock contact numbers and their edited symbol positions."""
    from pin_contract import W08
    symbol = "Studio_Connector:Conn_01x30_Shielded_W08"
    placement = re.search(r'\(symbol \(lib_id "' + symbol +
                          r'"\) \(at ([-.\d]+) ([-.\d]+) 0\)( \(mirror y\))?', text)
    require(placement, name + " W08 connector missing or rotated")
    x, y = map(float, placement.group(1, 2))
    side = -1 if placement[3] else 1
    body = text.split('(symbol "' + symbol + '"', 1)[-1].split('(embedded_fonts', 1)[0]
    pins = {}
    for pin in body.split("(pin ")[1:]:
        at = re.search(r'\(at ([-.\d]+) ([-.\d]+) ', pin)
        number = re.search(r'\(number "([^"]+)"', pin)
        require(at and number, name + " unreadable W08 pin")
        pins[number[1]] = (round(x + side * float(at[1]), 4), round(y - float(at[2]), 4))
    require(set(pins) == {str(i) for i in range(1, 31)} | {"SH"}, name + " W08 pin inventory")
    edges = wire_graph(text)
    dots = {tuple(map(float, p)) for p in re.findall(r"\(junction \(at ([-.\d]+) ([-.\d]+)\)", text)}
    order = W08[::-1] if name == "BETTY-USB.kicad_sch" else W08
    for origin, net in (("SH", "GND"), (str(order.index("CHASSIS")+1), "CHASSIS")):
        todo, seen = [pins[origin]], set()
        while todo:
            p = todo.pop()
            if p in seen:
                continue
            seen.add(p)
            require(len(edges[p]) < 3 or p in dots, f"{name} missing {net} junction at {p}")
            todo.extend(edges[p])
        expected = {str(i) for i, n in enumerate(order, 1) if n == net} | {origin}
        require({n for n, p in pins.items() if p in seen} == expected, name + " W08 wiring " + net)
        symbols = seen.intersection(rails)
        require(len(symbols) == 1 and rails[next(iter(symbols))] == net,
                name + " W08 needs one visible return for " + net)
        if net == "GND":
            require(next(iter(symbols))[1] > pins["SH"][1], name + " place GND below SH")


def check_bridge_review(main, usb, core):
    """B0 interface coordinates are review evidence only. B1 remains on hold."""
    from pin_contract import CONTACT, SIGNALS
    routes = {
        10: ("H23", "HOST_TX_P", "D7"), 11: ("H22", "HOST_TX_N", "C7"),
        13: ("K23", "ROUTER_TX_P", "D9"), 14: ("K22", "ROUTER_TX_N", "C9"),
        16: ("F22", "HOST_REF_P", "F6"), 17: ("F23", "HOST_REF_N", "E6"),
        19: ("U2", "GR_RESET_N", "A13"),
    }
    for contact,(ball,net,fpga) in routes.items():
        require(usb["U1."+ball]==net, "Intel B0 interface "+ball)
        require(usb[f"J2.{31-contact}"]==main[f"J108.{contact}"], "J5 link "+ball)
        expected = {10:"PCIE_TX_P",11:"PCIE_TX_N",13:"PCIE_RX_P",14:"PCIE_RX_N",
                    16:"PCIE_REF_P",17:"PCIE_REF_N",19:"PCIE_PERST_N"}
        require(core["U1."+fpga]==expected[contact], "CORE lane "+fpga)
    require({pad[3:] for pad in usb if pad.startswith("U1.")}==set(SIGNALS)|{"U2"},
            "Intel B0 signal subset")
    for i,pad in enumerate(("B10","B11","A3","A2","A10","A11","B3","B2")):
        role=CONTACT[pad]
        ball,=[p for p,n in SIGNALS.items() if n==role]
        cap,res=f"C{i+3}",f"R{i+1}"
        for net,pair in (("J5_"+role,{"J5."+pad,cap+".1"}),
                         ("AC_"+role,{cap+".2",res+".1"}),
                         (role,{res+".2","U1."+ball})):
            require({p for p,name in usb.items() if name==net}==pair, "Intel port A "+net)
    for pin in ("J5.A5","J5.B5","J5.A6","J5.B6","J5.A7","J5.B7","J5.A8","J5.B8","U1.G1","U1.G2"):
        require(usb[pin] is None, "Unverified J5 contact "+pin)
    require(usb["R9.1"]=="GR_RESET_N" and usb["R9.2"]=="HOST_RESET_N", "Reset hold")
    print("Intel B0 signal study: 8 J5 fast contacts and 7 PCIe contacts. B1 unqualified.")


def check_dual_port(boards, folder):
    from pin_contract import W08, CONTACT
    usb, main, core = (boards[key] for key in ("USB", "MAIN", "CORE"))
    check_bridge_review(main, usb, core)
    for n, net in enumerate(W08, 1):
        require(main[f"J108.{n}"] == usb[f"J2.{31-n}"] == net, f"W08.{n}")
    for net, expected in {
        "CC1": "J1.A5 J2.26", "CC2": "J1.B5 J2.25",
        "USB_DM": "J1.A7 J1.B7 J2.29 D2.1", "USB_DP": "J1.A6 J1.B6 J2.28 D2.2",
        "VBUS": "J1.A4 J1.A9 J1.B4 J1.B9 J4.1 D1.4 D1.5 D1.6 C11.1 C12.1 C13.1 C14.1",
        "J5_VBUS": "J5.A4 J5.A9 J5.B4 J5.B9",
    }.items():
        require({p for p, name in usb.items() if name == net} == set(expected.split()),
                "Front port isolation " + net)
    for pin in "D1.1 D1.2 D1.3 D1.7 D2.3 C11.2 C12.2 C13.2 C14.2".split():
        require(usb[pin]=="GND", "J1 circuit return "+pin)
    require(main["U5.28"] == "CC1" and main["U5.29"] == "CC2", "PD ownership")
    links = csv_rows(BASE / "controller/contacts.csv")
    for n, site in {2:48, 3:49, 10:46, 11:45, 13:43, 14:42, 16:40, 17:39, 19:37}.items():
        net = W08[n-1]
        require(main[f"J301.A{site}"] == core[f"J401.A{site}"] == net, "CORE " + net)
        matches = [r for r in links if r["signal"] == net]
        require(len(matches) == 1 and
                tuple(matches[0][k] for k in ("MAIN","CORE","site","main_endpoint")) ==
                ("J301","J401",f"A{site}",f"J108.{n}"), "Mezzanine table " + net)
    for row in csv_rows(BASE.parent / "fpga/contracts/gtp.csv"):
        require(core["U1." + row["ball"]] == row["net"], "GTP " + row["ball"])
    for pads, nets in (
        (usb, {"ROUTER_TX_P":"C1.1", "ROUTER_TX_N":"C2.1", "PCIE_RX_P":"C1.2", "PCIE_RX_N":"C2.2"}),
        (core, {"USB_DM":"U2.B9", "USB_DP":"U2.A9",
                "PCIE_TX_P":"C759.1", "PCIE_TX_N":"C760.1",
                "HOST_TX_P":"C759.2", "HOST_TX_N":"C760.2",
                "HOST_REF_P":"U95.8", "HOST_REF_N":"U95.9",
                "GTP_CLK_P":"U95.6 C768.1", "GTP_CLK_N":"U95.7 C769.1",
                "PCIE_REF_P":"C768.2", "PCIE_REF_N":"C769.2",
                "HOST_RESET_N":"R600.1 U93.2", "GND":"R600.2",
                "PCIE_PERST_N":"U93.4 U1.A13"})):
        for net, points in nets.items():
            for pad in points.split():
                require(pads[pad] == net, f"{pad} expected {net}")
    if folder:
        native_hold = {"J5","U1"} | {f"C{i}" for i in range(1,11)} | {f"R{i}" for i in range(1,10)}
        protection = {"D1","D2","C11","C12","C13","C14"}
        for board, held in (("USB", native_hold | protection), ("CORE", {"U95"})):
            terms = {(r["Reference"],r["Pad"]):r for r in
                     csv_rows(folder / board / "handoff/terminals.csv")}
            for ref in held:
                flags = {r["DNP"] for (part,_),r in terms.items() if part == ref}
                require(flags == {"True"}, f"Assembly hold {board}.{ref}")
            if board == "USB":
                require(terms["D1","7"]["Value"]=="TVS2200DRVR" and
                        terms["D2","3"]["Value"]=="TPD2E2U06DCKR" and
                        all(terms[f"C{i}","1"]["Value"]=="10n" for i in range(11,15)),
                        "J1 clamp or local capacitance changed")
                roles = dict(CONTACT, A5="CC1", B5="CC2", A6="D+", B6="D+", A7="D-", B7="D-")
                for pin, role in roles.items():
                    term = terms["J5",pin]
                    name = role.replace("_P","+").replace("_N","-")
                    connected=role.startswith(("TX","RX"))
                    require(term["Connection"]==("connected" if connected else "NC") and
                            term["PinName"]==name+"_"+pin and
                            (not connected or term["Net"].lstrip("/")==usb["J5."+pin]), "J5 path "+pin)
                require(all(r["Value"]=="JHL8440" and r["OnBoard"]=="False"
                            for (part,_),r in terms.items() if part=="U1"),"Intel signal study only")
                for ref in native_hold - {"J5","U1"}:
                    expected = ("0R" if ref=="R9" else "2R2") if ref.startswith("R") else (
                        "330n" if ref in ("C3","C4","C7","C8") else "220n")
                    require(terms[ref,"1"]["Value"]==expected, "J5 study value "+ref)
                require({r["References"] for r in csv_rows(folder/board/"handoff/bom.csv")} ==
                        {"J1","J2","J4"}, "USB assembly hold changed")
    print("J1 data/CC and CORE links checked. J5 DNP, reference clock interrupted at U95.")


def check_usb_pair(out):
    """Both J108 data exits should stay straight through final Studio fan-out."""
    text = re.sub(r"\s+", " ", (out/"Host_Detail.kicad_sch").read_text(encoding="utf8"))
    edges = wire_graph(text)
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


def check_carrier_notes(key, out):
    """Check visible pin callouts separately from KiCad connectivity."""
    def notes(page):
        text = (out / (page + ".kicad_sch")).read_text(encoding="utf8")
        return " ".join(" ".join(re.findall(r'\(text\s+"([^"]+)"', text)).split())

    root = notes("BETTY-" + key)
    if key in ("TOP", "BOT"):
        top = key == "TOP"
        dest = "J101" if top else "J102"
        order = "pin 1 to 40, pin 40 to 1" if top else "pin 1 to 1, pin 40 to 40"
        require(order in root and "J8 to MAIN " + dest in root, key + " ribbon orientation")
        rows = {int(a):int(b) for cable in read(SOURCE / "BETTY.json")["cables"]
                if cable["from"] == key + ".J8" for a, b, _ in cable["pins"]}
        for index in range(6):
            page = notes("Section_03" if index < 3 else "Section_01")
            base = 1 + 6*index
            require(f"XLR 2/3 to {dest}.{rows[base]}/{rows[base+1]}" in page and
                    f"TRS T/R to {dest}.{rows[base+3]}/{rows[base+4]}" in page,
                    f"{key} J{index+1} contact note disagrees with the harness")
        require(f"2/3 from {dest}.{rows[37]}/{rows[38]} (+/-)" in notes("Section_01"),
                key + " Main output polarity")
        return
    expected = {
        "HP": ("MAIN J103", "R226 is on MAIN", "Tip left. Ring right.", "W04 / MAIN J104", "RV1"),
        "NET": ("MAIN U20", "MAIN J105", "G via pin 9", "A 1/2. B 3/6. C 4/5. D 7/8."),
        "RPS": ("2 to J109.1 (+24 V)", "3 to J109.2 (0 V)", "1 and 4 empty on harness only"),
        "USB": ("J5 / AC only", "W08 / MAIN J108", "W13 / MAIN J113", "J2.30 to J108.1.",
                "USB 2.0 HS to CORE U2", "CC to MAIN U5", "Reset held low by CORE R600", "Keep U95 DNP"),
    }
    for note in expected[key]:
        require(note in root, key + " check printed connector note " + note)


def check_sheet_references(out):
    """Resolve printed directions against KiCad's sheet numbers and component ownership."""
    xml = ET.parse(out / "netlist.xml")
    numbers = {s.get("name"):s.get("number") for s in xml.findall("design/sheet")}
    owners = {c.get("ref"):numbers[c.find("sheetpath").get("names")]
              for c in xml.findall("components/comp")}

    def directions(name, *phrases):
        text = (out / (name + ".kicad_sch")).read_text(encoding="utf8")
        notes = re.findall(r'\(text\s+"([^"]+)"', text)
        for phrase in phrases:
            require(phrase in " ".join(" ".join(notes).split()), name + " check direction " + phrase)

    directions("Control_2", "PPHV to U91 / sheet " + owners["U91"])
    directions("Control_2", "I2Ct 0x21", "ADC 0 / 0")
    directions("Front_L_Cable", "I2C 0x23. A2/A1/A0 = 0/1/1")
    directions("Front_R_Cable", "I2C 0x22. A2/A1/A0 = 0/1/0")
    directions("Phantom", "Sheet " + owners["D13"] + " / W09 via D13",
               "FLEX 01 example / sheet " + owners["U116"] + ".")
    directions("PortPower_Detail", "U80 / P48 on sheet " + owners["U80"],
               "PP5V on sheet " + owners["U5"] + ".")
    directions("BETTY-MAIN", owners["J301"] + " J301 to CORE J401.")
    directions("Host_Detail", "19 to CORE reset input U93.", "16 and 17 open at CORE U95 (DNP).")
    directions("Indicator_Detail", "W14 / 1 +5V, 2 DATA, 3 GND")
    for ch in range(12):
        pin = f"P{ch//8}{ch%8}"
        directions(f"Flex{ch+1:02}", f"U82 {pin} / sheet " + owners["U82"] + ".")
        directions(f"Aux{ch+1:02}", f"U{83+ch//6} / AUX {ch+1:02} from one DAC.")
    print("Checked printed MAIN cross-references against native sheet numbers and 12 channel assignments")


def inspect_pages(key, out, schematic):
    report = read(out / "report.json")
    pages = {p["id"]: p for p in report["sheets"]}
    for page in out.glob("*.kicad_sch"):
        check_power_symbols(page)
    require(report["nativeConnectivity"] == "pass", key + " native connectivity")
    require(not schematic["erc"]["errors"], key + " electrical errors")
    require(not report["readability"]["printedConflicts"], key + " printed conflicts")
    require(all(not page["metrics"]["wireCrossings"] for page in pages.values()),
            key + " inspect schematic wire crossings")
    if key == "CORE":
        require(len(pages) == 12 and pages["BETTY-CORE"]["paper"] == "A1", "CORE hierarchy")
        require(not report["libraries"]["conflictingLibraries"], "CORE symbol conflicts")
        groups = {row["id"]:set(row["references"]) for row in report["blocks"]}
        for name, ref, nearby in (
            ("Fabric","U1","U6 C589 C590 C591 C592 R287 R288 R289"),
            ("Supervisor","U2","C472 C473 C474"),
            ("Rails","U94","C761 C762 R601 R602"),
            ("PCIe","U93","C758 R600"), ("PCIe","U95","C768 C769 C770 C771"),
            ("PCIe","Y5","C767")):
            require(ref in pages[name]["positions"] and set(nearby.split()) <= groups[ref],
                    "CORE block " + ref)
        check_assembly_holds(out)
        return
    if key != "MAIN":
        check_carrier_notes(key, out)
        count = 4 if key in ("TOP","BOT") else 1
        paper = "A3" if key=="USB" else "A4"
        require(len(pages)==count and all(p["paper"]==paper for p in pages.values()), key+" paper size")
        if key=="USB":
            require(not pages["BETTY-USB"]["metrics"]["wireCrossings"], "J5 and J1 fan-out")
        if key=="NET":
            page, = pages.values()
            require(len(page["directLinks"])==9 and not page["labelLinks"]
                    and not page["metrics"]["wireCrossings"], "NET must expose all nine wires")
        return
    require(not report["libraries"]["conflictingLibraries"],
            "MAIN symbol definitions conflict " + str(report["libraries"]["conflictingLibraries"]))
    inspect_ratings(out)
    check_sheet_references(out)
    check_usb_pair(out)
    root = pages["BETTY-MAIN"]
    bus, = root["buses"]
    # The CORE arrays are the seventh interface on the C2 overview.
    # Check the actual aggregate bus and each child separately.
    require(root["paper"] in ("A3","A4") or
            (root["paper"]=="A2" and bus["entries"]==324 and len(bus["blocks"])==7),
            "Check MAIN overview size against interface count")
    require(pages["Map_Supervisor"]["paper"] in ("A3","A4"), "Supervisor overview too large")
    for code in ("BETTY-MAIN","Map_Supervisor","Control_4"):
        require(not pages[code]["metrics"]["wireCrossings"],code+" overview wiring")
    blocks = {p["id"]: p for p in report["blocks"]}
    for warning in report["warnings"]:
        require(warning["code"] not in ("passive_rating_not_visible", "missing_source_ratings",
                                        "remote_bypass", "unexplained_bypass"),
                "Check component fields and local bypass " + str(warning))
    for sheet, owner in (("Network_Detail","U20"), ("Link_A_Detail","U21"),
                         ("Link_B_Detail","U22")):
        page = pages[sheet]
        require(set(page["positions"]) == {owner} and not page["metrics"]["wireCrossings"],
                "Inspect local wiring on " + sheet)
        if owner in ("U20","U21","U22"):
            n = int(owner[1:]) - 20
            require({f"J{105+n}", f"Y{2+n}", f"C{366+n}", f"R{603+2*n}", f"R{604+2*n}",
                     f"R{609+2*n}", f"R{610+2*n}"}
                    <= set(blocks[owner]["references"]), "PHY " + owner)
    for page,owner,expected in (
        ("Host_Detail","J108",{"J108"}),
        ("Indicator_Detail","U92",{"J114","C757","R598","R599"}),
        ("Cooling_Detail","U90",{"J110","J111","F1","R573","R574","R575","R576","C697","C698","C699"}),
        ("Control_2","U5",{"J113","C381","C382","C383","C586","C587","C588","C687","C688","C689"}),
        ("Inhibit_1","U70",{"U71","U72","U73","C347","C348","C349","C350"}),
        ("Headphones_2","U242",{"U243","U246","J103","C341","C342","C343","C344","R226"})):
        require(set(pages[page]["positions"]) == {owner} and expected <= set(blocks[owner]["references"])
                and not pages[page]["metrics"]["wireCrossings"], "Check wiring on " + page)
    for name,block in blocks.items():
        if name.startswith(("U","J")):
            require(block.get("reading",{}).get("notes"), "No design context for "+name)
    # Each repeated detail is a real child with its own pin namespace.
    require(len(pages) == 55, "Expected eight overviews and 47 MAIN circuit sheets")
    require(set(pages["Level"]["positions"]) == {"J104","SW1"} and
            "R572" in blocks["SW1"]["references"], "MAIN level and recovery switch")
    for bank in range(2):
        letter = "LR"[bank]
        parent = "Map_Audio_" + letter
        for name, expected in (
            ("Codec"+str(bank), {"U"+str(30+bank), "U"+str(32+bank)}),
            ("Front_"+letter+"_Cable", {"J"+str(101+bank), "U"+str(83+bank)}),
        ):
            sheet = pages[name]
            require(sheet["parent"] == parent and set(sheet["positions"]) == expected,
                    "Wrong row or converter set on "+name)
            require(not sheet["metrics"]["wireCrossings"] and sheet["paper"] in ("A4","A3"),
                    "Check converter or harness drawing "+name)
    for name, expected in (
        ("Rails", {"U"+str(i) for i in range(63,68)}),
        ("PortPower_Detail", {"U86", "U60", "U61"}),
        ("Phantom", {"U81", "U87"}),
    ):
        page = pages[name]
        require(page["parent"]=="Map_DC_Rails" and set(page["positions"])==expected
                and not page["metrics"]["wireCrossings"], "Check DC flow "+name)
    require({"J109","D13","D14","U86","U91"} <= set(blocks["U86"]["references"]),
            "W09, PD input and AC-only source branch must be visible together")
    for channel in range(1,13):
        suffix = f"{channel:02}"
        row = "Map_Audio_" + ("L" if channel <= 6 else "R")
        base = 100 + channel*10
        for tag, expected in (
            ("Flex", {f"U{base+i}" for i in (0,1,2,3,6)}),
            ("Aux", {f"U{base+i}" for i in (4,5,200)}),
        ):
            page = pages[tag+suffix]
            require(page["parent"]==row and set(page["positions"])==expected,
                    "Cross-channel or incomplete instance "+tag+suffix)
            require(page["paper"] in ("A2","A3","A4") and not page["metrics"]["wireCrossings"],
                    "Check instance size or wire crossings "+tag+suffix)
    for old in ("Feed","Filter","AuxRow","PointOfLoad_","Capture","Playback","MicCutoff_Detail","Supplies_Detail"):
        require(not any(out.glob(old+"*.kicad_sch")), "Stale child sheet "+old)
    for block in read(out.parent/"CORE/report.json")["blocks"]:
        require(block["id"] not in blocks, "Ambiguous bypass owner " + block["id"])
        blocks[block["id"]] = block
    targets = csv_rows(SOURCE/"bypass.csv")
    require(len(targets)==len({r["capacitor"] for r in targets})==246,"Bypass register")
    for item in targets:
        owner = item["proposed_pin"].split(".")[0]
        bank = {"U6":"U1", "U243":"U242", "U246":"U242",
                "Y2":"U20", "Y3":"U21", "Y4":"U22"}.get(owner,owner)
        if 310 <= int(owner[1:]) <= 423:
            bank = owner[:-1]+"0"
        require(owner in blocks[bank]["references"] and item["capacitor"] in blocks[bank]["references"],
                "Bypass separated from target " + item["capacitor"])
    print(f"Checked the MAIN overviews, 12 FLEX/AUX pairs, device notes and {len(targets)} bypass locations")


def check_assembly_holds(out):
    # Native DNP must leave the footprints and netlist intact while removing
    # the unqualified input and export parts from the purchasing quantity.
    review = read(out / "handoff/review.json")
    excluded = review["excludedFromOrder"]
    for ref in (("U95",) if out.name=="CORE" else ("D14", "U86")):
        require("dnp" in excluded.get(ref, []), ref + " missing native do-not-populate flag")
    require("D13" not in excluded, "D13 must remain available for the W09 study")
    require(review["orderQuantity"] == review["components"] - len(excluded),
            "MAIN assembly quantity conflicts with the declared exclusions")


def compare_exports(board, saved, fresh, pads, parts):
    """Independently check a KiCad CLI re-export before a layout review."""
    check_xml(fresh, pads, parts)

    def rows(directory):
        doc = ET.parse(directory / "netlist.xml")
        symbols = {p.get("ref"): (p.findtext("value"), p.findtext("footprint"))
                   for p in doc.findall("components/comp")}
        signals = {(p.get("ref"), p.get("pin")): (net.get("name"), p.get("pintype"))
                   for net in doc.findall("nets/net") for p in net.findall("node")}
        return symbols, signals

    require(rows(saved) == rows(fresh), board + " re-export differs from the published netlist")
    sheets = read(fresh / "erc.json")["sheets"]
    warnings = []
    for sheet in sheets:
        for item in sheet["violations"]:
            require(item["severity"] == "warning" and item["type"] == "isolated_pin_label",
                    f"{board} ERC: {item}")
            warnings.extend(x["description"] for x in item["items"])
    expected = ["Label 'LA_G'", "Label 'LB_G'", "Label 'NET_G'"] if board == "MAIN" else []
    require(sorted(warnings) == expected, board + " review the Ethernet contact disposition")
    if board == "RPS":
        require(not list(saved.glob("*.kicad_pcb")), "Purchased RPS must not become a fabricated PCB")
        return
    pcb = read(fresh / "pcb.json")
    require(not pcb["violations"] and not pcb["schematic_parity"],
            board + " inspect the error-level placement and parity findings")
    print(f"{board} fresh export matches, {len(warnings)} known ERC warnings, "
          f"{len(pcb['unconnected_items'])} unrouted groups")


def joined_carrier(boards):
    """Verify the physical split before checking system-wide endpoint sets."""
    main, core = boards["MAIN"], boards["CORE"]
    sites = set()
    common = set()
    for row in csv_rows(BASE / "controller/contacts.csv"):
        j, k, site, net, role = (row[key] for key in ("MAIN","CORE","site","signal","role"))
        require((j,k) in {("J301","J401"),("J302","J402")} and (j,site) not in sites,
                "Duplicate or incorrect connector " + j + "." + site)
        sites.add((j,site))
        if role in {"active","rail","return"}:
            expected = (net, net)
            common.add(net)
        elif role == "reserve":
            expected = (None,None)
        elif role == "GTP_RX_GND":
            expected = ("GND",net)
        else:
            require(role in {"GPIO_1V8","MCU_GPIO_REVIEW","GTP_FLOAT"}, "Unknown role "+role)
            expected = (None,net)
        require((main[j+"."+site],core[k+"."+site]) == expected, "Mezzanine " + j+"."+site)
    require(len(sites)==600, "Mezzanine size")
    require(not ({p.split(".")[0] for p in main} & {p.split(".")[0] for p in core}),
            "MAIN and CORE have ambiguous references")
    require((set(main.values()) & set(core.values())) - {None} == common,
            "Shared net name without a verified connector")
    print("600 MAIN to CORE contacts checked")
    return {p:n for p,n in (main | core).items()
            if not p.startswith(("J301.","J302.","J401.","J402."))}


def check_gallery(folder, boards, expected):
    """Check visible TraceForge links independently of the machine-readable harness."""
    from html import unescape
    from urllib.parse import unquote
    text=(folder/"index.html").read_text(encoding="utf8")
    diagram=(folder/"system.svg").read_text(encoding="utf8")
    summary=read(folder/"summary.json")
    require(diagram in text and set(summary["boards"])==set(boards), "Stale system gallery")
    for key, pins in boards.items():
        entry=summary["boards"][key]
        actual=read(folder/key/"summary.json")
        for field in ("project","components","pages","drawing","status","electricalSHA256","sourcePinsChecked"):
            require(entry[field]==actual[field], f"Stale {key} summary {field}")
        require(actual["terminals"]==actual["signalIndex"]["endpoints"]==len(pins) and
                entry["sourcePinsChecked"] in (None,len(pins)), key+" terminal count")
        require(f'href="{key}/index.html">{key}</a></td><td>{entry["components"]}</td><td>{entry["pages"]}</td>'
                in text, key+" gallery link or totals")
    links=re.findall(r'<a href="([^"/]+)/index.html#trace=([^"]+)">([^<]+)</a>', text)
    target=[r[k] for r in expected for k in ("from","to")]
    require([board+"."+unquote(pin) for board,pin,_ in links]==target and
            [unescape(label) for _,_,label in links]==target, "Stale gallery cable links")
    require(summary["connectionsChecked"]==len(expected), "Stale gallery harness count")
    print(f"Gallery checked for {len(boards)} projects and {len(links)} cable links")


def check_interfaces(folder):
    """Compare C2 cable intent, the two published tables and KiCad terminals."""
    manifest = read(SOURCE / "BETTY.json")
    boards = {}
    for board in [*manifest["boards"], "CORE"]:
        pads, parts = source_map(read(SOURCE / f"BETTY-{board}.json"))
        check_xml(folder / board, pads, parts)
        boards[board] = pads
    carrier_contracts(boards, manifest["cables"])
    joined_carrier(boards)
    check_dual_port(boards, folder)
    terminals = {}
    for board in manifest["boards"]:
        for row in csv_rows(folder / board / "handoff/terminals.csv"):
            key = f"{board}.{row['Reference']}.{row['Pad']}"
            require(key not in terminals, "Repeated terminal " + key)
            terminals[key] = row["Net"].rsplit("/", 1)[-1]
    expected = []
    used = set()
    for cable in manifest["cables"]:
        for a, b, net in cable["pins"]:
            row = {"cable": cable["id"]}
            for end, pin in (("from", a), ("to", b)):
                key = f"{cable[end]}.{pin}"
                board, pad = key.split(".", 1)
                require(key not in used, "Duplicate endpoint " + key)
                used.add(key)
                require(terminals[key] == boards[board][pad] == net, "Wrong net at " + key)
                row[end], row[end + "Net"] = key, net
            expected.append(row)
    require(csv_rows(folder / "harness.csv") == expected, "Stale harness.csv")
    require(read(folder / "system.json") == dict(boards=list(manifest["boards"]), contacts=expected),
            "Stale system.json")
    check_gallery(folder, boards, expected)
    check_contact_table((BASE / "REVIEW.md").read_text(encoding="utf8"),
                        Counter(tuple(row.values()) for row in expected))
    print(f"{len(boards)} netlists and {len(used)} cable endpoints checked")


def check(folder, library, fresh=None):
    manifest = read(SOURCE / "BETTY.json")
    require(set(manifest["boards"]) == {"TOP", "BOT", "NET", "USB", "HP", "MAIN", "RPS"}, "Board set changed")
    allpads, allparts = {}, {}
    for key, filename in (manifest["boards"] | {"CORE":"BETTY-CORE.json"}).items():
        data = read(SOURCE / ("BETTY-"+key+".json" if key in ("MAIN","USB") else filename))
        pads, parts = source_map(data)
        allpads[key] = pads
        allparts[key] = parts
        total = f"{key:<5} {len(parts):4} parts {len(pads):4} pads"
        if folder:
            out = folder / key
            check_xml(out, pads, parts)
            if fresh is not None:
                compare_exports(key, out, fresh / key, pads, parts)
            check = read(out / "summary.json")
            inspect_pages(key, out, check)
            count = check["sourcePinsChecked"]
            if key in ("MAIN","USB"):
                if key=="MAIN":
                    check_assembly_holds(out)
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
    carrier_contracts(allpads, manifest["cables"])
    main = joined_carrier(allpads)
    usb = allpads["USB"]
    parts = allparts["MAIN"] | allparts["CORE"]
    check_dual_port(allpads, folder)
    contracts(main)
    check_phy_startup(main, parts)
    def check_pads(mapping, groups):
        for net,contacts in groups.items():
            for contact in contacts.split():
                require(mapping[contact]==net, "Host interface mismatch "+contact+" "+net)
    check_pads(main,{
        "MGTAVCC":"U1.D6 U1.D10 U1.E8 U1.F7 U1.F9 R602.2",
        "MGTAVTT":"U1.B5 U1.B7 U1.B9 U1.B11 U1.C4 U1.C8 U94.5 R601.2",
        "MGTRREF":"U1.F8 R601.1","1V0":"R602.1","1V8":"U93.5 C758.1",
        "PCIE_PERST_N":"U93.4 U1.A13","HOST_RESET_N":"U93.2 R600.1 J108.19",
        "5V":"U92.5 J114.1 C757.1","STATUS_DATA":"U2.F12 U92.2 R598.1",
        "STATUS_OUT":"U92.4 R599.1","PIXEL_IN":"R599.2 J114.2",
        "GND":"U92.1 U92.3 J114.3 U93.3 R598.2 R600.2"})
    require(allparts["CORE"]["R601"]["MPN"]=="RC0603FR-07100RL","GTP calibration value")
    print("GTP, common clock, held reset, W08 and STATUS electrical paths checked")
    require({pin for pin,net in usb.items() if net=="VBUS" and pin.startswith("J")} ==
            {"J1.A4","J1.A9","J1.B4","J1.B9","J4.1"}, "USB W13 only")
    require(usb["J4.2"]=="GND" and usb["J2.23"]=="CHASSIS","USB returns")
    spec=json.loads((BASE/"power/u85-policy.json").read_text(encoding="utf8"))
    check_i2c1(main, parts, spec)
    require(spec["before_mcu"]["gpio_event"] is None, "Unqualified PD_ALLOW event")
    readback=spec["readback_targets"]
    require(readback["0x16_required_events"]==[1,3,4,9,12,13,17,35] and
            readback["0x28_port"]==dict(role="sink",usb_gen=1,usb_communication=True,pd=True) and
            readback["0x29_control"]==dict(swap_to_source=False,swap_to_dfp=False) and
            readback["0x33_sink"]==dict(fixed_mv=[5000,15000,20000],max_ma=3000) and
            readback["0x37_sink_selection"]==dict(max_ma=3000,min_required_mw=60000,
                mismatch_below_mw=45000,disable_on_mismatch=True,
                equal_power_priority="lower voltage",pps=False),
            "Review TPS25751 policy against the STM32 readback checks")
    require(spec["controller"]==allparts["MAIN"]["U5"]["MPN"] and
            spec["eeprom"]["mpn"]==allparts["MAIN"]["U85"]["MPN"] and
            spec["eeprom"]["address_7bit"]==0x50 and spec["eeprom"]["bytes"]==65536 and
            spec["eeprom"]["bus"]=="I2Cc" and spec["eeprom"]["wp"]=="PD_LDO33" and
            spec["straps"]=={"ADC1":0,"ADC2":0,"startup":"SafeMode"},"PD boot contract")
    require([(p["role"],p["type"],p["mv"],p["ma"],p["max_powered_flex"],
              p.get("operator_confirmation",False)) for p in spec["main_load_contracts_in_priority_order"]]
            ==[("sink","fixed",20000,3000,12,False),("sink","fixed",15000,3000,4,True)],"PD tiers")
    require(spec["release"]==dict(image=None,sha256=None,gpio_contract_proven=False,
            assembly_hold=["D14","U86"],grant=False) and not spec["before_mcu"]["source_enabled"]
            and spec["separate_host_budget"]==dict(ac_only=True,mv=5000,ma=3000,dc_reserve_mw=18000,default_enabled=False),
            "Unqualified USB grant")
    print("W08 signals, W13 VBUS, U85 cold boot specification and assembly holds checked")
    require(allpads["RPS"] == {
        "J1.1":"ENTRY_N", "J1.2":None, "J1.3":"ENTRY_L",
        "A1.IN1":"ENTRY_N", "A1.IN3":"ENTRY_L",
        "A1.OUT1":"AC_24V", "A1.OUT2":"AC_24V", "A1.OUT3":"GND", "A1.OUT4":"GND",
        "J2.1":None, "J2.2":"AC_24V", "J2.3":"GND", "J2.4":None,
    }, "Review the purchased RPS-65-24 interface")
    require(allparts["RPS"]["A1"]["MPN"] == "RPS-65-24", "Power module identity")
    require(not {"ENTRY_N","ENTRY_L"}.intersection(allpads["MAIN"].values()),
            "Mains must stay outside MAIN")
    paths = [c for c in manifest["cables"] if c["id"] == "W09"]
    require(paths == [{"id":"W09","from":"RPS.J2","to":"MAIN.J109",
                       "pins":[[2,1,"AC_24V"],[3,2,"GND"]]}], "W09 polarity or contact change")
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
    require(len(wired) == 260, "Cable count")
    check_contact_table((BASE/"REVIEW.md").read_text(encoding="utf8"), expected_contacts)
    if folder:
        contacts = csv_rows(folder / "harness.csv")
        require(len(contacts) == 130, "Studio harness size")
        columns = ("cable", "from", "fromNet", "to", "toNet")
        published = Counter(tuple(row[k] for k in columns) for row in contacts)
        require(published == expected_contacts, f"Harness mismatch {list((expected_contacts - published))[:3]}")
    print("129 contacts and W08 shield, both ends accounted for")
    print("Purchased module and two harness mates on RPS have no fabricated lands")
    missing = Counter(
        p["MPN"] for board, entries in allparts.items() if board != "RPS"
        for p in entries.values() if not p.get("Footprint")
    )
    require(missing=={"JHL8440":1}, f"Review missing footprint assignments {dict(missing)}")
    print("All footprint assignments except USB.U1 signal-only study. HOLD for controller pinout.")
    print("MAIN single-terminal signals for review")
    names = Counter(n for n in main.values() if n)
    open_sites = {r["signal"] for r in csv_rows(BASE/"controller/contacts.csv")
                  if r["role"] in {"GPIO_1V8","MCU_GPIO_REVIEW","GTP_FLOAT","GTP_RX_GND"}}
    orphan = {n for n, count in names.items() if count == 1} - open_sites
    print(" ".join(sorted(orphan)))
    require(
        orphan == {k + "_G" for k in ("LA", "LB", "NET")}, "Review single-ended connections " + str(orphan)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--interfaces", action="store_true", help="C2 netlists and cable tables only")
    parser.add_argument("--folder", type=Path, default=BASE / "studio")
    parser.add_argument("--footprints", type=Path, help="Optional KiCad footprint library root")
    parser.add_argument("--exports", type=Path, help="Directory of fresh per-board KiCad XML, ERC and DRC exports")
    args = parser.parse_args()
    if args.source_only and args.exports:
        parser.error("Comparing exports requires a published project")
    if args.interfaces:
        if args.source_only or args.exports or args.footprints:
            parser.error("--interfaces uses the published netlists and terminal exports")
        check_interfaces(args.folder)
    else:
        check(None if args.source_only else args.folder, args.footprints, args.exports)
