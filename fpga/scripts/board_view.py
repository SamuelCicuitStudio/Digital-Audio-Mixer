# SPDX-License-Identifier: MIT
"""Check the internal contract against the integrated source and refresh offline viewer data."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
REVISION = "AE"
sys.path.insert(0, str(BASE / "audit"))
from ae_source import source

TOP = source(BASE / "rtl/top/betty_system.v")
CONTRACT = BASE / "contracts/betty-system-v0.1.json"
UI = BASE / "board-ui"
OUT = UI / "js/generated/board-data.js"
LOGO = UI / "assets/brand/betty.svg"
BRAND = BASE.parent / "mechanical/labels/Betty.svg"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def check_ports(text, spec):
    # Accept the present ANSI Verilog-2001 declarations. Fail closed on other syntax.
    block = re.search(r"\bmodule\s+betty_system\s*\((.*?)\)\s*;", text, re.DOTALL)
    if not block or spec["top"] != "betty_system" or spec["physical_assignments"]:
        raise ValueError("Unexpected top or physical assignments")
    found = {}
    direction = None
    for part in block[1].split(","):
        matched = re.fullmatch(
            r"(?:(input|output)\s+(?:wire|reg)\s+(?:\[(\d+):0\]\s*)?)?(\w+)",
            part.strip(),
        )
        if not matched or (matched[1] is None and not direction):
            raise ValueError(part)
        if matched[1]:
            direction, width = matched[1], int(matched[2] or "0") + 1
        key = matched[3]
        if key in found:
            raise ValueError(key)
        found[key] = (direction, width)
    expected = {}
    for group in spec["groups"]:
        for port in group["ports"]:
            key = port["name"]
            if key in expected or group["clock"] not in spec["test_period_ns"]:
                raise ValueError(key)
            expected[key] = (port["direction"], port["bits"])
    if expected != found:
        raise ValueError(f"Port mismatch {expected.items() ^ found.items()}")
    return len(found), sum(w for _, w in found.values())


def check_clocks(text, spec):
    lines = [s.split("#")[0].strip() for s in text.splitlines()]
    clocks, periods = {}, {}
    for line in filter(None, lines):
        net = re.fullmatch(r'NET "(\w+)" TNM_NET = "(\w+)";', line)
        period = re.fullmatch(
            r'TIMESPEC "TS_(\w+)" = PERIOD "\1" (\d+) ns HIGH 50%;', line
        )
        if net and net[2] not in clocks:
            clocks[net[2]] = net[1]
        elif period and period[1] not in periods:
            periods[period[1]] = int(period[2])
        else:
            raise ValueError(f"Review new constraint {line}")
    if (
        clocks.keys() != periods.keys()
        or len(clocks) != len(spec["test_period_ns"])
        or {clk: periods[k] for k, clk in clocks.items()} != spec["test_period_ns"]
    ):
        raise ValueError("Review internal clocks")


def check_banks(board, spec):
    banks = board["banks"]
    groups = {g["id"]: g for g in spec["groups"]}
    if (
        len(groups) != len(spec["groups"])
        or banks.keys() != spec["budget_owners"].keys()
    ):
        raise ValueError("Duplicate group or missing bank")
    owners = {k: set() for k in groups}
    base = total = capacity = free = 0
    for key, bank in banks.items():
        count = 0
        for item, name in zip(bank["uses"], spec["budget_owners"][key], strict=True):
            owners[name].add(key)
            count += item["pads"]
            if name != "ddr":
                base += item["pads"]
        if (
            count != bank["pads"]
            or count + bank["paired_clock_guards"] + bank["remaining"]
            != bank["available"]
        ):
            raise ValueError(key)
        total += count
        capacity += bank["available"]
        free += bank["remaining"]
    if (base, total, capacity, free) != (
        board["pads_without_memory"],
        board["pads_with_memory"],
        285,
        board["remaining_after_clock_pair_guards"],
    ):
        raise ValueError("Package budget changed")
    if any(set(groups[k]["study_banks"]) != values for k, values in owners.items()):
        raise ValueError("Feature and bank mismatch")


def render():
    spec = read(CONTRACT)
    board = read(BASE / "reports/audit/board.json")
    tested = read(BASE / f"reports/audit/regression-{REVISION}.json")
    timing = read(BASE / "reports/audit/baseline-timing.json")
    count, bits = check_ports(TOP.read_text(), spec)
    check_clocks((BASE / "constraints/ise/system.ucf").read_text(), spec)
    check_banks(board, spec)
    for name in (BASE / "simulation/system.f").read_text().splitlines():
        if (
            name.startswith("rtl/")
            and hashlib.sha256(source(BASE / name).read_bytes()).hexdigest()
            != tested["sha256"][name]
        ):
            raise ValueError(f"Refresh evidence for {name}")
    ports = read(BASE / f"reports/audit/port-map-{REVISION}.json")
    if set(ports["ports"]) != {p["name"] for g in spec["groups"] for p in g["ports"]}:
        raise ValueError("Stale logical connections")
    for path, digest in ports["source_sha256"].items():
        if hashlib.sha256(source(BASE / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Update Yosys connectivity for {path}")
    data = {
        "connections": ports["ports"],
        "spec": spec,
        "board": board,
        "ports": count,
        "bits": bits,
        "benches": tested["bench_count"],
        "tested_revision": REVISION,
        "original_setup": timing["periods"]["TS_core_clk"]["setup"]["slack_ns"],
    }
    # A classic script keeps local file URLs usable without fetch or a server.
    header = (
        "// Generated by fpga/scripts/board_view.py. Edit the contract or evidence.\n"
    )
    return (
        header
        + "window.BettyData = "
        + json.dumps(data, ensure_ascii=False, indent=2)
        + ";\n"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    payload = render().encode("utf8")
    if args.check:
        if OUT.read_bytes() != payload or LOGO.read_text(
            encoding="utf8"
        ) != BRAND.read_text(encoding="utf8"):
            raise SystemExit("Stale board explorer. Run python scripts/board_view.py")
    else:
        OUT.write_bytes(payload)
        LOGO.write_text(BRAND.read_text(encoding="utf8"), encoding="utf8", newline="\n")
    print("PASS board explorer", len(payload))
