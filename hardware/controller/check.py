# SPDX-License-Identifier: MIT
"""Audit both C2 KiCad exports, expansion sites and firmware pin assignments."""
import argparse
import csv
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from carrier import carrier, mate, MAIN
from landings import check as check_landings
from netlist import HERE, CORE, check_xml, expected, require

HW = HERE.parent


def load(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def check_pin_sources(balls, fpga_package=None, mcu_package=None):
    """Separate package functions, configured signals and unused breakouts."""
    root = HW.parent
    u1, u2 = ({row[1]:row for row in balls if row[0]==part} for part in ('U1','U2'))
    assert (len(u1),len(u2))==(484,225)
    xdc = root/'fpga/constraints/vivado'
    pads = {}
    for file, expected in [('c1-pins.xdc',95), ('pcie.xdc',7)]:
        lines = [line for line in (xdc/file).read_text().splitlines()
                 if line.startswith('set_property') and 'PACKAGE_PIN' in line]
        assert len(lines)==expected, file
        for line in lines:
            ball, signal = re.search(r'PACKAGE_PIN (\w+).*?get_ports \{?(\w+)',line).groups()
            assert ball not in pads and signal not in pads.values(), line
            assert u1[ball][3]==signal and u1[ball][4] in ('local','interface'), line
            pads[ball] = signal
    ios = {k:v[2] for k,v in u1.items() if v[2].startswith('IO_')}
    assert len(ios)==285 and len(ios.keys() & pads.keys())==96
    assert {u1[k][3] for k in ios if k not in pads and u1[k][4]!='GPIO_1V8'} == {
        'CFG_DQ0','CFG_DQ1','CFG_DQ2','CFG_DQ3','CFG_CS_N','PUDC_B'}
    assert {pads[k] for k in pads.keys()-ios.keys()} == {
        'PCIE_'+pair+'_'+polarity for pair in ('REF','TX','RX') for polarity in 'PN'}

    def pin(name):
        # CubeMX includes alternate oscillator and debug aliases in pad names.
        return re.split(r'[-(]',name)[0] if re.match(r'^P[A-Z]\d+',name) else name

    stm = root/'firmware/stm32'
    ioc = dict(l.split('=',1) for l in (stm/'BETTY/BETTY.ioc').read_text(
        encoding='utf-8-sig').splitlines() if '=' in l and not l.startswith('#'))
    assert ioc['Mcu.CPN']=='STM32H7S3L8H6'
    assigned = {pin(v):v for k,v in ioc.items()
                if re.fullmatch(r'Mcu.Pin\d+',k) and not v.startswith('VP_')}
    evidence = [r for r in load(stm/'pins/pin-evidence.csv') if r['device']=='U2']
    assert len(assigned)==len(evidence)==60 and len({r['contact'] for r in evidence})==60
    assert assigned.keys()=={r['pad'] for r in evidence}
    for r in evidence:
        row = u2[r['contact']]
        base = assigned[r['pad']]
        assert (pin(row[2]),row[3])==(r['pad'],r['net']), r
        assert ioc[base+'.Signal']==r['function_or_peer'], r
        label = re.sub(r'_SAI[12]$', '', ioc[base+'.GPIO_Label'])
        assert row[3] in (label, 'MCU_'+label), r
    for row in u2.values():
        if row[4]=='MCU_GPIO_REVIEW':
            assert pin(row[2]) not in assigned and row[5], row
    print('Matched 102 Vivado constraints and 60 CubeMX assignments. Six additional FPGA boot pins stay local.')

    if fpga_package:
        model = ET.parse(fpga_package).getroot()
        assert model.get('type')=='xc7a200tfbg484'
        physical = {p.get('PADName'):p.get('IOType') for p in model.iter('PadInfo')
                    if p.get('PADType')=='pin'}
        assert physical==ios, 'FPGA package I/O differs from U1'
        print('Matched all 285 SelectIO names against the local FPGA package XML.')
    if mcu_package:
        model = ET.parse(mcu_package).getroot()
        assert model.get('RefName')=='STM32H7S3L8Hx'
        physical = {p.get('Position'):pin(p.get('Name')) for p in model.findall('./{*}Pin')}
        assert physical=={k:pin(v[2]) for k,v in u2.items()}, 'CubeMX package differs from U2'
        print('Matched all 225 STM32 package positions against the local CubeMX XML.')


def report(options):
    require(__debug__, "Run without -O so all pin assertions are enabled")
    ball_table = load(HERE/'balls.csv')
    contacts = load(HERE/'contacts.csv')
    groups = load(HERE/'ownership.csv')
    owners = {p["reference"]:p["board"] for p in groups}
    require(len(owners) == len(groups) == 1618, "Missing or duplicate part ownership")
    for row in groups:
        support = row["support"]
        if support:
            require(owners[support] == row["board"], f"Remote support {row['reference']}")
    for cap in load(HW/'source/bypass.csv'):
        require(owners[cap["capacitor"]] == owners[cap["proposed_pin"].split('.')[0]],
                f"Remote bypass {cap['capacitor']}")
    for row in ball_table:
        # Pins with individual breakout IDs have a specific endpoint on
        # the other board, while the power nets have multiple contacts.
        if row["route"] in ("local", "rail", "special_no_connect"):
            require(not row["main_contacts"], row)
            continue
        sites = [p for p in contacts if p["signal"] == row["signal"]]
        require(len(sites) == 1, row)
        site, = sites
        require(row["main_contacts"] == site["MAIN"] + "." + site["site"], row)
        require(row["part"] + "." + row["ball"] in site["core_endpoint"].split(), row)
    check_pin_sources([[r[k] for k in ("part", "ball", "function", "signal", "route", "main_contacts")]
                       for r in ball_table], options.fpga_package, options.mcu_package)
    check_landings(contacts)
    core_parts, core_pins = expected(options.core / "source.json")
    main_parts, main_pins = carrier(options.source)
    mate(main_pins, core_pins)
    check_xml(options.core / "netlist.xml", core_parts, core_pins)
    check_xml(options.main / "netlist.xml", main_parts, main_pins)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fpga-package", type=Path)
    parser.add_argument("--mcu-package", type=Path)
    parser.add_argument("--source", type=Path, default=HW / "source/BETTY-MAIN.json")
    parser.add_argument("--main", type=Path, default=MAIN)
    parser.add_argument("--core", type=Path, default=CORE)
    report(parser.parse_args())
