# SPDX-License-Identifier: MIT
"""Verify a placed or fully routed BETTY build and export a portable summary."""

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "projects/vivado"
PART = "xc7a200tfbg484-2"
CLOCKS = {
    "core_clk": ("clk", 8),
    "converter_clk": ("adc_clk", 20),
    "peer_clk": ("usb_clk", 20),
}
STAGES = ("project", "synth", "opt", "place", "inspect")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def match(pattern, text):
    found = re.search(pattern, text, re.MULTILINE)
    if not found:
        raise ValueError(f"Missing evidence: {pattern}")
    return found


def check_sources(folder, revision="AB"):
    manifest = json.loads((folder / "inputs.json").read_bytes())
    reference = json.loads(
        (ROOT / f"reports/audit/regression-{revision}.json").read_bytes()
    )["sha256"]
    source_list = "simulation/system.f"
    rtl = [
        s
        for s in (folder / "inputs" / source_list).read_text().splitlines()
        if s.startswith("rtl/")
    ]
    ucf, xdc = "constraints/ise/system.ucf", "constraints/vivado/system.xdc"
    profile = {
        "constraints/vivado/" + name
        for name in ("prototype.xdc", "prototype.csv", "interfaces.xdc", "crossings.xdc")
    } if revision == "AC" else set()
    if revision in ("AD", "AE"):
        profile = {
            "projects/vivado/betty_prototype.v",
            "constraints/vivado/prototype.xdc",
            "constraints/vivado/prototype.csv",
            "constraints/vivado/registered.xdc",
            "constraints/vivado/board_crossings.xdc",
        }
    if len(set(rtl)) != 31 or set(manifest) != {*rtl, source_list, ucf, xdc, *profile}:
        raise ValueError("Unexpected integrated manifest")
    for name, sha in manifest.items():
        if sha != digest(folder / "inputs" / name):
            raise ValueError(f"Source mismatch: {name}")
        # Resume and audit frozen runs independently of later working RTL.
        expected = digest(ROOT / name) if name in {ucf, xdc, *profile} else reference[name]
        if revision == "AD" and name in profile:
            expected = json.loads((ROOT / "reports/audit/vivado-AD.json").read_bytes())["inputs"][name]
        if sha != expected:
            raise ValueError(f"Not revision {revision}: {name}")
    return manifest


def clock_check(text):
    entries = re.findall(
        r"^(\w+)\s+([\d.]+)\s+\{([\d.]+) ([\d.]+)\}\s+P\s+\{(\w+)\}", text, re.M
    )
    actual = {name: (pin, float(period)) for name, period, _, _, pin in entries}
    if (
        actual != CLOCKS
        or len(entries) != 3
        or any(
            float(lo) != 0 or 2 * float(hi) != float(period)
            for _, period, lo, hi, _ in entries
        )
    ):
        raise ValueError("Unexpected clocks, waveform or ports")
    return {
        name: {"port": pin, "period_ns": period}
        for name, (pin, period) in actual.items()
    }


def stage(folder, name, revision="AB"):
    artifact = {
        "report": "timing.rpt",
        "project": "gui/betty.xpr",
        "inspect": "place_core_max.tsv",
    }.get(name, name + ".dcp")
    sha = (folder / f"{name}.sha256").read_text().strip().lower()
    if sha != digest(folder / artifact):
        raise ValueError(f"Changed {artifact}")
    scripts = json.loads((folder / f"{name}.scripts.json").read_bytes())
    action = name
    alternate = {"place": "spread", "route": "explore"}.get(name)
    if alternate and scripts and scripts[-1]["Hash"].lower() == digest(PROJECT / f"{alternate}.tcl"):
        action = alternate
    if revision == "AC":
        action = {"opt": "pinned", "place": "spread", "route": "pinroute"}.get(name, name)
    if revision in ("AD", "AE"):
        action = {"project": "board_project", "synth": "board_synth", "opt": "board_opt",
                  "place": "spread", "route": "pinroute"}.get(name, name)
    sources = ["step", action]
    if action == "pinroute":
        sources.append("explore")
    if [row["Hash"].lower() for row in scripts] != [
        digest(PROJECT / f"{s}.tcl") for s in sources
    ]:
        raise ValueError(f"Changed Tcl for {name}")
    text = (folder / f"{name}.log").read_text(errors="replace")
    match(r"^.*Vivado v2025\.2 \(64-bit\)", text)
    match(r"SW Build 6299465\b", text)
    threads = match(
        rf"^BETTY begin {action} part={PART} top=betty_system threads=([1-8])$", text
    )[1]
    seconds = match(rf"^BETTY complete {action} seconds=(\d+)$", text)[1]
    data = {
        "threads": int(threads),
        "stage_seconds": int(seconds),
        "artifact_sha256": sha,
    }
    if action != name:
        data["strategy"] = action
    if action == "spread":
        t = match(
            r"^phys_opt_design: Time \(s\): cpu = .*? ; elapsed = (\d+):(\d+):([\d.]+) \. Memory",
            text,
        )
        data["physical_optimization_seconds"] = int(t[1]) * 3600 + int(t[2]) * 60 + float(t[3])
    if name in ("synth", "opt", "place", "route"):
        t = match(
            rf"^{name}_design: Time \(s\): cpu = .*? ; elapsed = (\d+):(\d+):([\d.]+) \. Memory",
            text,
        )
        data["command_seconds"] = int(t[1]) * 3600 + int(t[2]) * 60 + float(t[3])
    if name == "synth":
        t = match(
            r"(\d+) Warnings, (\d+) Critical Warnings and (\d+) Errors encountered",
            text,
        )
        data.update(warnings=int(t[1]), critical_warnings=int(t[2]), errors=int(t[3]))
    return data


def resources(text, top="betty_system"):
    match(rf"^\| Device\s+: {PART}\s*$", text)
    match(rf"^\| Design\s+: {top}\s*$", text)
    result = {}
    for row in text.splitlines():
        fields = [s.strip() for s in row.split("|")]
        if len(fields) < 8:
            continue
        label = fields[1].rstrip("*")
        if label in (
            "Slice LUTs",
            "Slice Registers",
            "Slice",
            "Block RAM Tile",
            "DSPs",
            "Bonded IOB",
            "BUFGCTRL",
        ):
            result[label] = {"used": float(fields[2]), "available": int(fields[-3])}
    if (
        not {"Slice LUTs", "Slice Registers", "Block RAM Tile", "DSPs", "Bonded IOB"}
        <= result.keys()
    ):
        raise ValueError("Incomplete utilization report")
    return result


def rx_proof(log):
    outcomes = re.findall(r"^SAT proof finished .*: (\w+)!", log, re.M)
    if outcomes != ["SUCCESS"] * 4 + ["FAIL"] or "End of script." not in log:
        raise ValueError(
            "Incomplete reset/induction checks or missing negative control"
        )
    return {
        "tool": match(r"^Yosys [^\n]+", log)[0],
        "reset": "pass",
        "inductive_cases": 3,
        "arbitrary_initial_state": "counterexample",
        "script_sha256": digest(ROOT / "audit/rx_control_ram.ys"),
    }


def metrics(values, datapath=False):
    if len(values) not in ((4,) if datapath else (8, 12)):
        raise ValueError("Missing timing columns")
    result = {}
    for i, group in enumerate(("setup", "hold", "pulse_width")[: len(values) // 4]):
        slack, total, failing, count = values[4 * i : 4 * i + 4]
        if (float(slack) < 0) != (int(failing) > 0) or not 0 <= int(failing) <= int(
            count
        ):
            raise ValueError(f"Inconsistent {group} results")
        result[group] = dict(
            worst_ns=float(slack),
            total_negative_ns=float(total),
            failing=int(failing),
            endpoints=int(count),
        )
    return result


def timing(text, bounded=False):
    """Keep inter-clock groups separate. One endpoint may occur in multiple groups."""
    summary = match(r"^ *WNS\(ns\) +TNS\(ns\).*\n.*\n([^\n]+)", text)
    intra = re.findall(r"^(\w+_clk) +(-?[\d.]+ +[^\n]+)", text, re.M)
    inter = re.findall(r"^(\w+_clk) +(\w+_clk) +(-?[\d.]+ +[^\n]+)", text, re.M)
    clocks = {k: metrics(row.split()) for k, row in intra}
    pairs = {}
    for src, dst, row in inter:
        result = metrics(row.split(), datapath=bounded)
        if bounded:
            result = {"max_datapath": result["setup"]}
        pairs[f"{src} to {dst}"] = result
    if clocks.keys() != CLOCKS.keys() or len(intra) != 3 or len(pairs) != 4:
        raise ValueError("Expected three intra-clock groups and four pairs")
    checks = {
        key: int(num) for key, num in re.findall(r"checking (\w+) \((\d+)\)", text)
    }
    if (
        not {
            "no_clock",
            "unconstrained_internal_endpoints",
            "no_input_delay",
            "no_output_delay",
        }
        <= checks.keys()
    ):
        raise ValueError("Missing check_timing summary")
    return {
        "overall": metrics(summary[1].split()),
        "within_clock": clocks,
        "between_clocks": pairs,
        "checks": checks,
    }


def worst_path(text):
    """Use the first path of a separate core-to-core report for each delay type."""
    slack = match(r"^Slack \(\w+\)\s*:\s*(-?[\d.]+)ns", text)
    source = match(r"^  Source:\s+(\S+)", text)
    sink = match(r"^  Destination:\s+(\S+)", text)
    delay = match(
        r"^  Data Path Delay:\s+([\d.]+)ns\s+\(logic ([\d.]+)ns .*?route ([\d.]+)ns",
        text,
    )
    return {
        "from": source[1],
        "to": sink[1],
        "slack_ns": float(slack[1]),
        "data_ns": float(delay[1]),
        "logic_ns": float(delay[2]),
        "route_ns": float(delay[3]),
    }


def endpoints(text, reference):
    """Summarize just failing core endpoints, with a completeness check against STA."""
    rows = text.splitlines()
    if rows[:1] != ["start\tend\tslack_ns"]:
        raise ValueError("Missing endpoint header")
    seen = set()
    origins = {}
    transitions = {}
    worst = None
    for line in rows[1:]:
        start, end, slack = line.split("\t")
        ns = float(slack)
        if not start or not end or end in seen or ns > 0:
            raise ValueError(f"Invalid or duplicate failing endpoint: {end}")
        seen.add(end)
        worst = ns if worst is None else min(ns, worst)
        src, dst = map(block, [start, end])
        for bucket, key in ((origins, src), (transitions, f"{src} to {dst}")):
            data = bucket.setdefault(key, {"count": 0, "total_ns": 0.0})
            data["count"] += 1
            data["total_ns"] += ns
    if len(seen) != reference["failing"] or (
        worst is not None and abs(worst - reference["worst_ns"]) > 0.001
    ):
        raise ValueError(
            f"Endpoint evidence disagrees with core STA: {len(seen)} rows, worst {worst}"
        )
    total = sum(r["total_ns"] for r in origins.values())
    # Paths are rounded separately. The STA value is authoritative for TNS.
    if abs(total - reference["total_negative_ns"]) > 0.00051 * len(seen) + 0.001:
        raise ValueError("Endpoint slack sum exceeds printing tolerance")

    def ordered(table):
        for entry in table.values():
            entry["total_ns"] = round(entry["total_ns"], 3)
        return dict(sorted(table.items(), key=lambda kv: (kv[1]["total_ns"], kv[0])))

    return {
        "unique_endpoints": len(seen),
        "by_origin": ordered(origins),
        "by_pair": ordered(transitions),
    }


def block(name):
    parts = name.split("/")[:-2]  # discard source cell and pin
    return re.sub(r"lanes\[\d+\]", "lanes", "/".join(parts[:2])) or "top"


def routing(log, report):
    """The first snapshot precedes route_design's initial connection pass."""

    def numbers(label):
        return [int(n) for n in re.findall(rf"Number of {label}\s*=\s*(\d+)", log)]

    failed = numbers("Failed Nets")
    if len(failed) < 2:
        raise ValueError("Only an initial router snapshot is available")
    result = {"initial_failed_nets": failed[0]}
    for name in (
        "Failed Nets",
        "Unrouted Nets",
        "Partially Routed Nets",
        "Node Overlaps",
    ):
        values = numbers(name)
        if len(values) < 2 or values[-1]:
            raise ValueError(f"Unverified final router count: {name}")
        result["final_" + name.lower().replace(" ", "_")] = values[-1]
    for name in ("routable nets", "fully routed nets", "nets with routing errors"):
        result[name.replace(" ", "_")] = int(
            match(rf"# of {name}\.*\s*:\s*(\d+)", report)[1]
        )
    if (
        result["routable_nets"] <= 0
        or result["routable_nets"] != result["fully_routed_nets"]
        or result["nets_with_routing_errors"]
    ):
        raise ValueError("Incomplete or inconsistent route")
    result["congestion_warning"] = "[Route 35-447]" in log
    result["overlaps_during_reroute"] = numbers("Nodes with overlaps")[1:]
    return result


def summarize(folder, routed=False, revision="AB"):
    def read(name):
        return (folder / name).read_text(errors="replace")

    stages = STAGES + (("route", "report") if routed else ())
    report = {
        "tool": "Vivado 2025.2 build 6299465",
        "part": PART,
        "top": "betty_prototype" if revision in ("AD", "AE") else "betty_system",
        "inputs": check_sources(folder, revision),
        "clocks": clock_check(read("synth_clocks.rpt")),
        "stages": {name: stage(folder, name, revision) for name in stages},
        "scope": "routed" if routed else "placement estimates only",
    }
    for prefix in ["place_", ""] if routed else ["place_"]:
        sta = timing(read(prefix + "timing.rpt"), revision in ("AC", "AD", "AE"))
        data = {"timing": sta, "resources": resources(read(prefix + "utilization.rpt"), report["top"])}
        for kind, check in (
            [("max", "setup")] if prefix else [("max", "setup"), ("min", "hold")]
        ):
            base = prefix + "core_" + kind
            ref = sta["within_clock"]["core_clk"][check]
            path = worst_path(read(base + ".rpt"))
            if abs(path["slack_ns"] - ref["worst_ns"]) > 0.001:
                raise ValueError("Worst core path disagrees with STA")
            data[check] = dict(worst=path, **endpoints(read(base + ".tsv"), ref))
        report["placement" if prefix else "post_route"] = data
    if routed:
        report["routing"] = routing(read("route.log"), read("route_status.rpt"))
    if (folder / "rx_ram_verified.log").is_file():
        report["rx_control_ram"] = rx_proof(read("rx_ram_verified.log"))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--routed", action="store_true", help="Require route and final reports as well"
    )
    parser.add_argument("--revision", choices=("Y", "Z", "AA", "AB", "AC", "AD", "AE"), default="AE")
    args = parser.parse_args()
    result = summarize(args.run, args.routed, args.revision)
    args.output.write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    phase = "post_route" if args.routed else "placement"
    print(result["scope"], result[phase]["timing"]["overall"])
