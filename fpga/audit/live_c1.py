# SPDX-License-Identifier: MIT
"""Create or verify the portable live C1 evidence against current source files."""

import argparse
import csv
import json
import re
from hashlib import sha256
from pathlib import Path

from c1 import check, xdc
from vivado_baseline import metrics, resources

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build/live"
REPORT = ROOT / "reports/audit/host-c1.json"
NETLIST = ROOT.parent / "hardware/studio/MAIN/netlist.xml"
TOP = "betty_c1_live"
LIVE = ("live", "room", "ring", "live_system", "live_c1", "show", "cut", "sai", "live_aux", "live_fifo")


def inputs():
    project = ROOT / "projects/vivado"
    files = [project / "live.f", project / "c1_live.tcl"]
    files.extend(ROOT / f for f in files[0].read_text().splitlines() if f)
    files.extend(ROOT / "constraints/vivado" / f for f in
                 ("c1-pins.xdc", "c1-live.xdc", "board_crossings.xdc", "pcie.xdc"))
    files.extend(ROOT / "simulation/live" / f"tb_{case}.v" for case in LIVE)
    files.extend(ROOT / name for name in (
        "audit/c1.py", "audit/live_c1.py", "audit/vivado_baseline.py",
        "projects/vivado/endpoint.tcl", "projects/vivado/betty_pcie_port.v",
        "projects/vivado/inspect_pcie.tcl",
        "contracts/gtp.csv", "scripts/pcie.sh",
        "scripts/eq_compare.sh", "audit/ae/strip_eq.v.ae", "simulation/live/tb_eq_compare.v",
        "contracts/physical-pins.csv", "scripts/live.sh", "scripts/verify_all.sh",
        "experiments/hyperram/check.ps1", "experiments/power/check.sh",
        "experiments/aux_phones/check.sh", "experiments/aux_phones/tb_aux_phones.v",
        "experiments/power/betty_pd_guard.v", "experiments/power/tb_pd.v",
        "experiments/power/tb_power.v", "experiments/power/tb_storage.v",
        "tests/regression/test_live.py", "tests/vectors/system.py", "tests/vectors/live.py",
        "reference_models/fixed_point/live.py", "reference_models/fixed_point/fabric.py",
        "experiments/hyperram/betty_hyperram.v", "experiments/hyperram/tb_burst.v",
        "experiments/hyperram/tb_hyperram.v",
    ))
    files.extend(ROOT.parent / "firmware" / name for name in (
        "stm32/pins/check_pins.py", "stm32/BETTY/Boot/Src/stm32h7rsxx_hal_msp.c",
        "stm32/Policy/live_spi.c", "stm32/Policy/live_spi.h",
        "stm32/Policy/front_status.h",
        "esp32/main/radio.c", "esp32/main/web_console.c", "esp32/main/web_console.h",
        "esp32/partitions.csv", "esp32/web_assets.py", "esp32/main/CMakeLists.txt", "esp32/CMakeLists.txt",
        "stm32/BETTY/Appli/Src/gpio.c", "stm32/BETTY/betty-sources.cmake", "stm32/Policy/update.h",
        "stm32/tests/live_spi.c", "stm32/BETTY/Appli/Src/main.c", "stm32/BETTY/Appli/Src/spi.c",
        "stm32/BETTY/Appli/Src/sai.c", "stm32/BETTY/BETTY.ioc", "stm32/verify-arm.cmake",
    ))
    files.extend(ROOT.parent / "protocol" / name for name in (
        "control-wire.cmake", "control_v1.proto", "control_wire.h", "control_wire.c",
        "generated/control_v1.pb.c", "generated/control_v1.pb.h",
    ))
    files.extend((ROOT.parent / "third_party/nanopb").glob("pb*.[ch]"))
    files.extend(ROOT / "scripts" / name for name in ("prepare.py", "verify.sh", "sim.sh"))
    for folder, suffixes in (("simulation", {".v", ".vh", ".f"}), ("rtl", {".v", ".vh"}),
                             ("tests", {".py"}), ("reference_models", {".py"})):
        files.extend(p for p in (ROOT / folder).rglob("*") if p.suffix in suffixes)
    files.extend(ROOT.parent / "firmware/stm32/Policy" / name for name in (
        "power_policy.c", "power_policy.h", "control.c", "control.h", "cooling.c", "cooling.h",
        "wav.c", "wav.h", "update.c", "usb_audio.c", "usb_audio.h",
    ))
    files.extend((ROOT.parent / "firmware/stm32/tests").glob("*.c"))
    files.extend(ROOT.parent / "software/BETTY-Audio" / name for name in (
        "src/pcie/betty_pcie.h", "tests/test_frames.c", "src/host.hpp", "tests/test_host.cpp",
        "src/pcie/transfers.hpp", "tests/test_transfers.cpp",
        "src/pcie/periods.hpp", "tests/test_periods.cpp", "tests/pcie-v1.txt",
        "tests/test_supervisor.cpp", "tests/pcie-grants.txt",
        "src/ethernet/udp.hpp", "src/ethernet/udp.cpp", "src/ethernet/session.hpp", "tests/test_udp.cpp",
        "src/usb/wasapi.hpp", "src/usb/wasapi.cpp", "src/usb/inspect.cpp",
        "src/usb/packets.hpp", "src/usb/session.hpp", "tests/test_wasapi.cpp",
        "src/usb/worker.hpp", "src/usb/worker.cpp", "tests/test_usb_worker.cpp",
        "src/usb/format.hpp", "tests/test_usb.cpp", "src/stream.hpp", "tests/test_stream.cpp",
        "src/channel_map.hpp", "CMakeLists.txt", "test.cmd",
        "src/ethernet/pcm.hpp", "tests/test_ethernet.cpp", "tests/compare_ethernet.py",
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
    for name, required in (
        ("spi", ("live SPI register codec",)),
        ("power", ("45 W fixed contracts: 15 V 3 A confirmation, 20 V 2.25 A denied",
                   "1024 mailbox states", "4096 powered masks", "PD guard synthesis",
                   "Main LR to drive", "power lease synthesis")),
        ("phones", ("aux_phones lanes=12", "system", "flex", "guard")),
    ):
        passes = lines(BUILD / (name + ".log"), "^PASS ")
        for word in required:
            if not any(word in item for item in passes):
                raise ValueError(f"Missing {word} in {name}")
        result[name] = passes
    for case, expected in (("top", ("PD limited", "native top", "live_c1")), ("stream", ("pcie ",))):
        data = lines(ROOT / "build/native" / (case+".log"), "^PASS ")
        assert len(data) == len(expected)
        assert all(line.startswith("PASS "+tag) for tag,line in zip(expected,data))
        if case == "stream" and not all(check in data[0] for check in (
                "768 FIFO wrap frames", "192 padding faults, 4 framing faults and recovery")):
            raise ValueError("Rerun the two-rate PCIe fault simulation")
        result["native_"+case] = data
    result["host_frames"] = lines(BUILD / "host_frames.log", "^PASS ")
    windows = lines(BUILD / "windows-audio.log", r"^(?:\d+: PASS |100% tests passed)")
    assert len(windows) == 14 and windows[-1] == "100% tests passed, 0 tests failed out of 14"
    for tag in ("4096 rack and native maps", "4096 RTL bytes", "PCIe transfer order", "Winsock BP1 loopback",
                "WASAPI 96 packet profiles", "Windows USB worker", "STM32 and PCIe RTL grant trace", "FPGA software reference"):
        assert any(tag in line for line in windows), tag
    actual = read(ROOT / "build/native/pcie-v1.txt")
    assert len(actual.splitlines()) == 512
    assert actual == read(ROOT.parent / "software/BETTY-Audio/tests/pcie-v1.txt")
    grants = read(ROOT / "build/native/pcie-grants.txt")
    assert len(grants.splitlines()) == 5
    assert grants == read(ROOT.parent / "software/BETTY-Audio/tests/pcie-grants.txt")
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
        ("native/audio", "userclk1", "from_pc", "to_pc", 6),
    ):
        for fifo, writer, reader in ((incoming, peer, "core"), (outgoing, "core", peer)):
            for side, launch, latch in (("w",writer,reader), ("r",reader,writer)):
                path = f"{base}/{fifo}/{side}"
                # The most significant bit shares the binary pointer flop.
                src = f"{path}gray_reg[{msb}:0]/C"
                dst = f"{path}1_reg[{msb}:0]/D"
                groups[launch, latch, src, dst] = "fifo_pointer"
                pointer_buses.add(path+"1_reg")
        if base == "native/audio":
            groups["core", peer, base+"/session_reg[15:0]/C", base+"/key0_reg[15:0]/D"] = "session"
            groups[peer, "core", base+"/link_report_reg[2:0]/C", base+"/report0_reg[2:0]/D"] = "host_status"
        else:
            groups[peer, "core", base+"/events_reg[2:0]/C", base+"/e1_reg[2:0]/D"] = "sticky_flags"
            groups[peer, "core", base+"/change_reg[2:0]/C", base+"/toggle1_reg[2:0]/D"] = "event_toggles"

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
                    raise ValueError("Missing PCIe clock names")
                selectors.append(clocks.groups())
    if set(found) != set(groups) or len(found) != len(groups):
        raise ValueError(f"Review multi-bit crossings: {sorted(set(found) ^ set(groups))}")
    expected = {(f"clk_{freq}mhz_mux_x0y0", "clk_250mhz_x0y0") for freq in (125,250)}
    if selectors and (set(selectors) != expected or len(selectors) != len(expected)):
        raise ValueError("Review PCIe clock selector launch and destination clocks")

    # Check that all twelve 4 ns skew budgets refer to the actual FIFO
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


def inspect_endpoint(path, clock, resets):
    """Compare implemented BEL polarities and preset drivers with the open IP findings."""
    rows = list(csv.DictReader(read(path).splitlines(), delimiter="\t"))
    lookup = {(r["kind"], r["pin"]): r for r in rows}
    if not rows or len(lookup) != len(rows):
        raise ValueError("Empty or duplicate PCIe probe data")

    def expect(kind, pin, **values):
        row = lookup.get((kind, pin))
        if not row or any(row.get(k) != v for k, v in values.items()):
            raise ValueError(f"Review PCIe probe {kind}.{pin}")
        return row

    mux = clock + "pclk_i1_bufgctrl.pclk_i1"
    select = clock + "pclk_sel_reg"
    for i in (0, 1):
        common = dict(cell=mux, primitive="BUFGCTRL", inverted="1'b0")
        expect("clock_mux", f"CE{i}", **common, net_type="POWER")
        expect("clock_mux", f"IGNORE{i}", **common, net_type="GROUND")
        expect("clock_mux", f"I{i}", **common, driver_primitive="MMCME2_ADV",
               driver=clock + f"mmcm_i/CLKOUT{i}")
        expect("clock_mux", f"S{i}", cell=mux, primitive="BUFGCTRL",
               inverted=f"1'b{1-i}", driver=select + "/Q", driver_primitive="FDRE")
    lane = clock.rstrip("/").rsplit("/", 1)[0] + "/pipe_lane[0].gtp_pipe_rate.gtp_pipe_rate_i/pclk_sel_reg"
    upstream = lane
    stages = [(f"sync{i}", clock + f"pclk_sel_reg{i}_reg[0]") for i in (1, 2)]
    for kind, cell in stages + [("select", select)]:
        expect(kind, "C", cell=cell, primitive="FDRE", driver=mux + "/O")
        expect(kind, "D", cell=cell, driver=upstream + "/Q")
        upstream = cell

    presets = {}
    for i, lut in enumerate(resets, 1):
        source = "user_reset" if lut.endswith("/user_reset_out_i_1") else "receive_fifo"
        size, init = (2, "4'hB") if source == "user_reset" else (3, "8'hFE")
        sink = expect(f"reset_sink{i}", "PRE", primitive="FDPE", driver=lut + "/O",
                      driver_primitive=f"LUT{size}", init=init)
        drivers = [expect(f"reset_lut{i}", f"I{j}", cell=lut)["driver"] for j in range(size)]
        if source == "user_reset" and (not drivers[0].endswith("/pl_received_hot_rst_q_reg/Q")
                                       or drivers[1] != "PCIE_PERST_N_IBUF_inst/O"):
            raise ValueError("Review hot reset and PERST# logic")
        presets[source] = {"inputs": drivers, "init": init, "destination": sink["cell"] + "/PRE"}
    return {"rate_request": lane, "selector": select, "inverted_select": "S0", "clock_enables": [1, 1],
            "ignore": [0, 0], "preset_drivers": presets}


def physical_checks(directory):
    skew = read(directory / "live_skew.rpt")
    slacks = re.findall(r"Slack \(MET\) *: *([0-9.]+)ns", skew)
    if len(slacks) != 12 or "VIOLATED" in skew:
        raise ValueError("Check the twelve FIFO pointer crossings")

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
    # Record the generated IP findings verbatim. Any other reset tree is a
    # regression. The review stays open even if all synchronous paths meet.
    prefix = "native/endpoint/inst/betty_xdma_pcie2_to_pcie3_wrapper_i/"
    reset_paths = re.findall(r"^LUT cell ([^,]+), with 2 or more inputs, drives asynchronous",
                             read(directory / "live_methodology.rpt"), re.M)
    known_resets = {
        prefix + "pcie2_ip_i/inst/inst/user_reset_out_i_1",
        prefix + "betty_xdma_axi_stream_intf_i/betty_xdma_rx_demux_i/tgt_brdg_fifo_inst/"
        "U0/inst_fifo_gen/gaxis_fifo.gaxisf.axisf/grf.rf/rstblk/gpregsm1.curr_fwft_state[1]_i_2",
    }
    if len(reset_paths) != method.get("LUTAR-1", 0) or set(reset_paths) - known_resets:
        raise ValueError("Review asynchronous control regression")
    crossing = read(directory / "live_cdc.rpt")
    identified = crossing_groups(crossing, skew)
    cdc = {key: {"severity": severity, "count": int(count)}
           for key, severity, count in re.findall(
               r"^(CDC-\d+) +(\w+) +(\d+) ", crossing, re.M)}
    # Refuse new critical paths, including those inside the generated IP.
    critical = [line.split() for line in crossing.splitlines()
                if re.match(r"^\s*\d+ +CDC-\d+ +Critical ", line)]
    clock = prefix + "pcie2_ip_i/inst/inst/gt_top_i/pipe_wrapper_i/pipe_clock_int.pipe_clock_i/"
    if (not cdc or len(critical) != sum(x["count"] for x in cdc.values() if x["severity"]=="Critical")
            or any(x[1]!="CDC-13" or x[-2:] != [clock+"pclk_sel_reg/C",
                                               clock+"pclk_i1_bufgctrl.pclk_i1/S1"]
                   for x in critical)):
        raise ValueError("Review critical or missing clock-domain crossings")
    coverage = read(directory / "live_coverage.rpt")
    ports = re.findall(r"^[A-Z][A-Z_0-9]+$", coverage, re.M)
    asynchronous = set("RESET HW_MUTE AUDIO_PERMIT CLOCK_LOCK POWER_GOOD BROWNOUT_N "
                       "AFE_FAULT_N THERM_TRIP_N WATCHDOG_OK CTRL_READY HOST_ALIVE SYNC_IN "
                       "SUP_CS_N SUP_MOSI SUP_SCK RAM_RWDS".split())
    asynchronous.update(f"RAM_DQ{i}" for i in range(8))
    asynchronous.update(f"{p}_{suffix}" for p in ("NET", "LA", "LB") for suffix in
                        ("INT_N", "MDIO", "RX_CLK", "RX_CTRL", "RX_D0", "RX_D1", "RX_D2", "RX_D3"))
    asynchronous.add("PCIE_PERST_N")
    gt_clock_pins = re.findall(r"^native/endpoint/\S+gtpe2_channel_i/(\w+)$", coverage, re.M)
    if set(gt_clock_pins) != {"PLL0CLK", "SIGVALIDCLK"}:
        raise ValueError("Review GTP pulse-width coverage")
    if set(ports) != asynchronous:
        raise ValueError("Unexpected partially constrained inputs")
    # Match the individual data bits in both directions. A count alone could
    # hide a new crossing in a controller or permission signal.
    destinations = re.findall(r"^\s*\d+ +CDC-15 +Warning .+? ([^ ]+/D) *$", crossing, re.M)
    expected = {f"engine/{bridge}/{register}_reg[{bit}]/D"
                for bridge in ("converters", "controller") for register in ("local_tx", "rx")
                for bit in range(384 if (bridge, register) == ("converters", "local_tx") else 288)}
    expected.update(f"native/audio/playback_reg[{bit}]/D" for bit in range(288))
    # PCIe word bits 32..39 are padding. Low bits 0..7 can carry a timestamp.
    expected.update(f"native/audio/cdata_reg[{bit}]/D" for bit in range(64)
                    if bit < 32 or bit >= 40)
    if set(destinations) != expected or len(destinations) != cdc["CDC-15"]["count"]:
        raise ValueError("Review enable-controlled FIFO crossing changes")
    if cdc.get("CDC-6", {}).get("count") != len(identified["multibit"]):
        raise ValueError("Incomplete multi-bit crossing report")
    probe = directory / "pcie_paths.tsv"
    return {"routed_pcie": inspect_endpoint(probe, clock, reset_paths) if probe.exists() else None,
            "fifo_skew_slack_ns": [float(s) for s in slacks], "crossing_groups": identified,
            "open_ip_resets": reset_paths, "open_ip_crossings": [x[-2:] for x in critical],
            "open_gtp_pulse_width": gt_clock_pins, "missing_input_delay": "PCIE_PERST_N",
            "drc_warnings": drc, "methodology_warnings": method, "cdc": cdc}


def implementation_inputs(directory, root=ROOT):
    """Match the HDL and other inputs saved when this Vivado run began."""
    snapshot = directory / "build_inputs"
    files = {line.strip() for line in (root / "projects/vivado/live.f").read_text().splitlines() if line.strip()}
    files.update({
        "projects/vivado/live.f", "projects/vivado/c1_live.tcl", "projects/vivado/endpoint.tcl",
        "experiments/power/betty_pd_guard.v", "rtl/audio_interfaces/pcie_audio.v",
        "projects/vivado/betty_pcie_port.v", "constraints/vivado/c1-pins.xdc",
        "constraints/vivado/c1-live.xdc", "constraints/vivado/board_crossings.xdc",
        "constraints/vivado/pcie.xdc", "build/pc/betty_xdma/betty_xdma.xci",
        "build/pc/betty_xdma/betty_xdma.dcp",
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
    assert area["Bonded IOB"]["used"] == 96
    util = read(directory / "live_util.rpt")
    for resource, capacity in (("GTPE2_CHANNEL", 4), ("PCIE_2_1", 1)):
        assert re.search(rf"^\| +{resource} +\| +1 +\| +1 +\| +0 +\| +{capacity} +\|",util,re.M)
        area[resource] = {"used":1, "available":capacity}
    clocks = read(directory / "integrated_clocks.rpt")
    for name, period in (("pcie_ref", 10), ("userclk1", 8), ("core", 8)):
        assert re.search(rf"^{name} +{period}\.000 ",clocks,re.M)
    overall = metrics(re.search(r"^ *WNS\(ns\) +TNS\(ns\).*\n.*\n([^\n]+)", summary, re.M)[1].split())
    checks = {k: int(n) for k, n in re.findall(r"checking (\w+) \((\d+)\)", summary)}
    assert {k:v for k,v in checks.items() if v} == {
        "partial_input_delay":48, "no_input_delay":1, "pulse_width_clock":2,
    }
    counts = {item: int(re.search(r"# of " + item + r"\.*\s*:\s*(\d+)", route)[1])
              for item in ("routable nets", "fully routed nets", "nets with routing errors")}
    assert counts["routable nets"] == counts["fully routed nets"] > 0
    assert counts["nets with routing errors"] == 0
    timing_ok = all(row["failing"] == 0 and row["worst_ns"] >= 0 for row in overall.values())
    passed = bool(re.search(r"^PASS BETTY live mixer with native PCIe$", log, re.M))
    if record_hold:
        # Accept only a completed, fully routed implementation that failed
        # our final setup/hold test. Never treat a partial run as evidence.
        assert not timing_ok and not passed and "Timing constraints are not met." in summary
        failure = re.search(r"^Live C1 (max|min) timing failure (-[0-9.]+)$", log, re.M)
        assert failure and float(failure[2]) == overall[{"max":"setup", "min":"hold"}[failure[1]]]["worst_ns"]
    else:
        assert passed and timing_ok and "All user specified timing constraints are met." in summary
    artifacts = {}
    if timing_ok or (directory / "pcie_paths.tsv").exists():
        artifacts["pcie_paths.tsv"] = sha256((directory / "pcie_paths.tsv").read_bytes()).hexdigest()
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
            "clock_ns": {"core": 8.0, "converter_clk": 40.690, "peer_clk": 40.690,
                         "pcie_ref": 10.0, "userclk1": 8.0},
            "timing_met": timing_ok, "area": area, "timing": overall, "checks": checks, "route": counts,
            "review": physical_checks(directory), "artifacts_sha256": artifacts}


def main():
    if not __debug__:
        raise RuntimeError("Use Python with assertions enabled")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--capture", type=Path, help="completed Vivado output directory")
    ap.add_argument("--memory", type=Path, help="completed controller simulation directory")
    ap.add_argument("--xml", type=Path, default=NETLIST,
                    help="MAIN netlist for pin verification (may be an unpublished Studio candidate)")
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
            "scope": "Combined C1 implementation with XDMA, PD guard and audio. Offline tests and provisional I/O windows.",
            "open": ["Generated PCIe clock switching and reset review, PERST# and GTP coverage",
                     "Physical clocks, levels and safety", "U33 cue circuit and load tests",
                     "Router, startup, power delivery, PCIe link and real host DMA",
                     "STM32 streaming and runtime grants", "LINK and NETWORK PHYs", "U6 DDR PHY"],
            "verified_netlist_sha256": sha256(args.xml.read_bytes()).hexdigest(),
            "source_sha256_lf": current,
            "tests": tests(args.memory),
            "implementation": route_summary(args.capture, record_hold=args.record_hold, xml=args.xml),
        }
        if args.record_hold:
            evidence["open"].insert(0, "Timing failed. Do not generate a bitstream.")
        REPORT.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf8")
    saved = json.loads(REPORT.read_text(encoding="utf8"))
    if saved["source_sha256_lf"] != current:
        raise ValueError("Live sources changed. Repeat the affected checks before publishing.")
    print("Verified live C1 evidence", len(current), "source hashes and C1 interface")
    print("HOLD physical release. Review generated IP clock/reset paths, GTP and PERST# coverage.")
    implementation = saved["implementation"]
    if not implementation["timing_met"] or any(
            row["failing"] or row["worst_ns"] < 0 for row in implementation["timing"].values()):
        raise SystemExit("FAIL combined C1 timing. See host-c1.json for the failing endpoints.")


if __name__ == "__main__":
    main()
