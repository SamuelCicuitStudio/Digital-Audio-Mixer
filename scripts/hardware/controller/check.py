# SPDX-License-Identifier: MIT
"""Audit both C3 KiCad exports, expansion sites and firmware pin assignments."""
import argparse
import csv
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from carrier import carrier, mate, MAIN, FX3_REF, check_usb_harness
from landings import check as check_landings
from netlist import HERE, CORE, check_xml, check_terminal_export, expected, require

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
    for file, expected in [('c1-pins.xdc',95), ('fx3.xdc',21)]:
        lines = [line for line in (xdc/file).read_text().splitlines()
                 if line.startswith('set_property') and 'PACKAGE_PIN' in line]
        assert len(lines)==expected, file
        for line in lines:
            ball, signal = re.search(r'PACKAGE_PIN (\w+).*?get_ports \{?(\w+(?:\[\d+\])?)',line).groups()
            assert ball not in pads and signal not in pads.values(), line
            assert u1[ball][3]==signal and u1[ball][4] in ('local','interface'), line
            pads[ball] = signal
    ios = {k:v[2] for k,v in u1.items() if v[2].startswith('IO_')}
    assert len(ios)==285 and len(ios.keys() & pads.keys())==116
    assert {u1[k][3] for k in ios if k not in pads and u1[k][4]!='GPIO_1V8'} == {
        'CFG_DQ0','CFG_DQ1','CFG_DQ2','CFG_DQ3','CFG_CS_N','PUDC_B'}
    assert pads.keys() <= ios.keys()
    for row in u1.values():
        if row[2].startswith('MGT'):
            grounded = row[2].startswith(('MGTAV', 'MGTRREF', 'MGTPRX'))
            assert row[3] == ('GND' if grounded else '') and not row[5], row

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
    assert len(assigned)==len(evidence)==62 and len({r['contact'] for r in evidence})==62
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
    print('Matched 116 Vivado constraints and 62 CubeMX assignments. Six additional FPGA boot pins stay local.')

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


def check_vivado_io(path, ball_table):
    """Check all package functions, including non-SelectIO and unused pads."""
    names = {r["ball"]: r["function"] for r in ball_table if r["part"] == "U1"}
    ports = {r["ball"]: r for r in load(HW.parent / "fpga/contracts/physical-pins.csv")
             if r["role"] not in ("hold", "configuration only")}
    require(len(names) == 484 and len(ports) == 116, "Incomplete U1 pin contract")
    seen = set()
    for line in path.read_text(encoding="utf8").splitlines():
        columns = [field.strip() for field in line.split("|")]
        if len(columns) < 8 or columns[1] not in names:
            continue
        ball, signal, _, function, direction, standard, bank = columns[1:8]
        require(ball not in seen and function == names[ball], (ball, function, names[ball]))
        seen.add(ball)
        if ball in ports:
            pin = ports[ball]
            expected_dir = {"in":"INPUT", "out":"OUTPUT", "io":"BIDIR"}[pin["FPGA"]]
            require((signal, direction, standard, bank) == (pin["net"], expected_dir, "LVCMOS18", pin["bank"])
                    and "FIXED" in columns, (ball, signal, pin))
        else:
            require(not signal, f"Unexpected assignment {ball} to {signal}")
    require(seen == names.keys(), f"Missing Vivado package positions {sorted(names.keys()-seen)}")
    print("Matched 484 Vivado package functions and 116 fixed I/O assignments.")


def check_fx3_package(bus, tail):
    """Check the C3 package proposal separately from the saved front schematic."""
    rows = load(HERE/'fx3-package.csv')
    pins = {r['ball']: r for r in rows}
    require(len(rows)==121 and set(pins)=={f'{r}{c}' for r in 'ABCDEFGHJKL'
                                         for c in range(1,12)}, 'FX3 121-ball package')
    require({r['pin'] for r in rows if 'GPIO[' in r['pin']} ==
            {('I2C_' if i>=58 else '') + f'GPIO[{i}]' for i in range(60)}, 'FX3 GPIO map')
    require({r['ball'] for r in rows if r['group']=='GPIF'} ==
            {p['fx3_ball'] for p in bus}, 'Unexpected GPIF function')
    for p in bus:
        r = pins[p['fx3_ball']]
        require((r['pin'],r['net'],r['termination']) ==
                ('GPIO['+p['fx3_gpio']+']',p['signal'],p['main']), r)
    for net, balls in {
        '1V2_FX':'B10 C3 E9 F11 H1 J11 L5 L7',
        'FX_1V2_RX':'A2','FX_1V2_TX':'B5','FX_1V2_PLL':'A7','FX_1V8_CLK':'B6',
        '1V8':'B1 C11 E3 F1 H11 L9', '5V':'E10', 'FX_VBUS_SENSE':'E11',
        'GND':'A1 A8 B2 B4 B7 B8 B9 D8 E2 G1 G11 K3 K4 L1 L2 L3 L6 L11',
        'FX_RX_N':'A3', 'FX_RX_P':'A4', 'FX_TX_P':'A5', 'FX_TX_N':'A6',
        'FX_SPI_SCK':'D4','FX_SPI_CS_N':'C1','FX_SPI_MISO':'C2','FX_SPI_MOSI':'D5',
        'FX_CLK19':'D7','FX_FSLC2':'E6','FX_RESET_N':'C5','PC_DP':'A9','PC_DM':'A10'
    }.items():
        require({r['ball'] for r in rows if r['net']==net}==set(balls.split()), net)
    require([pins[b]['termination'] for b in ('L4','H4','G4')]==
            ['10K_to_GND','float_boot','10K_to_1V8'], 'Expected SPI boot 0F1')
    require(all(r['net'] not in ('VBUS','HOST_5V') for r in rows), 'Unsafe FX3 supply assignment')
    bypass=load(HERE/'fx3-bypass.csv')
    require(len(bypass)==19 and {r['ball'] for r in bypass}==
            {b for b,p in pins.items() if p['termination']=='bypass'} | {'E11'},
            'Missing or repeated FX3 bypass pin')
    for r in bypass:
        ball=r['ball']
        require((r['domain'],r['local_net'])==(pins[ball]['pin'],pins[ball]['net']), r)
        feed='FX_VBUS_SENSE' if ball=='E11' else '1V8' if r['domain'].startswith(('VIO','CV')) else '1V2_FX'
        require(r['feed']==feed, r)
        per_pin='10n' if ball in ('C3','E9') else '10n 100n' if ball in (
            'B10','J11','B6','F1','E3','B1','C11') else '100n'
        require(r['per_pin']==per_pin and r['group_once']==
                {'B10':'22u','A7':'2.2u','A2':'22u','B5':'22u','H11':'10n'}.get(ball,''),r)
    check_terminal_export(HW/'studio/USB', {'J1','J2','J4','J5','J6'})
    pads = {}
    for net in ET.parse(HW/'studio/USB/netlist.xml').findall('./nets/net'):
        for node in net.findall('node'):
            key=node.get('ref')+'.'+node.get('pin')
            require(key not in pads,key)
            pads[key]=net.get('name').lstrip('/')
    require(len(tail)==30 and {int(r['MAIN J108']) for r in tail}==set(range(1,31)),
            'W08 contact coverage')
    signals = 'GND HOST_DM HOST_DP GND CC1 CC2 GND CHASSIS GND SS_TX1_P SS_TX1_N GND ' \
              'SS_RX1_P SS_RX1_N GND SS_TX2_P SS_TX2_N GND SS_RX2_P SS_RX2_N GND ' \
              'PC_DM PC_DP GND HOST_CC1 HOST_CC2 GND GND GND GND'
    for r in tail:
        main,front=int(r['MAIN J108']),int(r['USB J2'])
        require(main+front==31 and r['net']==signals.split()[main-1]==pads[f'J2.{front}'], r)
    for socket,feed,power,usb,cc in [('J5','J4','VBUS','PC',''),('J1','J6','HOST_5V','HOST','HOST_')]:
        require((pads[feed+'.1'],pads[feed+'.2'])==(power,'GND'), feed)
        for side,index in [('A',1),('B',2)]:
            for pad,name in [(1,'GND'),(4,power),(5,cc+'CC'+str(index)),(6,usb+'_DP'),
                             (7,usb+'_DM'),(9,power),(12,'GND')]:
                require(pads[f'{socket}.{side}{pad}']==name,(socket,side,pad))
            for pad,name in [(2,f'SS_TX{index}_P'),(3,f'SS_TX{index}_N'),
                             (10,f'SS_RX{3-index}_N'),(11,f'SS_RX{3-index}_P')]:
                value=pads[f'{socket}.{side}{pad}']
                require(value==name if socket=='J5' else value.startswith('unconnected-'), value)
    print('Checked FX3 121-ball target, USB J1/J5 and all 30 W08 front contacts.')


def check_usb_contacts(contacts):
    """Check the two distinct USB paths against their independent contracts."""
    contracts = HW.parent / 'fpga/contracts'
    bus = load(contracts / 'fx3.csv')
    ports = [p for p in load(contracts / 'physical-pins.csv') if p['role'] == 'FX3']
    sites = [p for p in contacts if p['role'] == 'FX3']
    require(len(bus) == len(ports) == len(sites) == 21, 'Incomplete GPIF interface')
    lanes = {f'FX_DQ[{i}]': (str(i), f'DQ[{i}]', 'bidirectional') for i in range(16)}
    lanes.update(FX_PCLK=('16','PCLK','to_fpga'), FX_ONLINE=('17','CTL[0]','to_fpga'),
                 FX_READ=('18','CTL[1]','to_fpga'), FX_STROBE=('19','CTL[2]','to_fpga'),
                 FX_READY=('21','CTL[4]','to_fx3'))
    require({p['signal'] for p in bus} == lanes.keys() and
            len({p['fx3_ball'] for p in bus}) == len({p['fpga_ball'] for p in bus}) == 21,
            'Repeated GPIF pad or missing data/control line')
    for item in bus:
        net = item['signal']
        require(tuple(item[k] for k in ('fx3_gpio','fx3_function','direction')) == lanes[net], item)
        port, = [p for p in ports if p['net'] == net]
        site, = [p for p in sites if p['signal'] == net]
        direction = {'bidirectional':'io','to_fpga':'in','to_fx3':'out'}[item['direction']]
        require((port['ball'],port['FPGA'],port['peer'],port['VCCO']) ==
                (item['fpga_ball'],direction,item['core'],'1.8'), port)
        require(site['core_endpoint'] == 'U1.' + item['fpga_ball'] and
                site['main_endpoint'] == FX3_REF + '.' + item['fx3_ball'] +
                (' R600.1' if net=='FX_ONLINE' else '') and
                site['CORE'] + '.' + site['site'] == item['core'] and
                site['MAIN'] + '.' + site['site'] == item['main'], site)
    tail = load(HW / 'studio/USB/W08.csv')
    check_fx3_package(bus, tail)
    for net, pad in [('HOST_DM','B9'), ('HOST_DP','A9')]:
        site, = [p for p in contacts if p['signal'] == net]
        cable, = [c for c in tail if c['net'] == net]
        require(site['role'] == 'active' and site['core_endpoint'] == 'U2.' + pad and
                site['main_endpoint'] == 'J108.' + cable['MAIN J108'] and
                int(cable['MAIN J108']) + int(cable['USB J2']) == 31, site)
    print('Matched 21 GPIF assignments and both STM32 HOST data contacts against C3 targets.')


def check_front_network(contacts, xml):
    """Trace the private MDIO bus and all RGMII pads to the saved MAIN export."""
    root = ET.parse(xml).getroot()
    nets, pads = {}, {}
    for net in root.findall('./nets/net'):
        name = net.get('name')
        nodes = {p.get('ref')+'.'+p.get('pin') for p in net.findall('node')}
        for node in nodes:
            require(node not in pads, f'Duplicate terminal {node}')
            pads[node] = name
        nets[name] = nodes
    values = {p.get('ref'):p.findtext('value') for p in root.findall('./components/comp')
              if p.find("./property[@name='dnp']") is None}
    require(values.get('U20') == 'DP83867IRRGZR', 'Unexpected front PHY')
    signals = {'MDC':16, 'MDIO':17, 'GTX_CLK':29, 'RX_CLK':32, 'TX_CTRL':37,
               'RX_CTRL':38, 'RESET_N':43, 'INT_N':44}
    for i in range(4):
        signals[f'RX_D{i}'] = 33+i
        signals[f'TX_D{i}'] = 28-i
    for signal, pin in signals.items():
        name = 'NET_'+signal
        site, = [s for s in contacts if s['signal']==name]
        endpoints = set(site['main_endpoint'].split()) | {site['MAIN']+'.'+site['site']}
        require(f'U20.{pin}' in endpoints and nets.get('/'+name)==endpoints,
                f'{name} mismatch on MAIN, expected {sorted(endpoints)}')
    for ref, signal, value, rail in [
        ('R609','RX_D0','10K','GND'), ('R610','RX_D2','10K','GND'),
        ('R603','RX_CTRL','4K75','1V8'), ('R604','RX_CTRL','2K','GND'),
        ('R248','MDIO','2K2','1V8'), ('R249','INT_N','2K2','1V8')]:
        require(values.get(ref)==value and pads.get(ref+'.1')=='/NET_'+signal
                and pads.get(ref+'.2')==rail, f'Check U20 bias network at {ref}')
    header = (HW.parent/'firmware/stm32/Drivers/DP83867/phy.h').read_text()
    require(re.search(r'^#define BETTY_NET_PHY_ADDRESS 0u$', header, re.M),
            'U20 pull-downs select address zero')
    print('Matched 16 NETWORK contacts to MAIN U20, six bias resistors and STM32 address zero.')


def report(options):
    require(__debug__, "Run without -O so all pin assertions are enabled")
    ball_table = load(HERE/'balls.csv')
    contacts = load(HERE/'contacts.csv')
    groups = load(HERE/'ownership.csv')
    owners = {p["reference"]:p["board"] for p in groups}
    require(len(owners) == len(groups), "Duplicate part ownership")
    # Connector pairs are tracked in contacts.csv separately from the split BOM.
    assigned = {}
    for board, path, connectors in (
        ("CORE", HW / "source/BETTY-CORE.json", {"J401", "J402"}),
        ("MAIN", options.source, {"J301", "J302"}),
    ):
        intent = json.loads(path.read_text(encoding="utf-8-sig"))["intent"]
        refs = [d["reference"] for d in intent["devices"]] + [c["ref"] for c in intent["components"]]
        require(len(refs) == len(set(refs)) and connectors.issubset(refs), f"Invalid {board} references")
        for ref in set(refs) - connectors:
            require(ref not in assigned, f"Duplicate board reference {ref}")
            assigned[ref] = board
    require(owners == assigned, f"Board ownership mismatch {sorted(owners.items() ^ assigned.items())[:8]}")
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
    check_usb_contacts(contacts)
    if options.front_network:
        check_front_network(contacts, options.main/'netlist.xml')
    if options.io:
        check_vivado_io(options.io, ball_table)
    if options.intent_only or options.core_only:
        parts, pins = expected(HW / "source/BETTY-CORE.json")
        if options.core_only:
            check_landings(contacts)
            check_xml(options.core / "netlist.xml", parts, pins)
            check_terminal_export(options.core, {"J401", "J402"})
            return
        print(f"CORE intent only: {len(parts)} components, {len(pins)} terminals, {len(contacts)} sites.")
        return
    check_landings(contacts)
    core_parts, core_pins = expected(options.core / "source.json")
    main_parts, main_pins = carrier(options.source)
    mate(main_pins, core_pins)
    check_xml(options.core / "netlist.xml", core_parts, core_pins)
    check_xml(options.main / "netlist.xml", main_parts, main_pins)
    check_terminal_export(options.core, {"J401", "J402"})
    check_terminal_export(options.main, {"J301", "J302", "J108", "J113", "J115"})
    check_usb_harness(load(options.harness))
    print("Checked all 35 USB cable connections against both KiCad exports.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--core-only", action="store_true",
                      help="Check CORE KiCad XML against current intent before MAIN migration")
    mode.add_argument("--intent-only", action="store_true",
                        help="Check CORE source against package, connector and firmware contracts before export")
    parser.add_argument("--io", type=Path, help="Vivado report_io for the live top")
    parser.add_argument("--front-network", action="store_true",
                        help="Check front PHY connections and straps against MAIN XML and STM32")
    parser.add_argument("--fpga-package", type=Path)
    parser.add_argument("--mcu-package", type=Path)
    parser.add_argument("--source", type=Path, default=HW / "source/BETTY-MAIN.json")
    parser.add_argument("--main", type=Path, default=MAIN)
    parser.add_argument("--harness", type=Path, default=HW / "studio/harness.csv")
    parser.add_argument("--core", type=Path, default=CORE)
    report(parser.parse_args())
