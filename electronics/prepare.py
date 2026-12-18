# SPDX-License-Identifier: MIT
"""Generate or compare the schematic planning package. Python standard library only."""
import argparse
import csv
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FPGA = ROOT / "fpga"
parser = argparse.ArgumentParser()
parser.add_argument("--write", action="store_true")
args = parser.parse_args()


def emit(path, body):
    if args.write:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf8")
    elif path.read_text(encoding="utf8") != body:
        raise ValueError(f"Stale {path}")


def table(path, columns, rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(columns.split())
    writer.writerows(rows)
    emit(path, buf.getvalue())


def read(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def pinmap():
    source = FPGA / "constraints/vivado"
    prototype = read(source / "prototype.csv")
    balls = {r["pin"]: r for r in prototype + read(source / "reservations.csv")}
    used = {}
    if len(balls) != 285:
        raise ValueError("package inventory")

    def put(ball, net, direction, endpoint, role):
        if ball in used or any(r[0] == net for r in used.values()):
            raise ValueError((ball, net))
        if net.endswith(("BCLK", "RX_CLK")) or net == "CORE_CLK":
            if "P_T" not in balls[ball]["function"] or "CC_" not in balls[ball]["function"]:
                raise ValueError(net)
        used[ball] = (net, direction, endpoint, role)

    for r in prototype:
        p = r["port"]
        if p in ("adc_clk", "usb_clk", "adc_fs", "usb_fs", "clk", "rst", "mute"):
            net = dict(adc_clk="ADC_BCLK", usb_clk="USB_BCLK", adc_fs="ADC_FS", usb_fs="USB_FS",
                       clk="CORE_CLK", rst="RESET", mute="HW_MUTE")[p]
            put(r["pin"], net, "in", "inhibit/reset" if p in ("rst", "mute") else "timing tree", p)
        for i in range(2):
            for port, name, target in [
                ("adc_in", "ADC_SD", f"U_ADC{i}.ASP_DOUT1"),
                ("dac_out", "DAC_SD", f"U_DAC{i}.ASP_DIN1"),
                ("usb_in", "USB_PLAY", "AXC B>A MCU " + ["M12", "M6"][i]),
                ("usb_out", "USB_REC", "AXC A>B MCU " + ["E1", "F5"][i])]:
                if p == f"{port}[{i}]":
                    put(r["pin"], name+str(i), "in" if port.endswith("_in") else "out", target, p)
    for prefix, bank, pins in [
        ("NET", "15", "G13 H13 G15 G16 H14 J14 G17 G18 H15 J15 H17 J19 H22 G20 H20 J16"),
        ("LA", "15", "J22 K21 K22 L21 M21 M22 N22 L18 M18 N18 N19 K18 M20 N20 K13 L13"),
        ("LB", "13", "AA16 Y16 AB16 AB17 AA13 AB13 AA15 AB15 AA14 Y13 W14 V13 AB11 AB12 AA9 AB10")]:
        signals = ("TX_D0 TX_D1 TX_D2 TX_D3 TX_CTRL GTX_CLK RX_D0 RX_D1 RX_D2 RX_D3 "
                   "RX_CTRL RX_CLK MDC MDIO RESET_N INT_N").split()
        phy = [28, 27, 26, 25, 37, 29, 33, 34, 35, 36, 38, 32, 16, 17, 43, 44]
        for ball, name, pin, direction in zip(pins.split(), signals, phy,
                ["out"]*6 + ["in"]*6 + ["out", "io", "out", "in"], strict=True):
            if balls[ball]["bank"] != bank:
                raise ValueError(ball)
            put(ball, prefix+"_"+name, direction, f"U_{prefix}.{pin}", "new PHY adapter")
    for ball, net in zip("P22 R22 P21 R21 T19 U22".split(),
                         "CFG_DQ0 CFG_DQ1 CFG_DQ2 CFG_DQ3 CFG_CS_N PUDC_B".split(), strict=True):
        put(ball, net, "io" if "DQ" in net else "in" if net == "PUDC_B" else "out",
            "strap" if net == "PUDC_B" else "boot flash", "configuration only")
    for r in balls.values():
        n = r.get("allocation", "HOLD")
        if n.startswith("DIAG_") or n in ("CORE_ALIVE", "SUP_CS_N", "SUP_SCK", "SUP_MOSI", "SUP_IRQ_N"):
            put(r["pin"], n, "out", "MCU via AXC" if n.startswith("SUP") else "monitor", "new control")
        if n in ("SUP_MISO", "POWER_GOOD", "BROWNOUT_N", "THERM_TRIP_N", "WATCHDOG_OK",
                 "CTRL_READY", "CLOCK_LOCK", "AUDIO_PERMIT", "AFE_FAULT_N", "HOST_ALIVE", "SYNC_IN"):
            put(r["pin"], n, "in", "MCU via AXC" if n in ("SUP_MISO", "CTRL_READY", "HOST_ALIVE")
                else "conditioned status", "new control")
    if set(used) & set("H19 K19 V14 B18 C19 C17".split()) or not set(used) <= balls.keys():
        raise ValueError("clock mate or absent ball")
    table(FPGA / "contracts/physical-pins.csv", "ball bank VCCO function net FPGA peer role",
          [(b, r["bank"], 1.8, r["function"], *used.get(b, ("NC", "-", "-", "hold")))
           for b, r in sorted(balls.items())])
    print(len(used), "allocated,", len(balls)-len(used), "held")


def outlines():
    planes = {"Phones": "dyx", "Volume_carrier": "xyd"}
    names = "Main Audio_upper Audio_lower LINK Phones NETWORK Power USB WiFi Volume_carrier".split()
    boards = {r["name"]: r for r in read(ROOT / "mechanical/part-bounds.csv") if r["group"] == "boards"}
    rows = []
    for name in names:
        r = boards[name]
        axes = planes.get(name, "xdy")
        origin = [float(r[a+"_min"]) for a in axes]
        w, h, t = [round(float(r[a+"_max"])-v, 4) for a, v in zip(axes, origin)]
        if min(w, h) <= 0 or t != 1.6 or r["solids"] != "1":
            raise ValueError(name)
        rows.append([name, *axes, *origin, w, h, t])
        lines = ['(kicad_pcb (version 20240108) (generator "betty")',
                 ' (general (thickness 1.6)) (paper "A4")',
                 ' (layers (0 "F.Cu" signal) (31 "B.Cu" signal) (36 "B.SilkS" user "b.silkscreen")',
                 '  (37 "F.SilkS" user "f.silkscreen") (44 "Edge.Cuts" user) (47 "F.CrtYd" user "f.courtyard")',
                 '  (48 "B.Fab" user) (49 "F.Fab" user) (40 "Dwgs.User" user "User.Drawings"))',
                 f' (gr_rect (start 50 50) (end {50+w:g} {50+h:g}) (stroke (width 0.05) (type solid)) (fill none) (layer "Edge.Cuts"))']
        if name == "Main":
            for x in (55, 187):
                for y in (55, 135):
                    lines.append(f' (gr_circle (center {x} {y}) (end {x+1.65} {y}) (stroke (width 0.1) (type solid)) (fill none) (layer "Dwgs.User"))')
            lines.append(' (gr_rect (start 146 64) (end 182 90) (stroke (width 0.1) (type solid)) (fill none) (layer "Dwgs.User"))')
        emit(HERE / "outlines" / (name+".kicad_pcb"), "\n".join(lines + [")", ""]))
    table(HERE / "boards.csv", "board u v normal u0 v0 normal0 width height thickness", rows)
    print(len(rows), "fit envelopes")


def interfaces():
    rows = []

    def group(board, port, signals, kind):
        for n, signal in enumerate(signals, 1):
            rows.append((board, port, n, signal, kind))

    for board, prefix in (("NETWORK", "NET"), ("LINK", "LA"), ("LINK", "LB")):
        group(board, prefix, [f"{prefix}_MDI_{p}_{s}" for p in "ABCD" for s in "PN"],
              "100 ohm pairs - magnetic circuit pending")
    for board, start, channel in (("Audio_upper", 1, "L"), ("Audio_lower", 7, "R")):
        nets = []
        for i in range(start, start+6):
            for role in ("IN", "OUT"):
                nets.extend([f"FLEX{i:02}_{role}_P", f"FLEX{i:02}_{role}_N", "AGND"])
        group(board, "J"+channel, nets + [f"MAIN_{channel}_P", f"MAIN_{channel}_N", "AGND"],
              "balanced analog at carrier switch boundary")
        group(board, "JC"+channel, ["DGND", "AFE_SCK", "DGND", "AFE_MOSI", "AFE_"+channel+"_CS_N",
              "AFE_"+channel+"_MISO", "DGND", "AFE_DISABLE", "MAIN_MUTE", "AFE_"+channel+"_FAULT_N",
              "DGND"], "supervisor logic - supply pending")
    group("USB", "JUSB", ["GND", "USB_DM", "USB_DP", "GND", "CC1", "CC2", "GND"],
          "90 ohm data and separate CC - VBUS path held")
    group("WiFi", "JRF", ["RF", "RF_RETURN"], "50 ohm coax centre and shield")
    group("Phones", "JHP", ["HP_L", "HP_RETURN", "HP_R"], "amplified stereo")
    group("Volume_carrier", "JLEVEL", ["LEVEL_LOW", "LEVEL_WIPER", "LEVEL_REF"], "ADC position")
    table(HERE / "interfaces.csv", "carrier group position net boundary", rows)
    print(len(rows), "signal and return positions")

    # A draft pair of logical boundaries. No supplier pad numbers or footprints.
    profiles = {}
    for port in sorted({r[1] for r in rows}):
        group_rows = [r for r in rows if r[1] == port]
        profiles[port] = dict(part="LogicalBoundary", footprint="",
                              pins=[dict(number=r[2], name=r[3], type="passive") for r in group_rows])
        devices = []
        for ref, label in [("J1", "Main"), ("J2", group_rows[0][0])]:
            devices.append(dict(reference=ref, title=label+" "+port, profile=f"ports.json#/{port}",
                                connections={str(r[2]): r[3] for r in group_rows},
                                note="Logical order only. No footprint assigned."))
        obj = dict(name="Betty"+port, revision="A",
                   intent=dict(devices=devices, components=[], power_nets=[],
                               ground_nets=sorted({r[3] for r in group_rows if r[3].endswith("GND")})))
        filename = "level" if port == "JLEVEL" else port
        emit(HERE / "studio" / (filename+".json"), json.dumps(obj, indent=2)+"\n")
    emit(HERE / "studio/ports.json", json.dumps(profiles, indent=2)+"\n")


if __name__ == "__main__":
    pinmap()
    outlines()
    interfaces()
