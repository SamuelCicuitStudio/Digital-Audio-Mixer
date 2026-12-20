# SPDX-License-Identifier: MIT
"""Check the custom CubeMX project against MAIN U2 and optional CubeMX CSV."""
import csv
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parent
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
assert len(expected) == len(pad) == 59
gpio = {p for p in pad.values() if settings[p+".Signal"].startswith(("GPIO_","GPXTI"))}
assert len(gpio)==20 and set(settings["Appli.Pins"].split(","))==gpio
for p in gpio:
    assert settings[p+".ContextOwner"]==settings[p+".PinAttribute"]=="Appli",p
assert gpio.isdisjoint(settings.get("Boot.Pins","").split(","))
print("PASS all 20 discrete GPIOs assigned to Appli")
export = {}
if len(sys.argv) == 2:
    with open(sys.argv[1], encoding="utf-8-sig", newline="") as stream:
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
print("PASS published MAIN connections, U82 AC sense and U61 input bypass")
print("PASS MAIN U2 and BETTY.ioc agree on 59 pins" + (" including CubeMX re-export" if export else ""))
