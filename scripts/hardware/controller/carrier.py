# SPDX-License-Identifier: MIT
"""Verify both sides of the C3 mezzanine against the physical design and KiCad."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from netlist import CORE, HERE, check_xml, check_terminal_export, compare, expected, require, rows

MAIN = CORE.parent / "MAIN"
SOCKETS = {"J301": "J401", "J302": "J402"}
ARRAYS = set(SOCKETS) | set(SOCKETS.values())
# Sorted "reference pad short-net" lines, empty for NC, LF between rows.
# Pin changes outside the port and supply sheets require separate review.
UNCHANGED_MAIN = "757b531a13045dd4cfec1a08623bc34773da28ff104361b111ea3977a117a071"
PORT_SHEETS = {"Host_Detail", "Control_2", "PortPower_Detail", "Computer_FX3", "Host_Service",
               "FX3_Supplies", "FX3_Attach", "Host_Regulator", "Host_PD", "Host_Grant"}
FX3_REF = "U96"


def check_supervisor_bus(parts, pins):
    for ref,mpn in {"U404":"TCA9517ADGKR", **{f"R{i}":"RC0603FR-074K7L" for i in range(700,704)},
                    "C900":"CC0603KRX7R9BB104","C901":"CC0603KRX7R9BB104"}.items():
        require(parts[ref][0]==mpn and not parts[ref][2], f"FX3 supervisor assembly {ref}")
    for net,nodes in {
        "FX_SCL":"U96.D9 U404.2 R700.1", "FX_SDA":"U96.D10 U404.3 R701.1",
        "J402_STM71":"J302.F10 U404.7 R702.1", "J402_STM70":"J302.F9 U404.6 R703.1"
    }.items():
        require({f"{r}.{p}" for (r,p),v in pins.items() if v==net}==set(nodes.split()),net)
    for net,nodes in {"1V8":"U96.C11 U404.1 R700.2 R701.2 C900.1",
                      "3V3":"U404.5 U404.8 R702.2 R703.2 C901.1",
                      "GND":"U404.4 C900.2 C901.2"}.items():
        for node in nodes.split():
            require(pins[tuple(node.split("."))]==net,node)


def check_pd_boot(parts, pins, computer, host):
    """Cross-check both patch manifests against the two isolated boot buses."""
    for policy, u, mem, prefix, pull, address, strap in (
        (computer, "U5", "U85", "PD", 560, 0x21, 0),
        (host, "U103", "U104", "HPD", 642, 0x20, 7),
    ):
        supply = prefix + "_LDO33"
        e = policy["eeprom"]
        require(policy["controller"] == parts[u][0] == "TPS25751DREFR" and
                e["mpn"] == parts[mem][0] == "24LC512-I/SN" and
                not parts[u][2] and not parts[mem][2], f"{u} / {mem} population")
        require(e["address_7bit"] == 0x50 and e["bytes"] == 65536 and
                e["wp"] == e["supply"] == supply and e["program"] == "off-board" and
                e["bus"] == ("I2Cc" if u == "U5" else "HPD_BOOT"), f"{mem} patch target")
        require(policy["i2ct"]["address_7bit"] == address and
                policy["i2ct"]["preserve_after_patch"] is True and
                policy["straps"] == {"ADC1":strap, "ADC2":0, "startup":"SafeMode"},
                f"{u} boot address and straps")
        require(pins[u,"1"] == pins[mem,"7"] == pins[mem,"8"] == supply and
                all(pins[mem,p] == "GND" for p in "1234"), f"{mem} WP, power or address")
        for i, line in enumerate(("SDA","SCL")):
            net = f"{prefix}_BOOT_{line}"
            r = f"R{pull+i}"
            require(parts[r][0] == "RC0603FR-072K2L" and not parts[r][2] and
                    pins[r,"2"] == supply, f"{net} pull-up")
            require({node for node, name in pins.items() if name == net} ==
                    {(u,str(16+i)), (mem,str(5+i)), (r,"1")}, f"{net} isolation")
    for index, r in enumerate(("R285", "R286"), 1):
        require(parts[r][0] == "RC0603FR-0710KL" and not parts[r][2] and
                pins[r,"2"] == "GND" and
                {node for node, name in pins.items() if name == f"PD_OPT{index}"} ==
                {("U5",str(index+1)), (r,"1")}, f"U5 ADC{index} strap")
    require(pins["U103","2"] == "HPD_LDO33" and pins["U103","3"] == "GND",
            "U103 ADC straps")
    profiles = computer["main_load_contracts_in_priority_order"]
    require([(p["role"], p["type"], p["mv"], p["ma"], p["max_powered_flex"])
             for p in profiles] == [("sink","fixed",20000,3000,12), ("sink","fixed",15000,3000,4)]
            and profiles[1]["operator_confirmation"] is True, "COMPUTER sink profiles")
    require(host["power_role"] == "source" and host["data_role"] == "DFP" and
            host["source_pdos"] == [{"type":"fixed","millivolts":5000,"milliamps":3000}]
            and host["sink_pdos"] == [] and host["enable"]["requires_ac"] is True and
            all(host[key] is False for key in ("power_role_swap","data_role_swap","sink_path")),
            "HOST source profile")


def check_host(parts, pins):
    """AC-only converter, source-only boot straps and independent boot bus."""
    for r, part in {
        "U86":"TPSM63606RDLR", "U103":"TPS25751DREFR", "U104":"24LC512-I/SN",
        "U105":"TLV75533PDBVR", "U106":"TCA9517ADGKR", "R635":"RT0805BRD0741K2L",
        "U107":"TPS3808G30DBVR", "U108":"SN74HCS74PWR", "U109":"SN74LVC1G08DBVR",
        "R644":"RC0603FR-0710KL", "R645":"RC0603FR-0710KL",
        "R562":"RC0603FR-0768KL", "R292":"RC0603FR-0710KL",
        "R636":"RT0805BRD0710KL", "R295":"RC0603FR-0710KL",
    }.items():
        require(parts[r][0] == part and parts[r][2] == (r == "U86"), f"HOST assembly {r}")
    for net, nodes in {
        "HOST_REQ":"U82.20 U108.3 U109.2 R295.1",
        "HOST_CLEAR_N":"U107.1 U108.1 R644.1",
        "HOST_ARMED":"U108.5 U109.1",
        "HOST_EN":"U109.4 R645.1 U86.14",
        "AC_SENSE":"R562.2 R292.1 U82.17 U107.5",
        "HOST_FB":"U86.10 R635.2 R636.1 C848.2",
        "HOST_PG":"U86.13 U105.3 R638.1",
        "HOST_PP5":"U86.5 U86.8 U86.9 U105.1 U103.34 U103.35 C685.1 C686.1 C687.1 C688.1 R635.1 R638.2 C848.1 C852.1 C863.1",
        "HOST_3V3":"U105.5 U106.5 U106.8 U103.38 C853.1 C855.1 R639.2 R640.2 C858.1",
        "HOST_5V":"J115.1 U103.23 U103.24 U103.25 U103.32 U103.33 C861.1",
        "HOST_CC1":"J108.25 U103.28 C856.1", "HOST_CC2":"J108.26 U103.29 C857.1",
        "HOST_SCL":"U106.7 U103.9 R640.1", "HOST_SDA":"U106.6 U103.8 R639.1",
        "HPD_BOOT_SCL":"U103.17 U104.6 R643.1", "HPD_BOOT_SDA":"U103.16 U104.5 R642.1",
        "HPD_LDO33":"U103.1 U103.2 U104.7 U104.8 C859.1 C862.1 R641.2 R642.2 R643.2",
        "HPD_UNUSED_HV":"U103.20 U103.21 U103.22", "PC_UNUSED_PP5":"U5.34 U5.35",
    }.items():
        require({f"{r}.{p}" for (r,p),v in pins.items() if v == net} == set(nodes.split()),
                f"Incorrect HOST net {net}")
    for net, nodes in {
        "AC_24V":"U86.1 U86.16 R562.1", "PD_SDA":"U106.3", "WATCHDOG_3V3":"U107.3",
        "3V3":"U106.1 U82.3 U107.6 U108.2 U108.4 U108.10 U108.14 U109.5 R644.2",
        "PD_SCL":"U106.2", "GND":"U82.2 U82.21 R295.2 R636.2 U103.3 U104.1 U104.2 U104.3 R645.2 U107.2 U108.7 U108.11 U108.12 U108.13 U109.3",
        None:"U107.4 U108.6 U108.8 U108.9",
    }.items():
        for node in nodes.split():
            require(pins[tuple(node.split("."))] == net, f"Incorrect HOST termination {node}")


def check_attach(parts, pins):
    """Verify local E11 supply, isolated from raw PD and the accessory output."""
    for ref, mpn in {
        "U101":"TPS3808G01DBVR", "U102":"TPS22919DCKR", "R630":"RT0805BRD0790K9L",
        "R631":"RT0805BRD0710KL", "C846":"CC0603KRX7R9BB104", "C847":"CC0603KRX7R8BB105",
        **{f"R{k}":"RC0603FR-0710KL" for k in range(632,635)}
    }.items():
        require(parts[ref][0] == mpn and not parts[ref][2], f"Incorrect attach part {ref}")
    for net, nodes in {
        "FX_VBUS_DIV":"R630.2 R631.1 U101.5",
        "FX_VBUS_OK":"U101.1 R632.1 R633.1",
        "FX_VBUS_EN":"R633.2 R634.1 U102.3",
        "FX_VBUS_SENSE":"U102.5 U102.6 U96.E11 C830.1",
    }.items():
        require({f"{r}.{p}" for (r,p),n in pins.items() if n==net} == set(nodes.split()),
                f"Incorrect COMPUTER branch {net}")
    for net, nodes in {
        "VBUS":"R630.1 J113.1", "5V":"U101.3 U101.6 U102.1 C846.1 C847.1 R632.2 U96.E10",
        "GND":"R631.2 R634.2 U101.2 U102.2 C846.2 C847.2 C830.2", None:"U101.4 U102.4",
    }.items():
        for node in nodes.split():
            require(pins[tuple(node.split("."))] == net, f"Attach termination {node}")


def check_fx3_power(parts, pins):
    """Check dedicated rail, four bead branches, reset release and FSLC=100."""
    for ref, mpn in {
        "U99":"TPSM82866AA0HRDMR", "U100":"TPS3808G18DBVR", "Y5":"ASEMB-19.200MHZ-LY-T",
        "R626":"RC0603FR-0756K2L", "R627":"RC0603FR-0710KL", "R628":"RC0603FR-0710KL",
        "R629":"RC0603FR-0710KL", "C844":"CC0603KRX7R9BB104", "C845":"CC0603KRX7R9BB103",
        **{f"FB{k}":"BLM18PG121SN1D" for k in range(1,5)}
    }.items():
        require(parts[ref][0] == mpn and not parts[ref][2], f"Incorrect FX3 power part {ref}")
    for ref, nets in {
        "U99":"PG_5V FX_PG12 FX_VSET GND GND GND - GND GND GND GND 1V2_FX 1V2_FX "
              "1V2_FX 1V2_FX 1V2_FX 1V2_FX GND GND GND 5V 5V GND",
        "U100":"FX_RESET_N GND FX_PG12 - FX_1V8_CLK 5V",
        "Y5":"FX_1V8_CLK GND FX_CLK19 FX_1V8_CLK",
        "R626":"FX_VSET GND", "R627":"FX_PG12 5V",
        "R628":"FX_RESET_N FX_1V8_CLK", "R629":"FX_FSLC2 FX_1V8_CLK",
        "C844":"5V GND", "C845":"FX_1V8_CLK GND",
        "FB1":"1V2_FX FX_1V2_PLL", "FB2":"1V2_FX FX_1V2_RX",
        "FB3":"1V2_FX FX_1V2_TX", "FB4":"1V8 FX_1V8_CLK",
    }.items():
        for pad, net in enumerate(nets.split(), 1):
            require(pins[ref,str(pad)] == (None if net == "-" else net), f"FX3 power {ref}.{pad}")
    for pad, net in {"B2":"GND", "B4":"GND", "E6":"FX_FSLC2", "C6":None,
                     "C7":None, "D7":"FX_CLK19", "C5":"FX_RESET_N"}.items():
        require(pins[FX3_REF,pad] == net, f"FX3 reference {pad}")


def check_boot(parts, pins):
    """Check the complete SPI branches including unpopulated-mode floating H4."""
    require(parts["U97"] == ("W25Q16JWSSIQ", "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm", False),
            "Incorrect FX3 SPI flash")
    for name, ends in {
        "FX_SPI_CS_N": "U96.C1 U97.1 R617.1",
        "FX_SPI_MISO": "U96.C2 U97.2 R620.1",
        "FX_SPI_MOSI": "U96.D5 U97.5",
        "FX_SPI_SCK": "U96.D4 U97.6 R621.1",
        "FX_WP_N": "U97.3 R618.1",
        "FX_HOLD_N": "U97.7 R619.1",
        "FX_PMODE0": "U96.G4 R615.1",
        "FX_PMODE2": "U96.L4 R616.1",
    }.items():
        require({f"{r}.{p}" for (r,p),n in pins.items() if n == name} == set(ends.split()),
                f"FX3 boot branch {name}")
    require(pins["U96","H4"] is None and pins["U97","8"] == "1V8" and
            pins["U97","4"] == "GND" and pins["C831","1"] == "1V8", "FX3 boot supply or strap")
    for ref, mpn, rail in [
        ("R615","RC0603FR-0710KL","1V8"), ("R616","RC0603FR-0710KL","GND"),
        *((f"R{i}","RC0603FR-074K7L","1V8") for i in (617,618,619)),
        ("R620","RC0603FR-072KL","GND"), ("R621","RC0603FR-07100KL","GND"),
        ("C831","CC0603KRX7R9BB104","GND"),
    ]:
        require(parts[ref][0] == mpn and not parts[ref][2] and pins[ref,"2"] == rail,
                f"FX3 boot bias {ref}")


def check_mux(parts, pins):
    require(parts["U98"] == ("HD3SS3212IRKSR","BETTY:TI_RKS0020A_2.5x4.5_P0.5",False),
            "Unexpected COMPUTER switch")
    panel = check_terminal_export(CORE.parent / "USB", {"J2", "J5"})
    for lane, socket, contact, u5 in [(1,"A5","5","28"), (2,"B5","6","29")]:
        require(panel["J5",socket] == panel["J2",str(31-int(contact))] ==
                pins["J108",contact] == pins["U5",u5] == f"CC{lane}", f"CC{lane} orientation")
    for num, contact, ball, net in (("6","23","A9","PC_DP"), ("7","22","A10","PC_DM")):
        require(panel["J5","A"+num] == panel["J5","B"+num] ==
                panel["J2",str(31-int(contact))] == pins["J108",contact] ==
                pins[FX3_REF,ball] == net, f"USB 2 fallback {net}")
    # In TI figure 11 each position is TX+, TX-, RX+, RX- in this order.
    for lane, socket, port, start in (
        (1, ("A2","A3","B11","B10"), (19,18,17,16), 10),
        (2, ("B2","B3","A11","A10"), (15,14,13,12), 16),
    ):
        for j5, mux, offset, direction, sign in zip(socket,port,(0,1,3,4),"TTRR","PNPN"):
            name = f"SS_{direction}X{lane}_{sign}"
            pin = start + offset
            require(panel["J5",j5] == panel["J2",str(31-pin)] == pins["J108",str(pin)]
                    == pins["U98",str(mux)] == name, f"COMPUTER lane {name}")
    for pad, net in {"1":None,"2":"SS_OE_N","3":"FX_TX_AC_P","4":"FX_TX_AC_N",
                     "5":"GND","6":"3V3","7":"FX_RX_P","8":"FX_RX_N","9":"SS_FLIP",
                     "10":None,"11":"GND","20":"GND","21":"GND"}.items():
        require(pins["U98",pad] == net, f"Switch pad {pad}")
    cfg = json.loads((HERE.parent/"power/u85-policy.json").read_text())["readback_targets"]["0x5c_mux"]
    require(cfg["open_drain"] and cfg["initial_high"] and not cfg["internal_pulls"],
            "Unsafe switch initialization")
    for index, ref, event, net in [(1,"R624",3,"SS_FLIP"),(2,"R625",1,"SS_OE_N")]:
        require(cfg[f"GPIO{index}"] == dict(event=event, invert=index==2, net=net) and
                pins["U5",str(5+index)] == pins[ref,"1"] == net and pins[ref,"2"] == "3V3"
                and parts[ref][0]=="RC0603FR-0710KL" and not parts[ref][2], f"Mux GPIO{index}")


def check_usb_analog(parts, pins):
    for ref, ball, net, other, mpn in (
        ("R622","B3","FX_RUSB3","GND","RC0603FR-07200RL"),
        ("R623","C8","FX_RUSB2","GND","RC0603FR-076K04L"),
        ("C832","A5","FX_TX_P","FX_TX_AC_P","CC0402KRX7R7BB104"),
        ("C833","A6","FX_TX_N","FX_TX_AC_N","CC0402KRX7R7BB104"),
    ):
        require(parts[ref][0] == mpn and not parts[ref][2] and pins[ref,"2"] == other and
                {k for k,n in pins.items() if n == net} == {(FX3_REF,ball),(ref,"1")},
                f"Incorrect FX3 USB termination {ref}")


def check_fx3_bypass(components, pins, assignments):
    """Check each physical capacitor against its rail, ball and group allocation."""
    required = Counter()
    for row in rows("fx3-bypass.csv"):
        pin = row["ball"]
        net = row["local_net"]
        require(pins[FX3_REF, pin] == net, f"FX3 supply mismatch at {pin}")
        for value in (row["per_pin"] + " " + row["group_once"]).split():
            required[pin, net, value] += 1
    caps = {p["ref"]: p for p in components if p.get("support") == FX3_REF
            and p["kind"] == "C" and p["between"][1] == "GND"}
    actual = Counter()
    seen = set()
    for row in assignments:
        ref = row["capacitor"]
        owner, pin = row["proposed_pin"].split(".")
        if owner != FX3_REF:
            continue
        require(ref in caps and ref not in seen, f"Unexpected FX3 capacitor {ref}")
        seen.add(ref)
        part = caps[ref]
        net = row["supply"]
        require(not part.get("dnp") and part["value"] == row["value"]
                and part["between"] == [net, "GND"], f"Incorrect FX3 bypass {ref}")
        actual[pin, net, part["value"]] += 1
    require(actual == required and seen == set(caps), "FX3 bypass allocation differs from the ball schedule")


def check_retained(pins, ownership):
    retained = {p["reference"] for p in ownership if p["board"] == "MAIN"
                and Path(p["source_sheet"]).stem not in PORT_SHEETS}
    # C3 adds one independently checked load. Preserve the original pin digest.
    retained.remove("R704")
    lines = sorted(f"{r} {p} {n or ''}" for (r, p), n in pins.items() if r in retained)
    require(len(retained) == 1406 and len(lines) == 5389 and
            hashlib.sha256("\n".join(lines).encode()).hexdigest() == UNCHANGED_MAIN,
            "Review changes outside the MAIN port and supply sheets")


def cable_targets():
    table = rows("../studio/USB/W08.csv")
    w08 = {("J108", p["MAIN J108"]): p["net"] for p in table}
    require(len(table) == len(w08) == 30 and
            {int(p["MAIN J108"]) for p in table} == set(range(1,31)) and
            all(int(p["MAIN J108"])+int(p["USB J2"]) == 31 for p in table), "W08 contact order")
    return {**w08, ("J108", "SH"): "GND", ("J113", "1"): "VBUS",
            ("J113", "2"): "GND", ("J115", "1"): "HOST_5V", ("J115", "2"): "GND",
            ("J115", "3"): None}


def usb_wiring():
    """Return every populated conductor, including the W08 shield."""
    paths = {"J108": ("W08", "J2"), "J113": ("W13", "J4"), "J115": ("W15", "J6")}
    wires = []
    for (ref, pin), net in cable_targets().items():
        if net is None:
            continue
        cable, socket = paths[ref]
        other = str(31 - int(pin)) if ref == "J108" and pin != "SH" else pin
        wires.append(dict(cable=cable, **{"from": f"USB.{socket}.{other}"},
                          fromNet=net, to=f"MAIN.{ref}.{pin}", toNet=net))
    return wires


def system_wires(path):
    spec = json.loads(path.read_text(encoding="utf-8-sig"))
    require(spec["revision"] == "C3", "Expected C3 wiring")
    for board, source in spec["boards"].items():
        require(source == f"BETTY-{board}.json" and (path.parent / source).is_file(),
                f"Stale source for {board}")
    seen = set()
    for cable in spec["cables"]:
        for a, b, net, *other in cable["pins"]:
            left, right = f"{cable['from']}.{a}", f"{cable['to']}.{b}"
            require(len(other) <= 1 and left != right and not seen.intersection((left, right)),
                    f"Invalid cable contacts {left} to {right}")
            seen.update((left, right))
            yield {"cable": cable["id"], "from": left, "fromNet": net,
                   "to": right, "toNet": other[0] if other else net}


def check_usb_harness(table):
    def mapping(records):
        result = {}
        for r in records:
            if (r["cable"] not in {"W08","W13","W15"} and
                    not any(r[k].startswith(("USB.", "MAIN.J108.", "MAIN.J113.", "MAIN.J115."))
                            for k in ("from","to"))):
                continue
            key = r["cable"], r["from"]
            require(key not in result, f"Repeated wire {key}")
            result[key] = r["fromNet"], r["to"], r["toNet"]
        return result
    wires = usb_wiring()
    compare(mapping(wires), mapping(table), "USB harness")
    expected_usb = {tuple(r["from"].split(".")[1:]): r["fromNet"] for r in wires}
    compare(expected_usb, check_terminal_export(MAIN.parent / "USB", {"J2","J4","J6"}),
            "USB cable endpoints")


def check_filtered_supplies(intent, parts, pins):
    flags = {f"F{i:02}_VDN": f"U{103 + i * 10}" for i in range(1, 13)}
    filtered = {"FX_1V8_CLK": ("Y5", "4"), "FX_1V2_PLL": ("U96", "A7"),
                "FX_1V2_RX": ("U96", "A2"), "FX_1V2_TX": ("U96", "B5")}
    require(intent.get("powerFlags") == flags | {n: key[0] for n, key in filtered.items()},
            "Review MAIN supply assertions")
    for rail, key in filtered.items():
        require(rail in intent["power_nets"] and pins[key] == rail, f"Check filtered supply {rail}")
    for rail, owner in flags.items():
        require(parts[owner][0] == "PGA2500IDBR" and pins[owner, "14"] == rail,
                f"Incorrect {owner} negative supply")
        local = [p for p in intent["components"] if rail in p["between"] and not p.get("dnp")]
        for kind, value, peer in (("R", "10R", "AVN5"), ("C", "100n", "GND")):
            require(sum(p["kind"] == kind and p["value"] == value and peer in p["between"]
                        for p in local) == 1, f"Check {rail} {value} connection to {peer}")


def carrier(source):
    data = json.loads(source.read_text(encoding="utf-8-sig"))
    require((data["name"], data["revision"]) == ("BETTY-MAIN", "C3"), "Expected MAIN C3")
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
    check_filtered_supplies(data["intent"], parts, pins)
    ownership = rows("ownership.csv")
    owners = {p["reference"] for p in ownership if p["board"] == "MAIN"}
    require(set(parts) == owners | set(SOCKETS), "Wrong MAIN partition")
    require(parts["R704"][0] == "RC0603FR-07100KL" and not parts["R704"][2]
            and {p:v for (r,p),v in pins.items() if r=="R704"} == {"1":"LEVEL_ADC","2":"GND"},
            "LEVEL needs a populated 100k pull-down at the ADC")
    check_retained(pins, ownership)
    check_boot(parts, pins)
    check_fx3_power(parts, pins)
    check_attach(parts, pins)
    check_pd_boot(parts, pins, *(json.loads((HERE.parent / "power" / name).read_bytes())
                                 for name in ("u85-policy.json", "u104-policy.json")))
    check_host(parts, pins)
    check_supervisor_bus(parts, pins)
    check_usb_analog(parts, pins)
    check_mux(parts, pins)
    check_fx3_bypass(data["intent"]["components"], pins, rows("../source/bypass.csv"))
    held = {r for r, fields in parts.items() if fields[2]}
    require({"U86", "D14"} <= held, "Power hold changed")
    require(FX3_REF in parts and parts[FX3_REF][0] == "CYUSB3014-BZXI", "Missing FX3")
    require(parts.get("R600")==("RC0603FR-0710KL","Resistor_SMD:R_0603_1608Metric",False),
            "Require fitted FX_ONLINE bias")
    require(parts["J115"][0] == "436500315", "Verify the separate W15 housing")
    compare({(FX3_REF,p["ball"]):p["net"] or None for p in rows("fx3-package.csv")},
            {k:n for k,n in pins.items() if k[0]==FX3_REF}, "FX3 ball assignments")
    for j in SOCKETS:
        require(parts[j][:2] == ("SEAF-50-05.0-L-06-2-A-K-TR", "BETTY:SEAF_50_05_0_06_A"), j)
    compare(cable_targets(), {k:n for k,n in pins.items() if k[0] in ("J108","J113","J115")},
            "W08/W13/W15")
    return parts, pins


def mate(main, core):
    require(main.get(("R600","1"))=="FX_ONLINE" and main.get(("R600","2"))=="GND",
            "FX_ONLINE requires a default-low bias")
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
        if role in ("active", "FX3", "rail", "return"):
            shared.add(net)
            for group, end in zip(groups, ("main_endpoint", "core_endpoint")):
                require(group[net], f"Empty {end} for {net}")
                if role in ("active","FX3"):
                    target = p[end]
                    require(group[net] == set(target.split()), f"Incorrect {end} on {net}")
            landing = net
        elif role == "reserve":
            require(net == "NC", key)
            landing = None
        else:
            require(groups[1][net] == {p["core_endpoint"]}, f"Wrong spare pad for {net}")
            landing = None
        require(main[key] == landing, f"MAIN {key} expected {landing}")
        require(core[peer, site] == (None if role == "reserve" else net), f"CORE {peer}.{site}")
    require(roles == dict(active=108, FX3=21, rail=32, reserve=28, GPIO_1V8=163,
                          MCU_GPIO_REVIEW=90, **{"return": 158}), roles)
    require(shared == groups[0].keys() & groups[1].keys() and len(shared) == 134, "Missing crossing")
    require(contacts == {key for key in main if key[0] in SOCKETS}, "Unclassified contact")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=HERE.parent / "source/BETTY-MAIN.json")
    parser.add_argument("--main", type=Path, default=MAIN)
    parser.add_argument("--core", type=Path, default=CORE)
    parser.add_argument("--intent-only", action="store_true")
    parser.add_argument("--harness", type=Path, help="Check the system wiring against both ports")
    args = parser.parse_args()
    main_parts, main_pins = carrier(args.source)
    core_parts, core_pins = expected(args.core / "source.json")
    mate(main_pins, core_pins)
    wiring = list(system_wires(args.source.with_name("BETTY.json")))
    check_usb_harness(wiring)
    if args.harness:
        fields = ("cable", "from", "fromNet", "to", "toNet")
        def contacts(records):
            return Counter(tuple(row[key] for key in fields) for row in records)
        require(contacts(wiring) == contacts(rows(args.harness.resolve())),
                "Exported harness differs from the system manifest")
    print(f"Checked {len(wiring)} contacts including W08 shield, W13 and W15.")
    print("Matched 600 sites, 134 shared nets, 253 spare GPIOs and 28 reserved positions in source.")
    if not args.intent_only:
        check_xml(args.core / "netlist.xml", core_parts, core_pins)
        check_xml(args.main / "netlist.xml", main_parts, main_pins)
