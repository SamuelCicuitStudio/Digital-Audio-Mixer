# SPDX-License-Identifier: MIT
"""Match U2 and U3 in KiCad to the IOC, generated C, IDF pin assertions and optional CubeMX CSV."""
import csv
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
ioc = root / "stm32/BETTY/BETTY.ioc"
settings = dict(row.split("=", 1) for row in ioc.read_text(encoding="utf-8-sig").splitlines()
                if "=" in row and not row.startswith("#"))
board = json.loads((root.parent / "hardware/source/BETTY-MAIN.json").read_text(encoding="utf8"))
u2, = [dev for dev in board["intent"]["devices"] if dev["reference"] == "U2"]
assert settings["Mcu.CPN"] == u2["part"] == "STM32H7S3L8H6"
assert settings["ProjectManager.TargetToolchain"] == "CMake"
expected = {p[0]: (p[1], p[2]) for p in u2["pins"] if p[2] and re.match(r"^P[A-Z]\d+", p[1])}
pad = {settings[f"Mcu.Pin{i}"].split("(")[0]: settings[f"Mcu.Pin{i}"]
       for i in range(int(settings["Mcu.PinsNb"])) if not settings[f"Mcu.Pin{i}"].startswith("VP_")}
assert len(expected) == len(pad) == 60
gpio = {p for p in pad.values() if settings[p+".Signal"].startswith(("GPIO_","GPXTI"))}
assert len(gpio)==21 and set(settings["Appli.Pins"].split(","))==gpio
for p in gpio:
    assert settings[p+".ContextOwner"]==settings[p+".PinAttribute"]=="Appli",p
assert gpio.isdisjoint(settings.get("Boot.Pins","").split(","))
print("PASS all 21 discrete GPIOs assigned to Appli")
export = {}
csv_args = [arg for arg in sys.argv[1:] if arg!="--report"]
if csv_args:
    with open(csv_args[0], encoding="utf-8-sig", newline="") as stream:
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
xml = root.parent / "hardware/studio/MAIN/netlist.xml"
nets = {(node.attrib["ref"], node.attrib["pin"]): net.attrib["name"].split("/")[-1]
        for net in ET.parse(xml).iter("net") for node in net.findall("node")}
for ball, (gpio, signal) in expected.items():
    assert nets["U2", ball] == signal, (ball, gpio, signal, nets["U2", ball])
for pin, signal in (("17","AC_SENSE"),("22","PD_SCL"),("23","PD_SDA")):
    assert nets["U82",pin] == signal, (pin,signal)
assert nets["U61","1"] == nets["C700","1"] == nets["C701","1"] == "24V_IN"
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
power = {p[0]: p[2] for p in u2["pins"]}
for rail,balls in (("GND","H1 H2 G2"),("3V3","G7 G9 J7 J9 D9 F8"),("VCAP","L7 K11 F11 E6 D8")):
    for ball in balls.split():
        assert power[ball] == nets["U2",ball] == rail, (ball,rail)
assert power["G1"] is None and nets["U2","G1"].startswith("unconnected-")
print("PASS CubeMX, Boot and MAIN agree on LDO, VCAP, SMPS off and external USB supply")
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
            assert "PCD_SPEED_HIGH" in files["usb_otg"]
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
assert "RADIO_EN_Pin" in app["sdmmc"].split("HAL_SDIO_Init(&")[0]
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
assert len(report)==67
evidence_file = Path(__file__).with_name("pin-evidence.csv")
columns = ("device","contact","pad","net","function_or_peer","evidence")
if "--report" in sys.argv:
    with evidence_file.open("w",encoding="utf8",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(sorted(report))
with evidence_file.open(encoding="utf8",newline="") as stream:
    assert list(map(tuple,csv.reader(stream)))==[columns,*sorted(report)], "Regenerate --report"
print("PASS STM32 GPIO init, USB PHY selection, SWD reservations, radio SDIO and enable")
print("PASS published MAIN connections, U82 AC sense and U61 input bypass")
print("PASS MAIN U2 and BETTY.ioc agree on 60 pins" + (" including CubeMX re-export" if export else ""))
