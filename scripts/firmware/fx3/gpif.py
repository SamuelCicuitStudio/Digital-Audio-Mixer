# SPDX-License-Identifier: MIT
"""Generate the BETTY GPIF II master from the C3 interface contract."""
import argparse
import csv
import re
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
CLOCK = 403_200_000 // 8
# Hold direction through READY settling and the pipelined output strobes.
CYCLES = ("CAP_TURN", "CAP_A", "CAP_B", "CAP_C", "CAP_D", "CAP_TEST",
          "CAP_WORD", "CAP_HOLD", "CAP_GUARD",
          "PLAY_TURN", "PLAY_A", "PLAY_B", "PLAY_C", "PLAY_D", "PLAY_TEST",
          "PLAY_WORD", "PLAY_HOLD", "PLAY_GUARD")


def fields(parent, **kwargs):
    for key, value in kwargs.items():
        ET.SubElement(parent, key).text = str(value)


def write(path, root):
    ET.indent(root)
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def generate(sdk, out):
    # Use only the installed project envelope. Designer rewrites its input
    # files on build, so never open the original example for compilation.
    base = sdk / "firmware/gpif_examples/cyfxsrammaster/srammaster.cydsn"
    project = out / "BettyGpif.cydsn"
    assets = project / "projectfiles"
    assets.mkdir(parents=True, exist_ok=True)
    shell = project / "BettyGpif.cyfx"
    shutil.copyfile(base / "srammaster.cyfx", shell)
    model = ET.Element("GPIFIIModel", version="3")
    config = ET.SubElement(ET.SubElement(model, "InterfaceDefination"), "InterfaceSetting")
    fields(config, I2SEnabled=False, I2CEnabled=False, SPIEnabled=True,
           ADMuxedEnabled=False, InterfaceType="Master", CommunicationType="Synchronous",
           ClockSource="Internal", ClockEdge="Positive", Endianness="LittleEndian",
           DataBusWidth="Bit16", AddressBuswidth=0)
    pins = ET.SubElement(model, "Signals")
    with (ROOT / "fpga/contracts/fx3.csv").open(newline="", encoding="utf-8-sig") as f:
        table = {r["signal"]: r for r in csv.DictReader(f)}
    for i, name in enumerate(("ONLINE", "READ", "STROBE", "READY")):
        row = table["FX_" + name]
        direction = "Input" if i == 3 else "Output"
        if row["direction"] != ("to_fx3" if i == 3 else "to_fpga"):
            raise ValueError(row)
        pin = ET.SubElement(pins, "Signal", ElementId="INPUT0" if i == 3 else "OUTPUT%d" % i,
                            SignalType=direction, SpecialFunction="None")
        fields(pin, DisplayName=name, GPIOPinNumber="GPIO_" + row["fx3_gpio"])
        if i != 3:
            fields(pin, IntialValue="Low")
        fields(pin, Polarity="ActiveHigh")
        if i != 3:
            fields(pin, Delay="Alpha", AssetionType="Assert")

    machine = ET.SubElement(model, "StateMachine")
    for key in ("AddressCounter", "DataCounter", "ControlCounter", "AddressComparator",
                "DataComparator", "ControlComparator", "DRQ", "AddrData"):
        ET.SubElement(machine, key)
    view = ET.Element("Root", version="4")
    states = ET.SubElement(view, "CyStates")
    edges = ET.SubElement(view, "CyTransitions")
    ids = {"START": "STARTSTATE0", **{s: "STATE%d" % i for i, s in enumerate(CYCLES)}}
    for i, (name, key) in enumerate(ids.items()):
        kind = "NormalState" if i else "StartState"
        state = ET.SubElement(machine, "State", ElementId=key, StateType=kind)
        fields(state, DisplayName=name, RepeatUntillNextTransition=True, RepeatCount=0)
        icon = ET.SubElement(states, "Cy" + kind)
        x = i if i <= 9 else 19-i
        fields(icon, Left=30+175*x, Top=80 if i<=9 else 430, Width=130, Height=105,
               Name=key, DisplayName=name, zIndex=1, IsGroup=False,
               ParentID="00000000-0000-0000-0000-000000000000")
        if not i:
            continue
        if name == "CAP_WORD":
            action = ET.SubElement(state, "Action", ElementId="IN_DATA0", ActionType="IN_DATA")
            fields(action, DataSourceSink="Socket", ThreadNumber="Thread0",
                   SampleData=True, WriteDataIntoDataSink=True)
        if name == "PLAY_WORD":
            action = ET.SubElement(state, "Action", ElementId="DR_DATA0", ActionType="DR_DATA")
            fields(action, IsDataCounterConnected=False, DataSourceSink="Socket",
                   ThreadNumber="Thread1", SyncBurstMode="Disable",
                   DriveNewData="DriveNewData", UpdateSource=True)
        outputs = ["ONLINE"]
        if name.startswith("CAP_"):
            outputs.append("READ")
        if name.endswith("_WORD"):
            outputs.append("STROBE")
        for j, output in enumerate(outputs):
            fields(ET.SubElement(state, "Action", ElementId="DR_GPIO%d" % j,
                                 ActionType="DR_GPIO"), ControlPinName=output)

    def edge(src, dst, eq="LOGIC_ONE"):
        name = "TRANSITION%d" % len(edges)
        ET.SubElement(machine, "Transition", ElementId=name, SourceState=ids[src],
                      DestinationState=ids[dst], Equation=eq)
        fields(ET.SubElement(edges, "CyTransition"), Name=name, TransitionEquation=eq,
               SourceName=ids[src], SinkName=ids[dst], SourceConnectorName="Connector",
               SinkConnectorName="Connector", SourceArrowSymbol="None",
               SinkArrowSymbol="Arrow", zIndex=0)

    edge("START", CYCLES[0])
    for i, src in enumerate(CYCLES):
        if src.endswith("_TEST"):
            dma = "DMA_RDY_TH" + ("0" if src.startswith("CAP") else "1")
            edge(src, CYCLES[i+1], "READY&" + dma)
            edge(src, CYCLES[i+2], "!READY|!" + dma)
        else:
            edge(src, CYCLES[(i+1) % len(CYCLES)])
    simulation = ET.Element("GPIFIITimingSimulation", version="1")
    # Designer takes whole MHz for its timing preview only. PIB sets PCLK.
    fields(simulation, Clock=CLOCK//1000000, BufferSize=48, WaterMark=0)
    for key, tree in (("model", model), ("view", view), ("timingsimulation", simulation)):
        write(assets / ("gpif2" + key + ".xml"), tree)
    return shell


def export_trace_model(shell, header):
    """Turn Designer's saved actions and branches into a compact RTL test ROM."""
    machine = ET.parse(shell.parent / "projectfiles/gpif2model.xml").find("StateMachine")
    code = header.read_text(encoding="ascii")
    ids = {s.get("ElementId"): int(re.search(
        r"^#define " + s.findtext("DisplayName") + r" (\d+)", code, re.M)[1])
        for s in machine.findall("State")}
    if sorted(ids.values()) != list(range(19)):
        raise ValueError("Bad state numbering")
    words = [0] * len(ids)
    for state in machine.findall("State"):
        key = state.get("ElementId")
        for a in state.findall("Action"):
            kind = a.get("ActionType")
            if kind == "DR_GPIO":
                words[ids[key]] |= {"ONLINE": 1, "READ": 2, "STROBE": 4}[a.findtext("ControlPinName")]
            elif kind == "IN_DATA" and a.findtext("ThreadNumber") == "Thread0":
                words[ids[key]] |= 8
            elif kind == "DR_DATA" and a.findtext("ThreadNumber") == "Thread1":
                words[ids[key]] |= 16
            else:
                raise ValueError(ET.tostring(a))
        edges = {e.get("Equation"): ids[e.get("DestinationState")]
                 for e in machine.findall("Transition") if e.get("SourceState") == key}
        if set(edges) == {"LOGIC_ONE"}:
            yes = no = edges["LOGIC_ONE"]
        else:
            dma = "DMA_RDY_TH" + ("0" if words[ids[key]] & 2 else "1")
            yes, no = edges["READY&" + dma], edges["!READY|!" + dma]
        words[ids[key]] |= (yes << 5) | (no << 10)
    header.with_suffix(".mem").write_text("".join(f"{w:04x}\n" for w in words), encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("sdk", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    designer = args.sdk.resolve() / "GPIFII Designer"
    out = args.out.resolve()
    shell = generate(args.sdk.resolve(), out)
    header = out / "betty_gpif.h"
    header.unlink(missing_ok=True)
    subprocess.run([designer / "bin/cyconsoletool.exe", "build", "-sp", shell,
                    "-ol", out, "-on", header.stem, "-tp",
                    designer / "inputs/outputtemplates/cygpif2cheadertemplate.tpl"],
                   cwd=out, check=True)
    if not header.is_file():
        raise SystemExit("GPIF II Designer did not produce the header")
    export_trace_model(shell, header)
