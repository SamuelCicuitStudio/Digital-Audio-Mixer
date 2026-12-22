# SPDX-License-Identifier: MIT
"""Create or verify the portable live C1 evidence against current source files."""

import argparse
import json
import re
from hashlib import sha256
from pathlib import Path

from c1 import check, xdc
from vivado_baseline import metrics, resources

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build/live"
REPORT = ROOT / "reports/audit/usb-c3.json"
NETLIST = ROOT.parent / "hardware/studio/CORE/netlist.xml"
TOP = "betty_c1_live"
CLOCK_NS = {"core": 8.0, "converter_clk": 40.690, "peer_clk": 40.690,
            "fx_clk": 19.8, "net_rx": 8.0, "net_tx": 8.0}
LIVE = ("live", "room", "ring", "live_system", "live_c1", "show", "cut", "sai", "live_aux", "live_fifo")


def inputs():
    project = ROOT / "projects/vivado"
    files = [project / "live.f", project / "c1_live.tcl"]
    files.extend(ROOT / f for f in files[0].read_text().splitlines() if f)
    files.extend(ROOT / "constraints/vivado" / f for f in
                 ("c1-pins.xdc", "c1-live.xdc", "board_crossings.xdc", "fx3.xdc"))
    files.extend(ROOT / "simulation/live" / f"tb_{case}.v" for case in LIVE)
    files.extend(ROOT / name for name in (
        "audit/c1.py", "audit/live_c1.py", "audit/vivado_baseline.py",
        "audit/fx3.py", "contracts/fx3.csv", "tests/fx3_pcm_tb.v",
        "experiments/power/tb_dual_port.v", "scripts/usb.sh", "scripts/rgmii.sh",
        "tests/phy_mdio_tb.v", "tests/rgmii_budget_tb.v", "tests/rgmii_rx_tb.v",
        "tests/rgmii_loop_tb.v", "contracts/physical-pins.csv",
        "scripts/eq_compare.sh", "audit/ae/strip_eq.v.ae", "simulation/live/tb_eq_compare.v",
        "contracts/physical-pins.csv", "scripts/live.sh", "scripts/usb.sh", "scripts/verify_all.sh",
        "experiments/hyperram/check.ps1", "experiments/power/check.sh",
        "experiments/aux_phones/check.sh", "experiments/aux_phones/tb_aux_phones.v",
        "experiments/power/betty_pd_guard.v", "experiments/power/tb_pd.v",
        "experiments/power/tb_power.v", "experiments/power/tb_storage.v",
        "tests/regression/test_live.py", "tests/vectors/system.py", "tests/vectors/live.py",
        "reference_models/fixed_point/live.py", "reference_models/fixed_point/fabric.py",
        "experiments/hyperram/betty_hyperram.v", "experiments/hyperram/tb_burst.v",
        "experiments/hyperram/tb_hyperram.v",
    ))
    files.extend(ROOT.parent / "hardware" / name for name in (
        "controller/contacts.csv", "controller/balls.csv", "controller/fx3-package.csv",
        "controller/fx3-bypass.csv", "studio/USB/W08.csv", "studio/CORE/netlist.xml",
        "studio/MAIN/netlist.xml", "studio/USB/netlist.xml",
        "studio/harness.csv", "power/u85-policy.json",
    ))
    files.extend(ROOT.parent / "firmware" / name for name in (
        "fx3/CMakeLists.txt", "fx3/device.c", "fx3/arm926.cmake",
        "fx3/worker_sdk.c", "fx3/worker.c", "fx3/worker.h",
        "fx3/supervisor_bus.c", "fx3/supervisor.c", "fx3/supervisor.h",
        "fx3/attach.c", "fx3/attach.h", "fx3/test_attach.c",
        "fx3/bridge.c", "fx3/bridge.h", "fx3/test_bridge.c", "fx3/link.c", "fx3/link.h",
        "fx3/endpoints.c", "fx3/endpoints.h", "fx3/gpif.c", "fx3/gpif.h",
        "fx3/descriptors.c", "fx3/descriptors.h", "fx3/test_descriptors.c",
        "fx3/period.c", "fx3/period.h", "fx3/uac2.c", "fx3/uac2.h",
        "fx3/stream.c", "fx3/stream.h", "fx3/test_period.c",
        "fx3/test_uac2.c", "fx3/test_stream.c",
        "stm32/Drivers/DP83867/phy.c", "stm32/Drivers/DP83867/phy.h", "stm32/Services/wired.c", "stm32/Services/wired.h",
        "stm32/Drivers/TPS25751/snapshot.c", "stm32/Drivers/TPS25751/snapshot.h",
        "stm32/Services/pd_monitor.h", "stm32/Services/pd_monitor.c", "stm32/tests/pd_monitor.c",
        "stm32/BETTY/Boot/Src/stm32h7rsxx_hal_msp.c",
        "stm32/Drivers/FPGA/live_spi.c", "stm32/Drivers/FPGA/live_spi.h",
        "stm32/Policy/front_status.h", "stm32/Policy/computer_audio.h", "stm32/Policy/computer_audio.c",
        "stm32/Drivers/W25Q512JV/w25q512.c", "stm32/Drivers/W25Q512JV/w25q512.h",
        "stm32/tests/storage.c", "stm32/tests/fakes/xspi.h",
        "stm32/Drivers/ESP32C5/c5_sdio.c", "stm32/Drivers/ESP32C5/c5_sdio.h",
        "stm32/Services/radio_status_service.c", "stm32/Services/radio_status_service.h",
        "stm32/tests/radio_status.c",
        "stm32/tests/radio_recovery.c", "stm32/Policy/radio_recovery.c", "stm32/Policy/radio_recovery.h",
        "stm32/Drivers/ESP32C5/sdmmc_timeout.h", "stm32/BETTY/Appli/Src/sdmmc.c",
        "stm32/Drivers/ESP32C5/c5_registers.h", "stm32/Drivers/FX3/fx_target_registers.h",
        "stm32/Drivers/Cirrus/cirrus_registers.h", "stm32/Drivers/Cooling/cooling_registers.h",
        "stm32/Drivers/DP83867/dp83867_registers.h", "stm32/Drivers/FPGA/fpga_registers.h",
        "stm32/Drivers/Level/level_registers.h", "stm32/Drivers/PGA2500/pga2500_registers.h",
        "stm32/Drivers/TCA9535/tca9535_registers.h", "stm32/Drivers/TPS25751/tps25751_registers.h",
        "stm32/Drivers/W25Q512JV/w25q512_registers.h",
        "esp32/main/radio.c", "esp32/main/web_console.c", "esp32/main/web_console.h",
        "esp32/partitions.csv", "esp32/main/CMakeLists.txt", "esp32/CMakeLists.txt",
        "stm32/BETTY/Appli/Src/gpio.c", "stm32/BETTY/betty-sources.cmake", "stm32/Policy/update.h",
        "stm32/tests/live_spi.c", "stm32/BETTY/Appli/Src/main.c", "stm32/BETTY/Appli/Src/spi.c",
        "stm32/BETTY/Appli/Src/sai.c", "stm32/BETTY/BETTY.ioc", "stm32/verify-arm.cmake",
    ))
    files.extend(ROOT.parent / "protocol" / name for name in (
        "radio_status.h",
        "fx_supervisor.h", "control-wire.cmake", "control_v1.proto", "control_wire.h", "control_wire.c",
        "generated/control_v1.pb.c", "generated/control_v1.pb.h",
    ))
    files.extend((ROOT.parent / "third_party/nanopb").glob("pb*.[ch]"))
    files.extend(ROOT / "scripts" / name for name in ("prepare.py", "verify.sh", "sim.sh"))
    for folder, suffixes in (("simulation", {".v", ".vh", ".f"}), ("rtl", {".v", ".vh"}),
                             ("tests", {".py"}), ("reference_models", {".py"})):
        files.extend(p for p in (ROOT / folder).rglob("*") if p.suffix in suffixes)
    stm = ROOT.parent / "firmware/stm32"
    for folder in ("Drivers", "Services", "Policy", "tests"):
        files.extend(p for p in (stm / folder).rglob("*")
                     if p.suffix in {".c", ".h", ".cmake"} or p.name == "CMakeLists.txt")
    files.extend(ROOT.parent / "scripts" / name for name in (
        "firmware/fx3/gpif.py", "firmware/fx3/test_image.py", "firmware/fx3/check_image.py", "firmware/stm32/pins/check_pins.py",
        "firmware/esp32/web_assets.py", "software/BETTY-Audio/tests/compare_ethernet.py",
    ))
    files.extend(ROOT.parent / "software/BETTY-Audio" / name for name in (
        "src/host.hpp", "tests/test_host.cpp",

        "src/ethernet/udp.hpp", "src/ethernet/udp.cpp", "src/ethernet/session.hpp", "tests/test_udp.cpp",
        "src/usb/wasapi.hpp", "src/usb/wasapi.cpp", "src/usb/inspect.cpp",
        "src/usb/packets.hpp", "src/usb/session.hpp", "tests/test_wasapi.cpp",
        "src/usb/worker.hpp", "src/usb/worker.cpp", "tests/test_usb_worker.cpp",
        "src/usb/format.hpp", "tests/test_usb.cpp", "src/stream.hpp", "tests/test_stream.cpp",
        "src/channel_map.hpp", "CMakeLists.txt", "test.cmd",
        "src/ethernet/pcm.hpp", "tests/test_ethernet.cpp",
    ))
    return {p.relative_to(ROOT.parent).as_posix():
            sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest() for p in sorted(set(files), key=lambda f: f.as_posix())}


def read(path):
    data = path.read_bytes()
    return data.decode("utf-16" if data.startswith(b"\xff\xfe") else "utf8", errors="replace").replace("\r", "")


def lines(path, pattern):
    text = read(path)
    if re.search(r"^(?:FAIL|FATAL:|ERROR:)", text, re.M):
        raise ValueError(f"Failure in {path}")
    found = [re.sub(" +", " ", s) for s in text.splitlines() if re.match(pattern, s)]
    if not found:
        raise ValueError(f"Missing {pattern} in {path}")
    return found


def firmware_suite(path, cases, messages=None):
    """Require one complete CTest run and match each diagnostic to its test."""
    text = read(path)
    rows = re.findall(r"^ *(\d+)/(\d+) Test +#(\d+): (\w+) +\.+ +Passed +", text, re.M)
    n = len(cases)
    if (len(rows) != n or {row[3] for row in rows} != set(cases)
            or {int(row[0]) for row in rows} != set(range(1, n+1))
            or any(int(row[1]) != n for row in rows)
            or len({row[2] for row in rows}) != n
            or re.findall(r"^.*% tests passed,.*$", text, re.M) !=
               [f"100% tests passed, 0 tests failed out of {n}"]):
        raise ValueError(f"Incomplete or failed firmware suite in {path}")
    report = {}
    for _, _, number, name in rows:
        passes = re.findall(rf"^{number}: (PASS .+)$", text, re.M)
        for phrase in (messages or {}).get(name, ()):
            if not any(phrase in line for line in passes):
                raise ValueError(f"Missing {phrase} from {name} in {path}")
        report[name] = passes or ["Passed"]
    return report


def tests(memory):
    results = {}
    for case in LIVE:
        results[case] = lines(BUILD / (case + ".log"), r"^(?:PASS |SYSTEM |CUT )")
        assert results[case][-1].startswith("PASS " + case + " ")
    base = lines(BUILD / "base.log", "^PASS ")
    assert base[-1] == "PASS all iverilog"
    names = [s.split()[1] for s in base if s.split()[1] not in ("iverilog", "all")]
    assert len(set(names)) == len(names) == 34
    unit = read(BUILD / "unit2.log")
    count = int(re.search(r"Ran (\d+) tests in .+?\n\nOK", unit)[1])
    assert count >= 96
    arm = lines(BUILD / "arm.log", "^-- Verified BETTY_")
    assert len(arm) == 2
    result = {"software_tests": count, "baseline_simulation": names,
              "live_simulation": results, "arm_build": arm}
    eq = lines(BUILD / "eq_compare.log", r"^(?:MONO=|PASS EQ )")
    assert len(eq) == 3 and eq[-1] == "PASS EQ equivalence, 512 mono and 512 stereo frames"
    assert {tuple(map(int, re.findall(r"\d+", row))) for row in eq[:2]} == {
        (1, 6144, 84), (0, 7168, 119)}
    result["eq_compare"] = eq
    result["stm32"] = firmware_suite(BUILD / "stm32.log", (
        "layer_boundaries radio_status pga2500 storage cirrus live_spi phy wired pd_monitor "
        "supervisor power cooling usb_audio wav control update radio_recovery adapters fan level target_bus"
    ).split(), {
        "live_spi": ("live SPI register codec", "STATUS priority", "7 transfers and 23 failure cases"),
        "pd_monitor": ("U103 source profile, PP5V, roles, counted reads and torn snapshots",
                       "U5 sink-only UFP, Gen1 mux, PP3 input, PDO/RDO, faults and torn snapshots"),
        "power": ("45 W fixed contracts: 15 V 3 A confirmation, 20 V 2.25 A denied",),
        "control": ("Ethernet-only wired recovery",),
        "update": ("three transports x fifteen subsets, FX3 recovery",),
    })
    result["spi"] = result["stm32"]["live_spi"]
    result["fx3_host"] = firmware_suite(BUILD / "fx3-host.log", (
        "fx3_spi_boot fx3_attach fx3_bridge fx3_descriptors fx3_stream fx3_uac2 fx3_period"
    ).split())
    for name, required in (
        ("power", ("1024 mailbox states", "4096 powered masks", "PD guard synthesis",
                   "Main LR to drive", "power lease synthesis", "PD limited SPI admission and revocation")),
        ("phones", ("aux_phones lanes=12", "system", "flex", "guard")),
    ):
        passes = lines(BUILD / (name + ".log"), "^PASS ")
        for word in required:
            if not any(word in item for item in passes):
                raise ValueError(f"Missing {word} in {name}")
        result[name] = [line for line in passes if any(tag in line for tag in required)]
    for case, required in (("fx3", "FX3 96 duplex frames"), ("dual_port", "independent HOST stereo"),
                           ("fx3-clock", "exact FPGA trace to FX3"),
                           ("fx3-period", "1088 intervals, measured feedback"),
                           ("top", "live_c1 rates=2")):
        result[case] = lines(BUILD / (case+".log"), "^PASS ")
        assert any(required in line for line in result[case])

    if not any("PD limited SPI admission and revocation" in line for line in result["top"]):
        raise ValueError("Missing live PD guard test")
    if not any("pads=35" in line for line in result["top"]):
        raise ValueError("Missing SAI readback test")
    for tag in ("live muted SPI to RGMII loop", "live SPI PHY release"):
        if not any(tag in line for line in result["top"]):
            raise ValueError(f"Missing NETWORK test: {tag}")
    windows = lines(BUILD / "windows-audio.log", r"^(?:\d+: PASS |100% tests passed)")
    assert windows[-1] == "100% tests passed, 0 tests failed out of 10"
    for tag in ("4096 rack and USB maps", "8192 USB patches", "Winsock BP1 loopback",
                "WASAPI 96 packet profiles", "Windows USB worker", "FPGA software reference"):
        assert any(tag in line for line in windows), tag

    result["windows_audio"] = windows
    for case in ("tb_hyperram", "tb_variable", "tb_burst"):
        result[case] = lines(memory / (case + ".sim.log"), "^(PASS |SERVICE )")
        assert result[case][-1].startswith("PASS ")
    return result


def crossing_groups(report, skew):
    """Identify each multi-bit warning by the clocks, launch and first stage.

    Counts alone cannot detect e.g. a missing Gray pointer and a new crossing
    in an enable. Matching these paths is an inventory, not a timing waiver.
    """
    groups = {}
    pointer_buses = set()
    for base, peer, incoming, outgoing, msb in (
        ("engine/converters", "converter_clk", "to_core", "to_peer", 2),
        ("engine/controller", "peer_clk", "to_core", "to_peer", 2),
        ("engine/computer", "fx_clk", "from_fx3", "to_fx3", 4),
    ):
        for fifo, writer, reader in ((incoming, peer, "core"), (outgoing, "core", peer)):
            for side, launch, latch in (("w",writer,reader), ("r",reader,writer)):
                path = f"{base}/{fifo}/{side}"
                # The most significant bit shares the binary pointer flop.
                src = f"{path}gray_reg[{msb}:0]/C"
                dst = f"{path}1_reg[{msb}:0]/D"
                groups[launch, latch, src, dst] = "fifo_pointer"
                pointer_buses.add(path+"1_reg")
        if base != "engine/computer":

            groups[peer, "core", base+"/events_reg[2:0]/C", base+"/e1_reg[2:0]/D"] = "sticky_flags"
            groups[peer, "core", base+"/change_reg[2:0]/C", base+"/toggle1_reg[2:0]/D"] = "event_toggles"

    for side, launch, latch in (("w","net_rx","core"), ("r","core","net_rx")):
        path = f"front_rx/descriptors/{side}"
        groups[launch, latch, path+"gray_reg[1:0]/C", path+"1_reg[1:0]/D"] = "fifo_pointer"
        pointer_buses.add(path+"1_reg")
    found = []
    selectors = []
    for section in report.split("Source Clock: ")[1:]:
        clocks = re.match(r"(\S+)\s+Destination Clock: (\S+)", section)
        for line in section.splitlines():
            if re.match(r"^\s*\d+ +CDC-6 ", line):
                if not clocks or "2 Max Delay Datapath Only" not in " ".join(line.split()):
                    raise ValueError(f"Review synchronizer depth and delay constraint on {line}")
                found.append((*clocks.groups(), *line.split()[-2:]))
            elif re.match(r"^\s*\d+ +CDC-13 +Critical ", line):
                if not clocks:
                    raise ValueError("Missing clock names")
                selectors.append(clocks.groups())
    if set(found) != set(groups) or len(found) != len(groups):
        raise ValueError(f"Review multi-bit crossings: {sorted(set(found) ^ set(groups))}")
    if selectors:
        raise ValueError("Unexpected clock selector")

    # Check that all fourteen 4 ns skew budgets refer to the actual FIFO
    # synchronizers. A duplicated report row cannot replace a missing one.
    if re.findall(r"^Requirement: (\S+)", skew, re.M) != ["4.000ns"] * len(pointer_buses):
        raise ValueError("Unexpected FIFO skew limits")
    for label in ("Endpoint", "Reference"):
        buses = re.findall(rf"^ +{label} Destination: +(\S+)\[\d+\]/D *$", skew, re.M)
        if len(buses) != len(pointer_buses) or set(buses) != pointer_buses:
            raise ValueError(f"Check {label} FIFO skew coverage")
    return {"multibit": [{"from": a, "to": b, "source": c, "destination": d, "role": groups[a,b,c,d]}
                         for a,b,c,d in sorted(found)],
            "selector_clock_pairs": sorted([list(pair) for pair in selectors])}

def partial_inputs(coverage):
    """Require the exact asynchronously bounded ports in verbose check_timing."""
    expected = set("""AFE_FAULT_N AUDIO_PERMIT BROWNOUT_N CLOCK_LOCK CTRL_READY
        FX_ONLINE HOST_ALIVE HW_MUTE NET_INT_N NET_MDIO POWER_GOOD RAM_RWDS RESET
        SUP_CS_N SUP_MOSI SUP_SCK SYNC_IN THERM_TRIP_N WATCHDOG_OK""".split())
    expected.update(f"RAM_DQ{i}" for i in range(8))
    expected.update(f"{link}_{pin}" for link in ("LA","LB")
                    for pin in "INT_N MDIO RX_CLK RX_CTRL RX_D0 RX_D1 RX_D2 RX_D3".split())
    found = re.search(r"There are (\d+) input ports with partial input delay specified\.[^\n]*\n"
                      r"\s*([A-Z0-9_]+(?:\n[A-Z0-9_]+)*)", coverage)
    ports = found[2].splitlines() if found else []
    if not found or int(found[1]) != len(expected) or sorted(ports) != sorted(expected):
        raise ValueError(f"Review partial input delays: {sorted(set(ports) ^ expected)}")
    return sorted(ports)


def physical_checks(directory):
    skew = read(directory / "live_skew.rpt")
    slacks = re.findall(r"Slack \(MET\) *: *([0-9.]+)ns", skew)
    if len(slacks) != 14 or "VIOLATED" in skew:
        raise ValueError("Check the fourteen FIFO pointer crossings")

    def rules(name):
        text = read(directory / name)
        totals = {key: int(count) for key, count in re.findall(
            r"^\| +([\w-]+) +\| +Warning +\|[^|]+\| +(\d+) +\|", text, re.M)}
        if sum(totals.values()) != int(re.search(r"Checks found: +(\d+)", text)[1]):
            raise ValueError(f"Unexpected severity or entry in {name}")
        return totals

    drc = rules("live_drc.rpt")
    method = rules("live_methodology.rpt")
    if set(drc).intersection({"REQP-1839", "REQP-1840", "BUFC-1"}):
        raise ValueError("Review disconnected pad regressions")
    cdc = read(directory / "live_cdc.rpt")
    if re.search(r"CDC-\d+ +Critical", cdc):
        raise ValueError("Critical clock crossing needs review")
    return {"drc": drc, "methodology": method, "minimum_skew_slack_ns": min(map(float, slacks)),
            "crossings": crossing_groups(cdc, skew)}

def implementation_inputs(directory, root=ROOT):
    """Match the HDL and other inputs saved when this Vivado run began."""
    snapshot = directory / "build_inputs"
    files = {line.strip() for line in (root / "projects/vivado/live.f").read_text().splitlines() if line.strip()}
    files.update({
        "projects/vivado/live.f", "projects/vivado/c1_live.tcl",
        "experiments/power/betty_pd_guard.v", "constraints/vivado/c1-pins.xdc",
        "constraints/vivado/c1-live.xdc", "constraints/vivado/board_crossings.xdc",
        "constraints/vivado/fx3.xdc",

    })
    recorded = {p.relative_to(snapshot).as_posix() for p in snapshot.rglob("*") if p.is_file()}
    if files != recorded:
        raise ValueError(f"Missing or unexpected Vivado inputs: {sorted(files ^ recorded)}")
    digests = {}
    for path in sorted(files):
        contents = (snapshot / path).read_bytes()
        if contents != (root / path).read_bytes():
            raise ValueError(f"Vivado input changed since build: {path}")
        digests[path] = sha256(contents).hexdigest()
    return digests


def route_summary(directory, *, record_hold=False, xml=NETLIST):
    built = implementation_inputs(directory)
    summary = read(directory / "live_timing.rpt")
    route = read(directory / "live_route.rpt")
    log = read(directory / "run.log")
    reference = re.search(r"^BETTY synthesis checkpoint: (.+)$", log, re.M)
    reference_hash = sha256(Path(reference[1]).read_bytes()).hexdigest() if reference else None
    incremental = re.search(r"^BETTY incremental route reference: (.+)$", log, re.M)
    if reference and incremental:
        raise ValueError("Unexpected mix of restored synthesis and incremental implementation")
    if incremental and not re.search(r"^synth_design: Time ", log, re.M):
        raise ValueError("Missing fresh synthesis for incremental implementation")
    check(xml, directory / "live_io.rpt")
    area = resources(read(directory / "live_util.rpt"), TOP)
    if area["Bonded IOB"]["used"] != 116:
        raise ValueError("Reconcile all 116 assigned contacts against routed IOB usage")
    util = read(directory / "live_util.rpt")
    for resource, capacity in (("GTPE2_CHANNEL", 4), ("PCIE_2_1", 1)):
        assert re.search(rf"^\| +{resource} +\| +0 +\| +0 +\| +0 +\| +{capacity} +\|",util,re.M)
        area[resource] = {"used":0, "available":capacity}

    clocks = read(directory / "integrated_clocks.rpt")
    for name, period in CLOCK_NS.items():
        assert re.search(rf"^{name} +{period:.3f} ",clocks,re.M)
    overall = metrics(re.search(r"^ *WNS\(ns\) +TNS\(ns\).*\n.*\n([^\n]+)", summary, re.M)[1].split())
    checks = {k: int(n) for k, n in re.findall(r"checking (\w+) \((\d+)\)", summary)}
    partial = partial_inputs(read(directory / "live_coverage.rpt"))
    if not checks or {k:v for k,v in checks.items() if v} != {"partial_input_delay":len(partial)}:
        raise ValueError(f"Review timing exceptions and unconstrained paths: {checks}")


    counts = {item: int(re.search(r"# of " + item + r"\.*\s*:\s*(\d+)", route)[1])
              for item in ("routable nets", "fully routed nets", "nets with routing errors")}
    assert counts["routable nets"] == counts["fully routed nets"] > 0
    assert counts["nets with routing errors"] == 0
    timing_ok = all(row["failing"] == 0 and row["worst_ns"] >= 0 for row in overall.values())
    passed = bool(re.search(r"^PASS BETTY live mixer with FX3 USB audio$", log, re.M))
    if record_hold:
        # Accept only a completed, fully routed implementation that failed
        # our final setup/hold test. Never treat a partial run as evidence.
        assert not timing_ok and not passed and "Timing constraints are not met." in summary
        failure = re.search(r"^Live C1 (max|min) timing failure (-[0-9.]+)$", log, re.M)
        assert failure and float(failure[2]) == overall[{"max":"setup", "min":"hold"}[failure[1]]]["worst_ns"]
    else:
        assert passed and timing_ok and "All user specified timing constraints are met." in summary
    artifacts = {}


    if incremental:
        artifacts["incremental_reuse.rpt"] = sha256((directory / "incremental_reuse.rpt").read_bytes()).hexdigest()
    for name in ("live_timing.rpt", "live_drc.rpt", "live_cdc.rpt", "live_io.rpt", "live_util.rpt",
                 "live_route.rpt", "live_skew.rpt", "live_clocks.rpt", "live_methodology.rpt",
                 "live_coverage.rpt", "integrated_clocks.rpt", "route.dcp"):
        artifacts[name] = sha256((directory / name).read_bytes()).hexdigest()
    return {"top": TOP, "part": "xc7a200tfbg484-2", "tool": "Vivado 2025.2",
            "restored_synthesis_sha256": reference_hash,
            "incremental_reference_sha256": sha256(Path(incremental[1]).read_bytes()).hexdigest() if incremental else None,
            "build_inputs_sha256": built,
            "clock_ns": CLOCK_NS, "partial_input_ports": partial,
            "timing_met": timing_ok, "area": area, "timing": overall, "checks": checks, "route": counts,
            "review": physical_checks(directory), "artifacts_sha256": artifacts}


def main():
    if not __debug__:
        raise RuntimeError("Use Python with assertions enabled")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--capture", type=Path, help="completed Vivado output directory")
    ap.add_argument("--memory", type=Path, help="completed controller simulation directory")
    ap.add_argument("--xml", type=Path, default=NETLIST,
                    help="CORE netlist for pin verification (checked against the live MAIN carrier)")
    ap.add_argument("--record-hold", action="store_true",
                    help="record a completed failing route as timing evidence and return failure")
    args = ap.parse_args()
    if args.record_hold and not args.capture:
        ap.error("Use --record-hold with --capture")
    assert check(args.xml, None) == xdc.read_text()
    current = inputs()
    if args.capture:
        if not args.memory:
            ap.error("Use --memory with --capture")
        evidence = {
            "scope": "C3 FX3 computer audio and independent STM32 HOST. Provisional I/O windows.",
            "open": ["Review FX3 orientation, GPIF timing and board crossings",
                     "Physical clocks, levels and safety", "U33 cue circuit and load tests",
                     "Power delivery, USB enumeration and real host streaming",
                     "STM32 accessory stack", "LINK and NETWORK PHYs", "U6 DDR PHY"],

            "verified_netlist_sha256": sha256(args.xml.read_bytes()).hexdigest(),
            "source_sha256_lf": current,
            "tests": tests(args.memory),
            "implementation": route_summary(args.capture, record_hold=args.record_hold, xml=args.xml),
        }
        if args.record_hold:
            evidence["open"].insert(0, "Timing failed. Do not generate a bitstream.")
        REPORT.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf8")
    saved = json.loads(REPORT.read_text(encoding="utf8"))
    if saved["verified_netlist_sha256"] != sha256(args.xml.read_bytes()).hexdigest():
        raise ValueError("CORE netlist changed since the recorded implementation")
    if saved["source_sha256_lf"] != current:
        raise ValueError("Live sources changed. Repeat the affected checks before publishing.")
    print("Verified live C3 evidence", len(current), "source hashes and CORE interface")
    print("HOLD physical release. Review USB clock crossings, power and GPIF coverage.")
    implementation = saved["implementation"]
    if not implementation["timing_met"] or any(
            row["failing"] or row["worst_ns"] < 0 for row in implementation["timing"].values()):
        raise SystemExit("FAIL combined C1 timing. See usb-c3.json for the failing endpoints.")


if __name__ == "__main__":
    main()
