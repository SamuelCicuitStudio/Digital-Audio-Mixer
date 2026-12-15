# SPDX-License-Identifier: MIT
"""Read bounded ISE reports, including negative results, without publishing machine data."""

import argparse
import hashlib
import json
import re
from pathlib import Path


def match(pattern, block, convert=str):
    m = re.search(pattern, block)
    return convert(m[1]) if m else None


def detail(block):
    path = {}
    for name in ["Source", "Destination", "Source Clock", "Destination Clock"]:
        path[name.lower().replace(" ", "_")] = match(name + r":\s+([^\n]+)", block)
    for name in [
        "Requirement",
        "Data Path Delay",
        "Clock Path Skew",
        "Clock Uncertainty",
    ]:
        path[name.lower().replace(" ", "_") + "_ns"] = match(
            name + r":\s+([-+\d.]+)ns", block, float
        )
    path["levels"] = match(r"Levels of Logic = (\d+)", block, int)
    path["logic_ns"] = match(r"([\d.]+)ns logic", block, float)
    path["route_ns"] = match(r"([\d.]+)ns route", block, float)
    nets = [
        (int(n), float(delay), net)
        for n, delay, net in re.findall(
            r"net \(fanout=(\d+)\)\s+([\d.]+)\s+(\S+)", block
        )
    ]
    if nets:
        path["highest_fanout_on_path"] = max(nets)
        path["slowest_net_on_path"] = max(nets, key=lambda n: n[1])
    return path


def numbers(group):
    return {
        key: match(r"(\d+) " + label, group, int)
        for key, label in (
            ("paths", "paths analyzed"),
            ("endpoints", "endpoints analyzed"),
            ("failed_endpoints", "failing endpoints"),
            ("errors", "timing errors detected"),
        )
    }


def check_identity(mapped, par, trce, top):
    if (
        match(r"Mapping Report File for Design '([^']+)'", mapped) != top
        or match(r"Target Device\s*:\s*(\S+)", mapped) != "xc7a200t"
        or match(r"Target Package\s*:\s*(\S+)", mapped) != "fbg484"
        or match(r"Target Speed\s*:\s*(\S+)", mapped) != "-2"
    ):
        raise ValueError("MAP design or part mismatch")
    if not re.search(
        rf'"{top}" is an NCD, version [\d.]+, device xc7a200t, package fbg484, speed -2\b',
        par,
    ) or not re.search(r"Number of error messages:\s*0\b", par):
        raise ValueError("PAR design, part or completion status")
    if not re.search(r"Device,package,speed:\s+xc7a200t,fbg484,[A-Z],-2\b", trce):
        raise ValueError("TRCE part mismatch")


def period_rows(par, name, block):
    # ISE wraps the period specification across the SETUP and HOLD rows.
    # Never allow a missing row to borrow the next constraint's slack.
    rows = list(
        re.finditer(
            rf"^[* ]*({re.escape(name)} = [^|\n]+)\| SETUP[^\n]*\n([^|\n]+)\| HOLD[^\n]*$",
            par,
            re.MULTILINE,
        )
    )
    if len(rows) != 1:
        raise ValueError("missing or duplicate PAR constraint " + name)
    period = "".join(rows[0].groups())
    expected = block.partition(";")[0]
    if ";" not in block or "".join(period.split()) != "".join(expected.split()):
        raise ValueError("PAR and TRCE period mismatch for " + name)
    return rows[0].group(0)


def check_summary(trce, domains, open_groups):
    counts = re.findall(
        r"Timing errors:\s*(\d+)\s+Score:\s*(\d+)\s+\(Setup/Max:\s*(\d+),\s*Hold:\s*(\d+)\)",
        trce,
    )
    if len(counts) != 1 or trce.count("Timing errors:") != 1:
        raise ValueError("missing or duplicate TRCE summary")
    errors, score, setup, hold = map(int, counts[0])
    if (errors == 0) != ("All constraints were met." in trce):
        raise ValueError("TRCE closure statement")
    if score != setup + hold or (errors == 0 and score):
        raise ValueError("TRCE timing score")
    details = [*domains.values(), *open_groups]
    if any(r["errors"] is None or r["failed_endpoints"] is None for r in details):
        raise ValueError("missing TRCE group counts")
    if errors != sum(r["errors"] for r in details):
        raise ValueError("TRCE error total disagrees with constraint groups")
    if any(r["failed_endpoints"] and not r["errors"] for r in details):
        raise ValueError("failed endpoints in a clean TRCE group")
    for name, row in domains.items():
        if not row["errors"] and (
            any(
                row[k]["par_errors"] or row[k]["par_score"] or row[k]["slack_ns"] < 0
                for k in ("setup", "hold")
            )
        ):
            raise ValueError("TRCE clean period contradicts failing paths for " + name)
    return errors


def read(folder):
    def raw(name):
        return (folder / name).read_text(errors="replace")

    xst, par, trce, mapped = map(
        raw, ("design.syr", "routed.par", "timing.twr", "mapped.mrp")
    )
    if (
        "All signals are completely routed." not in par
        or "Analysis completed" not in trce
    ):
        raise ValueError("Missing complete routing or TRCE analysis")
    if match(r"Target Device\s+:\s+(\S+)", xst) != "xc7a200t-2-fbg484":
        raise ValueError("target")
    top = match(r"Top Module Name\s+:\s+(\S+)", xst)
    if top not in ("betty_system", "betty_strip"):
        raise ValueError(top)
    check_identity(mapped, par, trce, top)
    domains, open_groups = {}, []
    for block in trce.split("Timing constraint: ")[1:]:
        header = block.splitlines()[0].strip()
        group = numbers(block)
        if "Unconstrained" in header:
            extra = {}
            if group["errors"]:
                extra["setup_errors"] = match(r"(\d+) setup errors", block, int)
                extra["hold_errors"] = match(r"(\d+) hold errors", block, int)
                extra["sampled_hold"] = [
                    {"slack_ns": float(item.split("ns", 1)[0]), **detail(item)}
                    for item in re.split(r"\nSlack \(hold path\):\s+", block)[1:]
                ]
                extra["maximum_delay_ns"] = match(
                    r"Maximum delay is\s+([\d.]+)ns", block, float
                )
            open_groups.append(
                {
                    "kind": " ".join(block.split("\n\n")[0].split()),
                    **group,
                    **extra,
                    "example_from": match(r"Source:\s+([^\n]+)", block),
                    "example_to": match(r"Destination:\s+([^\n]+)", block),
                }
            )
            continue
        name = header.split()[0]
        if not name.startswith("TS_") or not group["paths"]:
            raise ValueError(header)
        if name in domains:
            raise ValueError("duplicate TRCE constraint " + name)
        summary = period_rows(par, name, block)
        table = re.findall(
            r"\|\s*(SETUP|HOLD)\s*\|\s*([-+\d.]+)ns\s*\|[^|]*\|\s*(\d+)\s*\|\s*(\d+)",
            summary,
        )
        if [k for k, *_ in table[:2]] != ["SETUP", "HOLD"]:
            raise ValueError("PAR slack table for " + name)
        metrics = {
            k.lower(): {"slack_ns": float(s), "par_errors": int(e), "par_score": int(c)}
            for k, s, e, c in table[:2]
        }
        paths = []
        for item in re.split(r"\nSlack:\s+", block)[1:]:
            if "Data Path Delay:" not in item:
                continue
            paths.append({"slack_ns": float(item.split("ns", 1)[0]), **detail(item)})
        domains[name] = {
            **group,
            **metrics,
            "constraint": header,
            "minimum_period_ns": match(r"Minimum period is\s+([\d.]+)ns", block, float),
            "sampled_paths": paths,
        }
    if set(domains) != (
        {"TS_core_clk", "TS_converter_clk", "TS_peer_clk"}
        if top == "betty_system"
        else {"TS_core_clk"}
    ):
        raise ValueError("missing period group")
    errors = check_summary(trce, domains, open_groups)
    fields = [
        "Slice LUTs",
        "Slice Registers",
        "occupied Slices",
        "LUTs used as memory",
        "LUTs used as Memory",
        "DSP48E1s",
        "RAMB36E1/FIFO36E1s",
        "RAMB18E1/FIFO18E1s",
        "bonded IOBs",
        "BUFG/BUFGCTRLs",
        "MMCME2_ADVs",
        "PLLE2_ADVs",
        "ISERDESE2s",
        "OSERDESE2s",
    ]
    resources = {}
    for field in fields:
        m = re.search("Number of " + field + r":\s*([\d,]+) out of\s*([\d,]+)", mapped)
        if m:
            resources[field] = [int(i.replace(",", "")) for i in m.groups()]
    core = domains["TS_core_clk"]
    p = core["minimum_period_ns"]
    return {
        "top": top,
        "periods": domains,
        "trce_errors": errors,
        "trce_setup_score": match(r"Setup/Max:\s*(\d+)", trce, int),
        "trce_hold_score": match(r"Hold:\s*(\d+)\)", trce, int),
        "internal_periods_met": all(
            v["errors"] == 0
            and v["failed_endpoints"] == 0
            and v["setup"]["slack_ns"] >= 0
            and v["hold"]["slack_ns"] >= 0
            for v in domains.values()
        ),
        "tns_ns": 0 if errors == 0 else None,
        "external_timing_closed": False,
        "unconstrained": open_groups,
        "map_counts_used_available": resources,
        "core_estimated_mhz_from_period": round(1000 / p, 3) if p else None,
        "frequency_screen_only": {
            str(mhz): {
                "period_minus_reported_minimum_ns": round(1000 / mhz - p, 4)
                if p
                else None,
                "cycles_left_after_616_at_48_96_192k": [
                    mhz * 10**6 // fs - 616 for fs in [48000, 96000, 192000]
                ]
                if top == "betty_system"
                else None,
            }
            for mhz in [100, 125, 150]
        },
        "report_sha256": {
            f: hashlib.sha256((folder / f).read_bytes()).hexdigest()
            for f in ("design.syr", "mapped.mrp", "routed.par", "timing.twr")
        },
        "scope": "Actual internal constraints only. Hold from PAR table. TRCE -v 10 -u 10 gives examples. Use a separate full endpoint report to calculate TNS on failure. PAR score is reported separately. Frequency screen reuses the same route. Net triples are fanout, ns, name.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = read(args.directory)
    args.output.write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(
        result["top"],
        result["trce_errors"],
        result["core_estimated_mhz_from_period"],
        result["map_counts_used_available"],
    )
