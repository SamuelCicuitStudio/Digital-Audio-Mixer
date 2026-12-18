# SPDX-License-Identifier: MIT
"""Validate a fixed AE route and the independent phase evaluation."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import prototype
import vivado_baseline as base


def require(condition, message):
    if not condition:
        raise ValueError(message)


def classify(text):
    """Fail on a new crossing, including any payload leaving its FIFO path."""
    counts, lanes = Counter(), Counter()
    destinations = set()
    for line in text.splitlines():
        if not re.match(r"^\s*\d+\s+CDC-", line):
            continue
        parts = line.split()
        rule, source, sink = parts[1], parts[-2], parts[-1]
        counts[rule] += 1
        if rule in {"CDC-1", "CDC-10", "CDC-15"}:
            b = re.fullmatch(r"engine/(controller|converters)/(to_core|to_peer)/storage_reg_.*/CLK", source)
            require(b, source)
            bridge, direction = b.groups()
            target = "serial/transmit_reg" if direction == "to_peer" else "rx_reg"
            require(re.fullmatch(rf"engine/{bridge}/{target}\[\d+\]/D", sink), sink)
            require(sink not in destinations, sink)
            destinations.add(sink)
            lanes[f"{bridge}/{direction}"] += 1
        elif rule == "CDC-9":
            require(re.fullmatch(r"engine/(controller|converters)/(bsync|count_sync)/chain_reg\[0\]/PRE", sink), sink)
        elif rule in {"CDC-3", "CDC-6"}:
            require(re.fullmatch(r"engine/(controller|converters)/((to_core|to_peer)/[wr]1|e1|toggle1)_reg\[[0-3:]+\]/D", sink), sink)
        else:
            raise ValueError(line)
    require(counts == {"CDC-1": 620, "CDC-10": 4, "CDC-15": 576,
                       "CDC-6": 12, "CDC-3": 8, "CDC-9": 4}, counts)
    require(lanes == {"controller/to_core": 288, "controller/to_peer": 288,
                      "converters/to_core": 288, "converters/to_peer": 336}, lanes)
    return {"raw_rules": dict(counts), "payload_paths": dict(lanes),
            "scope": "Independent-clock structural classification. No waivers or physical MTBF claim."}


def evaluate(folder):
    def read(name):
        return (folder / name).read_text(errors="replace")

    parent = base.summarize(folder.parent, True, "AE")
    profile = base.ROOT / "constraints/vivado/peer.xdc"
    inputs = [folder.parent / "route.dcp", profile,
              *(base.PROJECT / name for name in ("step.tcl", "peer.tcl", "report.tcl"))]
    expected = [base.digest(p) for p in inputs]
    require([entry["Hash"].lower() for entry in json.loads(read("inputs.json"))] == expected, "provenance")
    require(base.digest(folder / "peer.xdc") == base.digest(profile), "peer constraints")
    for stage, name in (("peer", "route.dcp"), ("report", "timing.rpt")):
        require(read(stage + ".sha256").strip() == base.digest(folder / name), name)
        log = read(stage + ".log")
        require(f"BETTY complete {stage} seconds=" in log and "ERROR:" not in log, stage)
    timing = base.timing(read("timing.rpt"), bounded=True)
    require(not any(timing["checks"].values()), timing["checks"])
    require(all(c["failing"] == 0 for c in timing["overall"].values()), "timing")
    require(all(c["max_datapath"]["failing"] == 0 for c in timing["between_clocks"].values()), "CDC delay")
    require(parent["post_route"]["timing"]["between_clocks"] == timing["between_clocks"], "changed CDC")
    require(read("route_status.rpt") == (folder.parent / "route_status.rpt").read_text(), "changed route")
    io = prototype.verify(folder / "io.rpt")
    ranges = {}
    for direction in ("in", "out"):
        expected_ports = {row["port"] for row in prototype.rows("prototype.csv")
                          if row["direction"] == direction + "put" and row["port"] not in prototype.CLOCKS}
        for bound in ("min", "max"):
            key = direction + "_" + bound
            records = [row.split("\t") for row in read(key + ".tsv").splitlines()]
            require({row[int(direction == "out")] for row in records} == expected_ports, key)
            slack = min(float(row[2]) for row in records)
            require(slack >= 0, key)
            ranges[key] = {"ports": len(expected_ports), "worst_ns": slack}
    skew = re.findall(r"^\s+(?:Slow|Fast)\s+4\.000\s+(\S+)\s+(\S+)\s*$", read("skew.rpt"), re.M)
    require(len(skew) == 8 and all(float(s) >= 0 for _, s in skew), skew)
    coverage = re.findall(r"^\d+ +Max Delay Datapath Only +max_dpo=7 .*? +100\.00 +100\.00 *$", read("exceptions.rpt"), re.M)
    require(len(coverage) == 4, "exception coverage")
    notices = {}
    for report in ("drc", "methodology"):
        raw = read(report + ".rpt")
        require(not re.search(r"\|\s*(Critical Warning|Error)\s*\|", raw, re.I), report)
        notices[report] = {rule: int(count) for rule, count in re.findall(
            r"^\| +([A-Z0-9]+-\d+) +\| +Warning +\|[^|]+\| +(\d+) +\|", raw, re.M)}
    return {
        "scope": "AE routed checkpoint with parallel peer phase 2.50 ns +/-0.10 ns. Proposed board contract only.",
        "top": parent["top"], "part": parent["part"], "clocks": base.clock_check(read("clocks.rpt")),
        "sha256": dict(zip(["parent_route", "peer.xdc", "step.tcl", "peer.tcl", "report.tcl"], expected)),
        "checkpoint_sha256": base.digest(folder / "route.dcp"),
        "timing_report_sha256": base.digest(folder / "timing.rpt"),
        "routing": parent["routing"], "timing": timing, "pins_by_bank": io, "external": ranges,
        "gray_bus_skew_ns": [float(t) for t, _ in skew],
        "cdc": classify(read("cdc_independent.rpt")), "warnings": notices,
    }


if __name__ == "__main__":
    result = evaluate(Path(sys.argv[1]))
    Path(sys.argv[2]).write_bytes((json.dumps(result, indent=2) + "\n").encode())
    print("PASS assessed phase", result["external"], result["warnings"])
