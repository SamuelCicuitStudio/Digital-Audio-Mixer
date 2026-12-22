# SPDX-License-Identifier: MIT
"""C1 pin audit independent of the earlier parallel prototype."""
import argparse
import csv
import re
import xml.etree.ElementTree as ET
from pathlib import Path

root = Path(__file__).resolve().parents[1]
pins = root / "contracts/physical-pins.csv"
xdc = root / "constraints/vivado/c1-pins.xdc"
top = root / "projects/vivado/betty_c1_pins.v"


def check(xml, io):
    with pins.open(encoding="utf8") as stream:
        rows = list(csv.DictReader(stream))
    assert len({p["ball"] for p in rows}) == len(rows) == 285
    netlist = ET.parse(xml)
    by_pin = {(node.get("ref"), node.get("pin")): net.get("name").split("/")[-1]
              for net in netlist.iter("net") for node in net.findall("node")}
    used = {}
    boot = set()
    for p in rows:
        name = p["net"]
        actual = by_pin.get(("U1", p["ball"]), "")
        if name == "NC":
            assert p["role"] == "hold" and (not actual or actual.startswith("unconnected-")), (p, actual)
            continue
        assert actual == name and p["VCCO"] == "1.8", (p, actual)
        if p["role"] == "configuration only":
            boot.add(name)
            continue
        assert name not in used, name
        used[name] = p
    assert boot == {"CFG_CS_N", "PUDC_B", "CFG_DQ0", "CFG_DQ1", "CFG_DQ2", "CFG_DQ3"}
    assert len(used)==96 and used["PCIE_PERST_N"]["ball"]=="A13"
    assert sum(row["net"]=="NC" for row in rows)==183
    with (root/"contracts/gtp.csv").open(encoding="utf8") as stream:
        gtp={p["net"]:p for p in csv.DictReader(stream)}
    # XC7A200T FBG484. Check polarity, channel and clock site against
    # Vivado even if the netlist, CSV and XDC have all changed together.
    sites = {
        "PCIE_REF_P": ("F6", "MGTREFCLK0P_216", "in"),
        "PCIE_REF_N": ("E6", "MGTREFCLK0N_216", "in"),
        "PCIE_TX_P": ("D7", "MGTPTXP3_216", "out"),
        "PCIE_TX_N": ("C7", "MGTPTXN3_216", "out"),
        "PCIE_RX_P": ("D9", "MGTPRXP3_216", "in"),
        "PCIE_RX_N": ("C9", "MGTPRXN3_216", "in"),
    }
    assert set(gtp) == set(sites)
    for name, (ball, _, direction) in sites.items():
        assert (gtp[name]["ball"], gtp[name]["FPGA"]) == (ball, direction), name
    assert all(by_pin["U1",p["ball"]]==n for n,p in gtp.items())
    extra={**gtp,"PCIE_PERST_N":used["PCIE_PERST_N"]}
    native_xdc=xdc.with_name("pcie.xdc").read_text(encoding="utf8")
    mapping=re.findall(r"PACKAGE_PIN (\w+)(?: IOSTANDARD LVCMOS18})? \[get_ports (PCIE_\w+)\]",native_xdc)
    assert len(mapping)==7 and {n:ball for ball,n in mapping}=={n:p["ball"] for n,p in extra.items()}
    assert "A13 IOSTANDARD LVCMOS18" in native_xdc
    pulls = [ref for (ref,pin),name in by_pin.items()
             if name=="PUDC_B" and ref.startswith("R") and pin=="1"]
    assert len(pulls)==1 and by_pin[pulls[0],"2"]=="1V8", "Review U22 configuration pull"
    pull = netlist.findtext(f"./components/comp[@ref='{pulls[0]}']/value")
    tolerance = netlist.findtext(f"./components/comp[@ref='{pulls[0]}']/fields/field[@name='Tolerance']")
    # UG475 p.22 allows at most 1 kOhm. 910R at +1% reaches 919.1 Ohm.
    assert (pull,tolerance)==("910R","1%"), (pulls[0],pull,tolerance,"Check AMD UG475 PUDC_B strap")
    if io:
        seen = set()
        for line in io.read_text(encoding="utf8").splitlines():
            fields = [v.strip() for v in line.split("|")]
            if len(fields)>=6 and fields[2] in gtp:
                ball, site, direction = sites[fields[2]]
                assert (fields[1], fields[4]) == (ball, site), fields
                assert fields[5] == {"in":"INPUT", "out":"OUTPUT"}[direction], fields
                assert "FIXED" in fields and fields[2] not in seen, fields
                seen.add(fields[2])
                continue
            if len(fields) < 8 or fields[2] not in used:
                continue
            ball, name, _, function, direction, standard, bank = fields[1:8]
            p = used[name]
            assert name not in seen and (ball,bank)==(p["ball"],p["bank"]), fields
            assert direction=={"in":"INPUT","out":"OUTPUT","io":"BIDIR"}[p["FPGA"]], fields
            assert standard=="LVCMOS18" and "FIXED" in fields, fields
            seen.add(name)
        assert seen==set(used)|set(gtp), (set(used)|set(gtp))-seen
        print("PASS 96 LVCMOS18 and 6 dedicated PCIe package pins")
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
    prefix,base=decl.split("`endif",1)
    assert base.split()==rtl.split()
    assert prefix.strip().startswith("`ifdef BETTY_PCIE")
    rtl=prefix.split("BETTY_PCIE",1)[1]+base
    ports = {}
    for item in rtl.split(","):
        tokens = item.split()
        if len(tokens) == 3:
            kind, wire, name = tokens
            assert wire == "wire"
        else:
            name, = tokens
        assert name not in ports
        ports[name] = {"input":"in","output":"out","inout":"io"}[kind]
    assert ports == {name:p["FPGA"] for name,p in {**used,**gtp}.items()}, "C1 RTL ports or directions differ"
    lines = ["# Generated by fpga/audit/c1.py --write. Package check only.",
             "set_property CFGBVS GND [current_design]",
             "set_property CONFIG_VOLTAGE 1.8 [current_design]"]
    for name,p in sorted(used.items()):
        if name in extra:  # pcie.xdc owns the reset and all six dedicated pins.
            continue
        lines.append("set_property -dict {PACKAGE_PIN %s IOSTANDARD LVCMOS18} [get_ports {%s}]" %
                     (p["ball"], name))
    lines.append("create_clock -period 8.000 -name core [get_ports CORE_CLK]")
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Pin verification requires Python assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--xml",type=Path,default=root.parent/"hardware/studio/MAIN/netlist.xml")
    parser.add_argument("--io",type=Path,help="Vivado report_io output after routing")
    args=parser.parse_args()
    out = check(args.xml,args.io)
    if args.write:
        xdc.write_text(out, encoding="utf8", newline="\n")
    assert xdc.read_text(encoding="utf8") == out, "Stale C1 XDC"
    print("PASS U1, 96 LVCMOS18, 6 dedicated GTP, 6 configuration pads, 183 holds, 11 translated channels")
