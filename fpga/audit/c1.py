# SPDX-License-Identifier: MIT
"""Check the live RTL package against CORE and the C3 carrier."""
import argparse
import csv
import re
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path(__file__).resolve().parents[1]
pins = root / "contracts/physical-pins.csv"
xdc = root / "constraints/vivado/c1-pins.xdc"
top = root / "projects/vivado/betty_c1_pins.v"
hw = root.parent / "hardware"


def check_carrier(by_pin, core_only):
    with (hw / "controller/contacts.csv").open(encoding="utf-8-sig") as stream:
        contacts = list(csv.DictReader(stream))
    main = ET.Element("empty") if core_only else ET.parse(hw / "studio/MAIN/netlist.xml")
    carrier = {(n.get("ref"),n.get("pin")):net.get("name").split("/")[-1]
               for net in main.iter("net") for n in net.findall("node")}
    expansion = {}
    assert len({(r["MAIN"], r["site"]) for r in contacts}) == len(contacts) == 600
    for row in contacts:
        a, b, pin, name = (row[k] for k in ("MAIN","CORE","site","signal"))
        assert (a,b) in {("J301","J401"),("J302","J402")}, row
        if row["role"] in ("GPIO_1V8", "FX3"):
            ref, ball = row["core_endpoint"].split(".")
            assert ref == "U1" and ball not in expansion
            if not core_only:
                if row["role"] == "FX3":
                    assert carrier[a,pin] == name, row
                else:
                    assert carrier[a,pin].startswith("unconnected-"), row
            assert {p for p,n in by_pin.items() if n==name} == {(ref,ball),(b,pin)}, row
            expansion[ball] = name
        elif row["role"] == "active":
            assert by_pin[b,pin] == name, row
            if not core_only:
                assert carrier[a,pin] == name, row
        elif row["role"] == "reserve":
            assert by_pin[b,pin].startswith("unconnected-"), row
            if not core_only:
                assert carrier[a,pin].startswith("unconnected-"), row
    assert len(expansion) == len(set(expansion.values())) == 184
    return expansion


def check(xml, io, *, core_only=False):
    with pins.open(encoding="utf8") as stream:
        rows = list(csv.DictReader(stream))
    assert len({p["ball"] for p in rows}) == len(rows) == 285
    netlist = ET.parse(xml)
    by_pin = {(node.get("ref"), node.get("pin")): net.get("name").split("/")[-1]
              for net in netlist.iter("net") for node in net.findall("node")}
    expansion = check_carrier(by_pin, core_only)
    used = {}
    boot = set()
    for p in rows:
        name = p["net"]
        actual = by_pin.get(("U1", p["ball"]), "")
        if name == "NC":
            assert p["role"] == "hold" and actual == expansion[p["ball"]], (p,actual)
            continue
        assert actual == name and p["VCCO"] == "1.8", (p, actual)
        if p["role"] == "configuration only":
            boot.add(name)
            continue
        if p["role"] == "FX3":
            assert expansion[p["ball"]] == name
            continue
        assert name not in used, name
        used[name] = p
    assert boot == {"CFG_CS_N", "PUDC_B", "CFG_DQ0", "CFG_DQ1", "CFG_DQ2", "CFG_DQ3"}
    assert len(used)==95 and expansion["A13"]=="J401_SPARE_A13"
    assert sum(row["net"]=="NC" for row in rows)==163
    pulls = [ref for (ref,pin),name in by_pin.items()
             if name=="PUDC_B" and ref.startswith("R") and pin=="1"]
    assert len(pulls)==1 and by_pin[pulls[0],"2"]=="1V8", "Review U22 configuration pull"
    pull = netlist.findtext(f"./components/comp[@ref='{pulls[0]}']/value")
    tolerance = netlist.findtext(f"./components/comp[@ref='{pulls[0]}']/fields/field[@name='Tolerance']")
    # UG475 p.22 allows at most 1 kOhm. 910R at +1% reaches 919.1 Ohm.
    assert (pull,tolerance)==("910R","1%"), (pulls[0],pull,tolerance,"Check AMD UG475 PUDC_B strap")
    # GPIF is constrained separately from the package diagnostic top.
    with (root/"contracts/fx3.csv").open(encoding="utf8") as stream:
        fx_rows = list(csv.DictReader(stream))
    directions = {"to_fpga":"in","to_fx3":"out","bidirectional":"io"}
    fx = {r["signal"]: {"ball":r["fpga_ball"], "bank":"35",
                        "FPGA":directions[r["direction"]]} for r in fx_rows}
    balls = {p["ball"] for p in fx.values()}
    assert len(fx_rows)==len(fx)==len(balls)==21 and balls <= expansion.keys()
    assert fx == {r["net"]:{k:r[k] for k in ("ball","bank","FPGA")} for r in rows if r["role"]=="FX3"}
    assert not fx.keys() & used.keys()
    fx_xdc = xdc.with_name("fx3.xdc").read_text(encoding="utf8")
    assigned = re.findall(r"PACKAGE_PIN (\w+) IOSTANDARD LVCMOS18\} \[get_ports \{(FX_[^}]+)\}",fx_xdc)
    assert len(assigned)==21 and dict(assigned)=={p["ball"]:n for n,p in fx.items()}
    standard_pins = {**used, **fx}
    if io:
        seen = set()
        for line in io.read_text(encoding="utf8").splitlines():
            fields = [v.strip() for v in line.split("|")]
            if len(fields) < 8 or fields[2] not in standard_pins:
                continue
            ball, name, _, function, direction, standard, bank = fields[1:8]
            p = standard_pins[name]
            assert name not in seen and (ball,bank)==(p["ball"],p["bank"]), fields
            assert direction=={"in":"INPUT","out":"OUTPUT","io":"BIDIR"}[p["FPGA"]], fields
            assert standard=="LVCMOS18" and "FIXED" in fields, fields
            seen.add(name)
        expected = set(standard_pins)
        assert seen==expected, expected-seen
        print("PASS Vivado 116 LVCMOS18 including 21 FX3 pins")
    # Do not infer signal direction from the FPGA's generic bidirectional symbol.
    for ref, channels in (("U10",4),("U11",4),("U12",3)):
        for i in range(1,channels+1):
            a = by_pin[ref,str(i+2)]
            b = by_pin[ref,str(15-i)]
            control = by_pin[ref,str((1,2,7,8)[i-1])]
            assert a == "MCU_"+b and control in ("3V3","GND"), (ref,i,a,b,control)
            assert used[b]["FPGA"] == ("in" if control=="3V3" else "out"), (ref,i,b)
    # BCLK and FS also feed two slave SAI blocks on the MCU. U15 is
    # upstream of the returning data path through U10, not a new FPGA pin.
    for ch,signal in enumerate(("USB_BCLK","USB_FS"),1):
        assert by_pin["U15",str(ch+2)] == "MCU_" + signal
        assert by_pin["U15",str(15-ch)] == signal
        assert by_pin["U15",str(ch)] == "GND"
    for ref in ("U10", "U15", "U43"):
        assert by_pin[ref, "15"] == "1V8" and by_pin[ref, "16"] == "3V3"
    assert by_pin["U40", "14"] == "ADC_BCLK" and by_pin["U40", "17"] == "USB_BCLK"
    assert by_pin["U43", "14"] == "ADC_FS" and by_pin["U43", "13"] == "USB_FS"
    rtl = top.read_text(encoding="utf8").split("module betty_c1_pins(",1)[1].split(");",1)[0]
    live = top.with_name("betty_c1_live.v").read_text(encoding="utf8")
    decl=live.split("module betty_c1_live(",1)[1].split(");",1)[0]
    gpif,base=decl.split("`endif")
    assert gpif.strip().startswith("`ifdef BETTY_FX3")
    assert base.split()==rtl.split()
    rtl=gpif.split("BETTY_FX3",1)[1]+base
    ports = {}
    for item in rtl.split(","):
        tokens = item.split()
        if len(tokens) == 4:
            kind, wire, width, name = tokens
            assert (kind,wire,width,name)==("inout","wire","[15:0]","FX_DQ")
            for bit in range(16):
                key = f"{name}[{bit}]"
                assert key not in ports
                ports[key] = "io"
            continue
        if len(tokens) == 3:
            kind, wire, name = tokens
            assert wire == "wire"
        else:
            name, = tokens
        assert name not in ports
        ports[name] = {"input":"in","output":"out","inout":"io"}[kind]
    assert ports == {name:p["FPGA"] for name,p in standard_pins.items()}, "C1 RTL ports or directions differ"
    lines = ["# Generated by fpga/audit/c1.py --write. Package check only.",
             "set_property CFGBVS GND [current_design]",
             "set_property CONFIG_VOLTAGE 1.8 [current_design]"]
    for name,p in sorted(used.items()):
        lines.append("set_property -dict {PACKAGE_PIN %s IOSTANDARD LVCMOS18} [get_ports {%s}]" %
                     (p["ball"], name))
    lines.append("create_clock -period 8.000 -name core [get_ports CORE_CLK]")
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Pin verification requires Python assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--xml",type=Path,default=hw/"studio/CORE/netlist.xml")
    parser.add_argument("--io",type=Path,help="Vivado report_io output after routing")
    parser.add_argument("--core-only", action="store_true", help="Exclude the MAIN netlist during CORE review")
    args=parser.parse_args()
    out = check(args.xml,args.io,core_only=args.core_only)
    if args.write:
        xdc.write_text(out, encoding="utf8", newline="\n")
    assert xdc.read_text(encoding="utf8") == out, "Stale C1 XDC"
    print("PASS CORE only" if args.core_only else "PASS CORE and MAIN",
          "95 base + 21 FX3, 6 configuration pads, 163 spare breakouts, 11 translated channels")
