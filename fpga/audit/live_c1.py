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
REPORT = ROOT / "reports/audit/live-c1.json"
NETLIST = ROOT.parent / "hardware/studio/MAIN/netlist.xml"
TOP = "betty_c1_live"
LIVE = ("live", "room", "ring", "live_system", "live_c1", "show", "cut", "sai", "live_aux", "live_fifo")


def inputs():
    project = ROOT / "projects/vivado"
    files = [project / "live.f", project / "c1_live.tcl"]
    files.extend(ROOT / f for f in files[0].read_text().splitlines() if f)
    files.extend(ROOT / "constraints/vivado" / f for f in
                 ("c1-pins.xdc", "c1-live.xdc", "board_crossings.xdc"))
    files.extend(ROOT / "simulation/live" / f"tb_{case}.v" for case in LIVE)
    files.extend(ROOT / name for name in (
        "audit/c1.py", "audit/live_c1.py", "audit/vivado_baseline.py",
        "contracts/physical-pins.csv", "scripts/live.sh", "scripts/verify_all.sh",
        "experiments/hyperram/check.ps1", "experiments/power/check.sh",
        "experiments/aux_phones/check.sh", "experiments/aux_phones/tb_aux_phones.v",
        "experiments/power/tb_power.v", "experiments/power/tb_storage.v",
        "tests/regression/test_live.py", "tests/vectors/system.py", "tests/vectors/live.py",
        "reference_models/fixed_point/live.py", "reference_models/fixed_point/fabric.py",
        "experiments/hyperram/betty_hyperram.v", "experiments/hyperram/tb_burst.v",
        "experiments/hyperram/tb_hyperram.v",
    ))
    files.extend(ROOT.parent / "firmware" / name for name in (
        "check_pins.py", "stm32/Policy/live_spi.c", "stm32/Policy/live_spi.h",
        "tests/live_spi.c", "stm32/BETTY/Appli/Src/main.c", "stm32/BETTY/Appli/Src/spi.c",
        "stm32/BETTY/Appli/Src/sai.c", "stm32/BETTY/BETTY.ioc", "verify-arm.cmake",
    ))
    files.extend(ROOT / "scripts" / name for name in ("prepare.py", "verify.sh", "sim.sh"))
    for folder, suffixes in (("simulation", {".v", ".vh", ".f"}), ("rtl", {".v", ".vh"}),
                             ("tests", {".py"}), ("reference_models", {".py"})):
        files.extend(p for p in (ROOT / folder).rglob("*") if p.suffix in suffixes)
    files.extend(ROOT.parent / "firmware/stm32/Policy" / name for name in (
        "power_policy.c", "control.c", "cooling.c", "wav.c", "update.c",
    ))
    files.extend((ROOT.parent / "firmware/tests").glob("*.c"))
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
    for name, required in (
        ("spi", ("live SPI register codec",)),
        ("power", ("1024 mailbox states", "Main LR to drive", "power lease synthesis")),
        ("aux", ("aux_phones lanes=12", "system", "flex", "guard")),
    ):
        passes = lines(BUILD / (name + ".log"), "^PASS ")
        for word in required:
            if not any(word in item for item in passes):
                raise ValueError(f"Missing {word} in {name}")
        result[name] = passes
    for case in ("tb_hyperram", "tb_variable", "tb_burst"):
        result[case] = lines(memory / (case + ".sim.log"), "^(PASS |SERVICE )")
        assert result[case][-1].startswith("PASS ")
    return result


def physical_checks(directory):
    skew = read(directory / "live_skew.rpt")
    slacks = re.findall(r"Slack \(MET\) *: *([0-9.]+)ns", skew)
    if len(slacks) != 8 or "VIOLATED" in skew:
        raise ValueError("Check the eight FIFO pointer crossings")

    def rules(name):
        text = read(directory / name)
        totals = {key: int(count) for key, count in re.findall(
            r"^\| +([\w-]+) +\| +Warning +\|[^|]+\| +(\d+) +\|", text, re.M)}
        if sum(totals.values()) != int(re.search(r"Checks found: +(\d+)", text)[1]):
            raise ValueError(f"Unexpected severity or entry in {name}")
        return totals

    drc = rules("live_drc.rpt")
    method = rules("live_methodology.rpt")
    if set(drc).intersection({"REQP-1839", "REQP-1840", "BUFC-1"}) or "LUTAR-1" in method:
        raise ValueError("Review asynchronous control or disconnected pad regressions")
    crossing = read(directory / "live_cdc.rpt")
    cdc = {key: {"severity": severity, "count": int(count)}
           for key, severity, count in re.findall(
               r"^(CDC-\d+) +(\w+) +(\d+) ", crossing, re.M)}
    if not cdc or any(row["severity"] == "Critical" for row in cdc.values()):
        raise ValueError("Review critical or missing clock-domain crossings")
    coverage = read(directory / "live_coverage.rpt")
    ports = re.findall(r"^[A-Z][A-Z_0-9]+$", coverage, re.M)
    asynchronous = set("RESET HW_MUTE AUDIO_PERMIT CLOCK_LOCK POWER_GOOD BROWNOUT_N "
                       "AFE_FAULT_N THERM_TRIP_N WATCHDOG_OK CTRL_READY HOST_ALIVE SYNC_IN "
                       "SUP_CS_N SUP_MOSI SUP_SCK RAM_RWDS".split())
    asynchronous.update(f"RAM_DQ{i}" for i in range(8))
    asynchronous.update(f"{p}_{suffix}" for p in ("NET", "LA", "LB") for suffix in
                        ("INT_N", "MDIO", "RX_CLK", "RX_CTRL", "RX_D0", "RX_D1", "RX_D2", "RX_D3"))
    if set(ports) != asynchronous:
        raise ValueError("Unexpected partially constrained inputs")
    # Match the individual data bits in both directions. A count alone could
    # hide a new crossing in a controller or permission signal.
    destinations = re.findall(r"^\s*\d+ +CDC-15 +Warning .+? ([^ ]+/D) *$", crossing, re.M)
    expected = {f"engine/{bridge}/{register}_reg[{bit}]/D"
                for bridge in ("converters", "controller") for register in ("local_tx", "rx")
                for bit in range(384 if (bridge, register) == ("converters", "local_tx") else 288)}
    if set(destinations) != expected or len(destinations) != cdc["CDC-15"]["count"]:
        raise ValueError("Review enable-controlled FIFO crossing changes")
    return {"fifo_skew_slack_ns": [float(s) for s in slacks],
            "drc_warnings": drc, "methodology_warnings": method, "cdc": cdc}


def route_summary(directory):
    summary = read(directory / "live_timing.rpt")
    route = read(directory / "live_route.rpt")
    log = read(directory / "run.log")
    check(NETLIST, directory / "live_io.rpt")
    area = resources(read(directory / "live_util.rpt"), TOP)
    assert area["Bonded IOB"]["used"] == 95
    overall = metrics(re.search(r"^ *WNS\(ns\) +TNS\(ns\).*\n.*\n([^\n]+)", summary, re.M)[1].split())
    checks = {k: int(n) for k, n in re.findall(r"checking (\w+) \((\d+)\)", summary)}
    assert checks["partial_input_delay"] == 48
    assert all(n == 0 for name, n in checks.items() if name != "partial_input_delay")
    counts = {item: int(re.search(r"# of " + item + r"\.*\s*:\s*(\d+)", route)[1])
              for item in ("routable nets", "fully routed nets", "nets with routing errors")}
    assert counts["routable nets"] == counts["fully routed nets"] > 0
    assert counts["nets with routing errors"] == 0
    assert re.search(r"^PASS C1 live local route$", log, re.M)
    assert all(row["failing"] == 0 and row["worst_ns"] >= 0 for row in overall.values())
    assert "All user specified timing constraints are met." in summary
    artifacts = {}
    for name in ("live_timing.rpt", "live_drc.rpt", "live_cdc.rpt", "live_io.rpt", "live_util.rpt",
                 "live_route.rpt", "live_skew.rpt", "live_clocks.rpt", "live_methodology.rpt",
                 "live_coverage.rpt", "route.dcp"):
        artifacts[name] = sha256((directory / name).read_bytes()).hexdigest()
    return {"top": TOP, "part": "xc7a200tfbg484-2", "tool": "Vivado 2025.2",
            "clock_ns": {"core": 8.0, "converter_clk": 40.690, "peer_clk": 40.690},
            "area": area, "timing": overall, "checks": checks, "route": counts,
            "review": physical_checks(directory), "artifacts_sha256": artifacts}


def main():
    if not __debug__:
        raise RuntimeError("Use Python with assertions enabled")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--capture", type=Path, help="completed Vivado output directory")
    ap.add_argument("--memory", type=Path, help="completed controller simulation directory")
    args = ap.parse_args()
    assert check(NETLIST, None) == xdc.read_text()
    current = inputs()
    if args.capture:
        if not args.memory:
            ap.error("Use --memory with --capture")
        evidence = {
            "scope": "Local C1 only. Simulated soundcheck, offline builds and proposed I/O windows.",
            "open": ["Physical clocks, levels and safety", "U33 cue circuit and load tests",
                     "STM32 streaming and runtime grants", "LINK and NETWORK PHYs", "U6 DDR PHY"],
            "source_sha256_lf": current,
            "tests": tests(args.memory),
            "implementation": route_summary(args.capture),
        }
        REPORT.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf8")
    saved = json.loads(REPORT.read_text(encoding="utf8"))
    if saved["source_sha256_lf"] != current:
        raise ValueError("Live sources changed. Repeat the affected checks before publishing.")
    print("PASS live C1 evidence", len(current), "source hashes and C1 interface")


if __name__ == "__main__":
    main()
