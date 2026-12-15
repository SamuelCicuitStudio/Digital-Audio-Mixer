# SPDX-License-Identifier: MIT
"""Bind the feature and verification index to the reviewed integrated RTL."""

import argparse
import hashlib
import json
import re
from pathlib import Path

# One entry per observable capability. A test of a block alone does not
# qualify its use in an integrated mixer.
FEATURES = [
    (
        "F01",
        "Converter framing and slot selection",
        "serial_audio",
        "serial roles",
        "No converter silicon",
    ),
    (
        "F01",
        "Asynchronous queue and flush",
        "frame_fifo",
        "fifo usb_peer",
        "Physical pointer timing open",
    ),
    (
        "F01",
        "Assignable direction with staged acknowledgement",
        "flex_guard",
        "flex roles",
        "Supervisor and analog switching absent",
    ),
    (
        "F02",
        "Independent trim, polarity and bypass",
        "betty_strip",
        "mono system",
        "Digital samples only",
    ),
    (
        "F02",
        "Eight parametric sections plus cuts and key filter",
        "strip_eq",
        "mono",
        "Abrupt parameter changes limited",
    ),
    (
        "F02",
        "Mono level detection and gain control",
        "linked_dynamics",
        "mono strip",
        "Shared attenuation within one strip",
    ),
    (
        "F02",
        "Quantize and saturate",
        "round_sat",
        "round_sat arithmetic",
        "Seven live widths covered by SAT",
    ),
    (
        "F02",
        "Coefficient staging and activation",
        "strip_bank",
        "mono strip_live",
        "No whole-scene safety service",
    ),
    (
        "F03",
        "Source staging and stale-data suppression",
        "betty_fabric",
        "interrupted guard",
        "External feedback graph needs admission",
    ),
    (
        "F03",
        "Two routing banks and fade",
        "route_table",
        "interrupted system",
        "86 terms in one admitted pass",
    ),
    (
        "F03",
        "Weighted mono, pan and send sums",
        "bus_mac",
        "fabric system",
        "Fourteen destination rows",
    ),
    (
        "F03",
        "Fixed Main and FLEX output selection",
        "system_mixer",
        "roles system",
        "No dedicated output processing strips",
    ),
    (
        "F04",
        "Reference and sample alignment logic",
        "link_sync",
        "chain linked",
        "No physical clock servo",
    ),
    (
        "F04",
        "Timestamp and epoch checking",
        "link_stamps",
        "lease group",
        "Supervisor provides the epoch",
    ),
    (
        "F05",
        "Slot insertion and forwarding",
        "link_path",
        "link chain",
        "Synchronous byte transport",
    ),
    (
        "F05",
        "Neighbor map and lease handling",
        "map_lease",
        "lease group",
        "Logical slots require authority",
    ),
    (
        "F05",
        "NETWORK gateway claim and handoff",
        "gateway",
        "gateway linked",
        "Session and carrier supplied",
    ),
    (
        "F06",
        "Packet validation and classification",
        "mac_rx",
        "network duplex",
        "Trusted peer only",
    ),
    (
        "F06",
        "Capture packet assembly and launch",
        "pcm_packet",
        "duplex linked",
        "No host driver",
    ),
    (
        "F06",
        "Timestamped playout and reordering",
        "playout",
        "jitter network",
        "Bounded delay window",
    ),
    (
        "F06",
        "Bounded management and audio arbitration",
        "mac_tx",
        "priority network",
        "Limited management frames",
    ),
    (
        "F07",
        "Local USB bridge and serving permission",
        "audio_bridge",
        "usb_peer linked",
        "External UAC2 firmware missing",
    ),
    (
        "F08",
        "Peak, overload and mean square snapshots",
        "meter_bank",
        "meters system",
        "50 taps with partial status",
    ),
    (
        "F08",
        "Core counters and status readback",
        "betty_system",
        "roles guard",
        "Missing physical supervisor and UI",
    ),
]


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def generate(folder, sources=Path(".")):
    records = {}

    def load(name):
        p = folder / (name + ".json")
        records[name + ".json"] = digest(p)
        return json.loads(p.read_bytes())

    regression = load("regression-T")
    hierarchy = load("structure-T")
    line = load("full-line-T")
    proof = load("round-sat")
    paired = load("../implementation/S028T-regression")
    roster = load("roster-T")
    presets = load("line-dsp-T")
    soak = load("soak-T")
    xst = load("synthesis-T")
    map_report = load("map-T")
    routed = load("timing-T")
    endpoints = load("route-endpoints-T")
    if (
        routed["top"] != hierarchy["top"]
        or routed["report_sha256"]["mapped.mrp"] != map_report["report_sha256"]
        or endpoints["timing_reference_sha256"] != records["timing-T.json"]
        or endpoints["periods"].keys() != routed["periods"].keys()
    ):
        raise ValueError("different routed implementation")
    period_results = {}
    for name, clock in routed["periods"].items():
        errors = endpoints["periods"][name]
        holds = errors.get("hold_records", [])
        if (
            errors["endpoints"] != clock["setup"]["par_errors"]
            or len(holds) != clock["hold"]["par_errors"]
            or errors["endpoints"] + len(holds) != clock["failed_endpoints"]
            or (errors["endpoints"] and errors["wns_ns"] != clock["setup"]["slack_ns"])
            or (
                holds
                and min(h["slack_ps"] for h in holds) / 1000
                != clock["hold"]["slack_ns"]
            )
        ):
            raise ValueError("inconsistent endpoint results for " + name)
        period_results[name] = {
            "constraint": clock["constraint"],
            "minimum_period_ns": clock["minimum_period_ns"],
            "setup_slack_ns": clock["setup"]["slack_ns"],
            "setup_tns_ns": errors["tns_ns"],
            "setup_failures": errors["endpoints"],
            "hold_slack_ns": clock["hold"]["slack_ns"],
            "hold_failures": len(holds),
        }
    extras = sum(group["errors"] for group in routed["unconstrained"])
    all_failures = sum(clock["errors"] for clock in routed["periods"].values()) + extras
    if all_failures != routed["trce_errors"]:
        raise ValueError("inconsistent TRCE totals")
    active = hierarchy["elaborated_instances"]
    main = Path("simulation/system.f")
    files = {
        s for s in (sources / main).read_text().splitlines() if s.startswith("rtl/")
    }
    for f in files:
        actual = digest(sources / f)
        if any(
            result[f] != actual
            for result in [
                regression["sha256"],
                hierarchy["files"],
                proof["sources"],
                line["sha256"],
                paired["sha256"],
                roster["files"],
                presets["sha256"],
                soak["sha256"],
                xst["sources_sha256"],
                map_report["inputs"],
            ]
        ):
            raise ValueError(f)
    if regression["sha256"][main.as_posix()] != digest(sources / main):
        raise ValueError("file list mismatch")
    if any(
        regression[key] != paired[key]
        for key in ("foundations", "bench_count", "other", "traces")
    ) or paired["simulators"] != ["ISE 14.7 ISim", "Icarus Verilog"]:
        raise ValueError("paired results changed")
    if roster["rates"] != [48000, 96000, 192000] or [
        r["units"] for r in roster["rows"]
    ] != list(range(2, 7)):
        raise ValueError("incomplete position sweep")
    for row in roster["rows"]:
        u = row["units"]
        cases = 3 * u * u
        if (
            row["pairs_per_rate"],
            row["cases"],
            row["unit_frames"],
            row["capture_frames"],
            row["reversed_order"],
            row["peak_cycles"],
        ) != (u * u, cases, 52 * u * cases, 52 * cases, 3 * (u * u // 2), 616):
            raise ValueError("inconsistent position counts")
    totals = {
        k: sum(row[k] for row in roster["rows"])
        for k in ("cases", "unit_frames", "capture_frames", "reversed_order")
    }
    if totals != roster["totals"]:
        raise ValueError("role total changed")
    if (
        presets["wet_and_gain_checks"] != 9 * 76 * 6 * 12
        or presets["processed_flex_checks"] != 9 * 52 * 5 * 4
    ):
        raise ValueError("incomplete programmed strip run")
    if (
        soak["input_strip_jobs"] != soak["frames"] * soak["boxes"] * 12
        or soak["frames"] != 8192
        or soak["boxes"] != 6
    ):
        raise ValueError("short workload")
    passed = {}
    for row in regression["foundations"] + [
        x["result"] for x in regression["other"].values()
    ]:
        match = re.fullmatch("PASS (\\w+) .*", row)
        if not match or match[1] in passed:
            raise ValueError(row)
        passed[match[1]] = row
    if len(passed) != regression["bench_count"]:
        raise ValueError("bench count")
    benches = {}
    for test in sorted(passed):
        (path,) = (sources / "simulation").glob("*/tb_" + test + ".v")
        if regression["sha256"][path.relative_to(sources).as_posix()] != digest(path):
            raise ValueError(path)
        benches.setdefault(path.parent.name, {})[test] = passed[test]
    evidence = []
    for contract, feature, core, tests, limit in FEATURES:
        if not active.get(core) or not set(tests.split()) <= passed.keys():
            raise ValueError(feature)
        source = hierarchy["source_by_module"][core]
        if source not in files:
            raise ValueError(source)
        evidence.append(
            {
                "contract": contract,
                "capability": feature,
                "module": core,
                "source": source,
                "instances": active[core],
                "related_tests": tests.split(),
                "boundary": limit,
            }
        )
    trials = []
    for engine in ("verilator", "icarus"):
        total = 0
        cases = set()
        for trace in line[engine]["traces"]:
            m = re.fullmatch(
                r"LINE rate=(\d+) pc=(\d+) frames=(\d+) checked=(\d+) peak=(\d+)", trace
            )
            if not m:
                raise ValueError(trace)
            fs, pc, frames, count, peak = map(int, m.groups())
            if (fs, pc) in cases or count != 6 * (frames - 24) or peak != 616:
                raise ValueError(trace)
            trials.append(
                {
                    "engine": engine,
                    "rate": fs,
                    "gateway_zero_based": pc,
                    "frames": frames,
                    "checks": count,
                    "peak_cycles": peak,
                }
            )
            total += count
            cases.add((fs, pc))
        expected = (
            {(fs, pc) for fs in (48000, 96000, 192000) for pc in (0, 2, 5)}
            if engine == "verilator"
            else {(192000, 2)}
        )
        if (
            cases != expected
            or line[engine]["result"]
            != f"PASS full_line rounds={len(cases)} checks={total}"
        ):
            raise ValueError(engine)
    return {
        "scope": "Functional inventory of bounded digital behaviors in betty_system. Related passing benches may isolate blocks. No implication of complete feature, code, timing or physical coverage.",
        "records_sha256": records,
        "integrated_source_count": len(files),
        "capabilities": len(evidence),
        "features": evidence,
        "bench_counts": {k: len(v) for k, v in benches.items()},
        "tests": benches,
        "six_box_checks": trials,
        "dual_simulators": paired["simulators"],
        "paired_traces": len(paired["traces"]),
        "stable_line_cases": {
            **totals,
            "words_checked": 72 * totals["capture_frames"],
            "rate_hz": roster["rates"],
        },
        "preset_run": {
            k: presets[k]
            for k in (
                "wet_and_gain_checks",
                "inactive_lane_checks",
                "processed_flex_checks",
            )
        },
        "extended_run": {
            k: soak[k]
            for k in (
                "frames",
                "boxes",
                "input_strip_jobs",
                "route_uploads_after_boot",
                "strip_uploads_after_boot",
            )
        },
        "synthesis_only": {
            "period_estimate_ns": xst["estimated_period_ns"],
            "counts": xst["estimated_utilization"],
        },
        "routed_revision_T": {
            "periods": period_results,
            "additional_unconstrained_findings": extras,
            "trce_errors": all_failures,
            "core_setup_estimate_mhz": routed["core_estimated_mhz_from_period"],
            "internal_periods_met": routed["internal_periods_met"],
            "map_counts_used_available": routed["map_counts_used_available"],
            "external_timing_closed": routed["external_timing_closed"],
        },
        "qualified_hardware_profiles": 0,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument(
        "--sources",
        type=Path,
        default=Path("."),
        help="FPGA source directory of the measured timing revision T",
    )
    opts = cli.parse_args()
    d = generate(Path("reports/audit"), opts.sources)
    opts.output.write_text(
        json.dumps(d, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(d["capabilities"], d["bench_counts"], len(d["six_box_checks"]))
