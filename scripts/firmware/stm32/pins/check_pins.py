# SPDX-License-Identifier: MIT
"""Match U2 and U3 in KiCad to the IOC, generated C, IDF pin assertions and optional CubeMX CSV."""
import argparse
import csv
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

root = (Path(__file__).resolve().parents[4] / "firmware")
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("cubemx", nargs="?", type=Path, help="CubeMX pin export CSV")
parser.add_argument("--main", type=Path, help="Check a candidate MAIN directory against published CORE")
parser.add_argument("--report", action="store_true", help="Refresh published pin evidence")
args = parser.parse_args()
if args.main and args.report:
    parser.error("Candidate exports cannot replace published pin evidence")
if not __debug__:
    raise SystemExit("Pin verification requires Python assertions")
ioc = root / "stm32/BETTY/BETTY.ioc"
settings = dict(row.split("=", 1) for row in ioc.read_text(encoding="utf-8-sig").splitlines()
                if "=" in row and not row.startswith("#"))
board = json.loads((root.parent / "hardware/source/BETTY-MAIN.json").read_text(encoding="utf8"))
core = json.loads((root.parent / "hardware/source/BETTY-CORE.json").read_text(encoding="utf8"))
u2, = [dev for dev in core["intent"]["devices"] if dev["reference"] == "U2"]
with (root.parent/"hardware/controller/balls.csv").open(encoding="utf-8-sig") as stream:
    spare = {r["ball"]:r for r in csv.DictReader(stream)
             if r["part"]=="U2" and r["route"]=="MCU_GPIO_REVIEW"}
assert len(spare)==90
assert settings["Mcu.CPN"] == u2["part"] == "STM32H7S3L8H6"
assert settings["ProjectManager.TargetToolchain"] == "CMake"
package = {p[0]:(p[1],p[2]) for p in
           (entry if isinstance(entry,list) else (entry["number"],entry["name"],entry.get("net"))
            for entry in u2["pins"])}
assert len(package)==len(u2["pins"])==225
expected = {ball:(gpio,net) for ball,(gpio,net) in package.items()
            if ball not in spare and net and re.match(r"^P[A-Z]\d+", gpio)}
pad = {settings[f"Mcu.Pin{i}"].split("(")[0]: settings[f"Mcu.Pin{i}"]
       for i in range(int(settings["Mcu.PinsNb"])) if not settings[f"Mcu.Pin{i}"].startswith("VP_")}
assert len(expected) == len(pad) == 62
gpio = {p for p in pad.values() if settings[p+".Signal"].startswith(("GPIO_","GPXTI"))}
assert len(gpio)==21 and set(settings["Appli.Pins"].split(","))==gpio
for p in gpio:
    assert settings[p+".ContextOwner"]==settings[p+".PinAttribute"]=="Appli",p
assert gpio.isdisjoint(settings.get("Boot.Pins","").split(","))
print("PASS all 21 discrete GPIOs assigned to Appli")
export = {}
if args.cubemx:
    with args.cubemx.open(encoding="utf-8-sig", newline="") as stream:
        export = {p["Position"]: p for p in csv.DictReader(stream) if p["Signal"]}
    assert set(export) == set(expected)
for ball, (gpio, net) in expected.items():
    key = pad[gpio.split("(")[0]]
    label, function = settings[key+".GPIO_Label"], settings[key+".Signal"]
    base = re.sub("_SAI[12]$", "", label)
    assert net in (base, "MCU_"+base), (ball, key, label, net)
    if function == "GPIO_Output" and label.endswith("_CS_N"):
        assert settings[key+".PinState"] == "GPIO_PIN_SET"
    if export:
        got = export[ball]
        assert (got["Name"], got["Label"]) == (key,label), got
        aliases = {("M1","ADCx_INP0"):"ADC1_INP0", ("M2","ADCx_INP1"):"ADC2_INP1",
                   ("E5","S_TIM4_CH1"):"TIM4_CH1", ("F3","GPXTI11"):"GPIO_EXTI11"}
        assert got["Signal"]==aliases.get((ball,function),function),got
for pin, fn in (("PB6","S_TIM4_CH1"),("PG11","GPXTI11"),("PA1","ADCx_INP1")):
    assert settings[pin+".Signal"]==fn and settings[pin+".PinAttribute"]=="Appli"
assert settings["PG11.GPIO_ModeDefaultEXTI"]=="GPIO_MODE_IT_FALLING"
assert settings["TIM4.Period"]=="2559" and settings["TIM4.Prescaler"]=="0"
src = ioc.parent / "Appli/Src"
assert (src/"adc.c").read_text().count("SamplingTime = ADC_SAMPLETIME_247CYCLES_5;")==2
assert "htim4.Init.Period = 2559;" in (src/"tim.c").read_text()
assert "HAL_GPIO_EXTI_IRQHandler(FAN_TACH_Pin)" in (src/"stm32h7rsxx_it.c").read_text()
assert expected["P15"]==("PB10","J402_STM71") and expected["N14"]==("PB11","J402_STM70")
assert settings["PB10.Signal"]=="I2C2_SCL" and settings["PB11.Signal"]=="I2C2_SDA"
assert settings["I2C2.OwnAddress1"]=="100" and "I2C2" in settings["Appli.IPs"].split(",")
assert "MX_I2C2_Init();" in (src/"main.c").read_text()
assert "hi2c2.Init.OwnAddress1 = 100;" in (src/"i2c.c").read_text()
assert "GPIO_AF4_I2C2" in (src/"i2c.c").read_text()
assert expected["F12"] == ("PA8","STATUS_DATA")
assert settings["PA8.Signal"]=="GPIO_Output" and settings["PA8.PinState"]=="GPIO_PIN_RESET"
assert "HAL_GPIO_WritePin(STATUS_DATA_GPIO_Port, STATUS_DATA_Pin, GPIO_PIN_RESET)" in (src/"gpio.c").read_text()
assert expected["R13"] == ("PG10","WIFI_SETUP_N")
assert settings["PG10.Signal"] == "GPIO_Input"
for pin in ("PG9","PG1"):
    assert settings[pin+".PinState"]=="GPIO_PIN_SET"
for sai in (1,2):
    for mode in ("SAI_A_AsyncSlave","SAI_B_SyncSlave"):
        assert int(settings[f"SAI{sai}.SlotActive-{mode}"],16)&255==255
# Test the published KiCad export independently of the Studio intent graph.
def pin_map(name):
    folder = root.parent / "hardware/studio" / name
    if name == "MAIN" and args.main:
        folder = args.main
    xml = folder / "netlist.xml"
    return {(node.attrib["ref"], node.attrib["pin"]): net.attrib["name"].split("/")[-1]
            for net in ET.parse(xml).iter("net") for node in net.findall("node")}

carrier, module = pin_map("MAIN"), pin_map("CORE")
assert not (carrier.keys() & module.keys())
nets = carrier | module
with (root.parent/"hardware/controller/contacts.csv").open(encoding="utf-8-sig") as stream:
    links = {r["MAIN"]+"."+r["site"]:r for r in csv.DictReader(stream)}
for ball, row in spare.items():
    site = links[row["main_contacts"]]
    assert site["role"]=="MCU_GPIO_REVIEW" and site["core_endpoint"]=="U2."+ball
    assert module["U2",ball] == module[site["CORE"],site["site"]] == row["signal"] == site["signal"]
    assert carrier[site["MAIN"],site["site"]].startswith("unconnected-")
mismatches = []
for site in links.values():
    if site["role"] == "active":
        for board_id, table in (("MAIN", carrier), ("CORE", module)):
            key = (site[board_id], site["site"])
            if table.get(key) != site["signal"]:
                mismatches.append(f"{board_id} {'.'.join(key)} {table.get(key)} expected {site['signal']}")
for ball, (gpio, signal) in expected.items():
    if nets.get(("U2", ball)) != signal:
        mismatches.append(f"U2.{ball} {gpio} {nets.get(('U2',ball))} expected {signal}")
def check_carrier(ref, mapping):
    for pin, signal in mapping.items():
        actual=carrier.get((ref,str(pin)))
        if actual!=signal:
            mismatches.append(f"MAIN {ref}.{pin} {actual} expected {signal}")

check_carrier("U404",{1:"1V8",2:"FX_SCL",3:"FX_SDA",4:"GND",5:"3V3",6:"J402_STM70",7:"J402_STM71",8:"3V3"})
check_carrier("U96",{"D9":"FX_SCL","D10":"FX_SDA"})
check_carrier("U82",{3:"3V3",2:"GND",21:"GND",17:"AC_SENSE",20:"HOST_REQ",22:"PD_SCL",23:"PD_SDA"})
check_carrier("U86",{1:"AC_24V",14:"HOST_EN",16:"AC_24V"})
check_carrier("U107",{1:"HOST_CLEAR_N",3:"WATCHDOG_3V3",5:"AC_SENSE"})
check_carrier("U108",{1:"HOST_CLEAR_N",3:"HOST_REQ",5:"HOST_ARMED"})
check_carrier("U109",{1:"HOST_ARMED",2:"HOST_REQ",4:"HOST_EN"})
check_carrier("U106",{1:"3V3",2:"PD_SCL",3:"PD_SDA",5:"HOST_3V3",6:"HOST_SDA",7:"HOST_SCL",8:"HOST_3V3"})
check_carrier("U103",{2:"HPD_LDO33",3:"GND",8:"HOST_SDA",9:"HOST_SCL",
                      16:"HPD_BOOT_SDA",17:"HPD_BOOT_SCL",28:"HOST_CC1",29:"HOST_CC2"})
check_carrier("U104",{5:"HPD_BOOT_SDA",6:"HPD_BOOT_SCL",7:"HPD_LDO33",8:"HPD_LDO33"})
assert nets["U61","1"] == nets["C700","1"] == nets["C701","1"] == "24V_IN"
policy = json.loads((root.parent/"hardware/power/u85-policy.json").read_text(encoding="utf8"))
assert policy["i2ct"]["bus"]=="I2C1"
drivers = root / "stm32/Drivers"
monitor = (drivers/"TCA9535/tca9535.h").read_text() + (drivers/"TPS25751/tps25751.h").read_text()
host_policy = json.loads((root.parent/"hardware/power/u104-policy.json").read_text(encoding="utf8"))
addresses = dict(re.findall(r"^#define BETTY_(U\d+)_ADDR (0x[0-9a-fA-F]+)u$",monitor,re.M))
assert int(addresses["U5"],16)==policy["i2ct"]["address_7bit"]==0x21
assert int(addresses["U103"],16)==host_policy["i2ct"]["address_7bit"]==0x20
assert int(addresses["U82"],16)==host_policy["enable"]["expander_7bit"]==0x24
app=(src/"main.c").read_text()
for ref in ("U5","U103","U82"):
    adapter = "TCA9535/tca9535.c" if ref == "U82" else "TPS25751/tps25751.c"
    body=(drivers/adapter).read_text().split(f" {ref.lower()}_read(",1)[1].split("}",1)[0]
    assert f"BETTY_{ref}_ADDR << 1" in body, ref
print("PASS separate COMPUTER, HOST and expander addresses in STM32 and both policy files")
for pin,net in (("8","PD_SDA"),("9","PD_SCL")):
    assert carrier["U5",pin]==net
# Verify that the exported pin assignments are used by the intended image.
# GPIO labels can be present in a header even if the MSP init is missing.
def sources(image):
    base = ioc.parent / image
    lines = (base/"Inc/main.h").read_text()
    macros = dict(re.findall(r"^#define\s+(\w+)\s+(\w+)$",lines,re.M))
    files = {p.stem:p.read_text() for p in (base/"Src").glob("*.c")}
    return macros, files


images = {name:sources(name) for name in ("Boot","Appli")}
assert "SupplySource" in settings["RCC.IPParameters"].split(",")
assert settings["RCC.SupplySource"] == "PWR_LDO_SUPPLY"
boot_msp = images["Boot"][1]["stm32h7rsxx_hal_msp"]
assert re.findall(r"HAL_PWREx_ConfigSupply\s*\(\s*(\w+)\s*\)", boot_msp) == ["PWR_LDO_SUPPLY"]
power = {ball:net for ball,(_,net) in package.items()}
for rail,balls in (("GND","H1 H2 G2"),("3V3","G7 G9 J7 J9 D9 F8"),("VCAP","L7 K11 F11 E6 D8")):
    for ball in balls.split():
        assert power[ball] == nets["U2",ball] == rail, (ball,rail)
assert power["G1"] is None and nets["U2","G1"].startswith("unconnected-")
print("PASS CubeMX, Boot and CORE agree on LDO, VCAP, SMPS off and external USB supply")
report = []
for ball,(gpio,net) in expected.items():
    gpio = gpio.split("(")[0]
    key = pad[gpio]
    name, function = settings[key+".GPIO_Label"], settings[key+".Signal"]
    context = "Boot" if function.startswith("XSPIM_") else "Appli"
    macros, files = images[context]
    if function.startswith("DEBUG_"):
        assert gpio in ("PA13","PA14") and name in ("SWDIO","SWCLK")
        evidence = "SWD reserved"
    else:
        port,number = re.fullmatch(r"P([A-Z])(\d+)",gpio).groups()
        assert macros[name+"_Pin"]=="GPIO_PIN_"+number and macros[name+"_GPIO_Port"]=="GPIO"+port, name
        if function.startswith("USB_"):
            assert "USB_OTG_HS_EMBEDDED_PHY" in files["usb_otg"]
            assert settings[gpio+".Mode"] == "Internal_Phy_Host"
            assert settings["USB_OTG_HS.VirtualMode"] == "Host_HS"
            assert "HCD_SPEED_HIGH" in files["usb_otg"]
            assert "HAL_HCD_Init(" in files["usb_otg"] and "HAL_PCD_Init(" not in files["usb_otg"]
            evidence = context+"/usb_otg.c (embedded PHY)"
        else:
            matches = []
            for stem,source in files.items():
                for pins,bank in re.findall(r"GPIO_InitStruct\.Pin\s*=\s*([^;]+);(?:(?!GPIO_InitStruct\.Pin).)*?HAL_GPIO_Init\((\w+),",source,re.S):
                    if re.search(r"\b"+name+"_Pin\\b",pins):
                        assert macros.get(bank,bank)=="GPIO"+port,(name,bank)
                        matches.append(stem)
            assert len(matches)==1,(name,matches)
            evidence = context+"/"+matches[0]+".c"
    report.append(("U2",ball,gpio,net,function,evidence))
app = images["Appli"][1]
assert "hspi1.Init.Mode = SPI_MODE_MASTER;" in app["spi"]
assert "hspi1.Init.NSS = SPI_NSS_HARD_OUTPUT;" in app["spi"]
assert settings["SPI1.NSSPMode"] == "SPI_NSS_PULSE_DISABLE"
for pin in ("PD11", "PE7"):
    assert settings[pin + ".GPIO_Speed"] == "GPIO_SPEED_FREQ_HIGH"
for lane in ("USB_PLAY0_Pin", "USB_PLAY1_Pin"):
    group = app["sai"].split("GPIO_InitStruct.Pin = " + lane, 1)[1].split("HAL_GPIO_Init", 1)[0]
    assert "GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_HIGH;" in group
assert "hspi1.Init.NSSPMode = SPI_NSS_PULSE_DISABLE;" in app["spi"]
assert "hspi1.Init.BaudRatePrescaler = SPI_BAUDRATEPRESCALER_32;" in app["spi"]
assert "hspi1.Init.CLKPolarity = SPI_POLARITY_LOW;" in app["spi"]
assert "hspi1.Init.CLKPhase = SPI_PHASE_1EDGE;" in app["spi"]
startup = app["sdmmc"].split("void MX_SDMMC1_SDIO_Init(void)", 1)[1].split("HAL_SDIO_Init(&", 1)[0]
assert re.match(r"\s*{\s*return;", re.sub(r"/\*.*?\*/|//[^\n]*", "", startup, flags=re.S))
assert "HAL_GPIO_ReadPin(RADIO_EN_GPIO_Port, RADIO_EN_Pin) == GPIO_PIN_SET" in app["main"]
assert "bool enabled = phase == RADIO_MONITOR;" in app["main"]
assert "HAL_GPIO_WritePin(RADIO_EN_GPIO_Port, RADIO_EN_Pin," in app["main"]
assert "if (enabled && radio.card.phase == C5_POWER)" in app["main"]
assert "radio_service_tick(&radio, &hsdio1, enabled," in app["main"]
assert "HAL_SDIO_DeInit(&hsdio1)" in app["main"]
for bank,mode in ((1,"RX"),(2,"TX")):
    for lane in "AB":
        assert f"hsai_Block{lane}{bank}.Init.AudioMode = SAI_MODESLAVE_{mode};" in app["sai"]
radio = (root/"esp32/main/radio.c").read_text()
u3, = [d for d in board["intent"]["devices"] if d["reference"]=="U3"]
assert u3["part"]=="ESP32-C5-MINI-1U-N4"
for pin,label,net,*_ in u3["pins"]:
    if net in (None,"GND","3V3"):
        continue
    assert nets["U3",pin]==net
    mates = [(ball,gpio) for ball,(gpio,n) in expected.items() if n==net]
    assert len(mates)==1,(net,mates)
    ball,gpio = mates[0]
    if net=="RADIO_EN":
        assert (pin,label,gpio)==("45","EN","PG6")
        evidence = "U2 reset output"
    else:
        signal = net.removeprefix("SD_")
        assert settings[gpio+".Signal"]=="SDMMC1_"+signal
        macro = "SDIO_SLAVE_SLOT0_IOMUX_PIN_NUM_"+("CLK" if signal=="CK" else signal)
        assert macro+" == "+label.removeprefix("IO") in radio
        evidence = "ESP-IDF IOMUX assertion"
    report.append(("U3",pin,label,net,"U2."+ball+" "+gpio,evidence))
assert len(report)==69
evidence_file = root / "stm32/pins/pin-evidence.csv"
columns = ("device","contact","pad","net","function_or_peer","evidence")
print("PASS STM32 hardware configuration, USB host PHY, SWD reservations, radio SDIO and enable")
if mismatches:
    raise SystemExit("KiCad export mismatch:\n"+"\n".join(mismatches))
print("PASS 90 unassigned STM32 breakouts and active MAIN to CORE signal contacts")
if args.report:
    with evidence_file.open("w",encoding="utf8",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(sorted(report))
with evidence_file.open(encoding="utf8",newline="") as stream:
    assert list(map(tuple,csv.reader(stream)))==[columns,*sorted(report)], "Regenerate --report"
print("PASS", "candidate" if args.main else "published",
      "MAIN connections, U82 AC sense, HOST grant, U103 boot and U61 input bypass")
print("PASS CORE U2 and BETTY.ioc agree on 62 pins" + (" including CubeMX re-export" if export else ""))
