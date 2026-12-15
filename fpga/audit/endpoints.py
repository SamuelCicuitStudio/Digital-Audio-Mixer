# SPDX-License-Identifier: MIT
"""Compute per-PERIOD setup TNS from a complete ISE endpoint report, never PAR score."""

import gzip
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET


def group(name):
    return re.sub(r"\[\d+\]", "[]", name.rsplit("/", 1)[0]) if "/" in name else "top"


def summarize(rows):
    slacks = [r[0] for r in rows]
    worst = min(rows, key=lambda r: r[0])
    return {
        "endpoints": len(rows),
        "tns_ns": sum(slacks) / 1000,
        "wns_ns": worst[0] / 1000,
        "route_majority": sum(r[4] > r[3] for r in rows),
        "worst": {
            "source": worst[1],
            "destination": worst[2],
            "logic_ns": worst[3],
            "route_ns": worst[4],
            "levels": worst[5],
        },
    }


def read(path, timing):
    heads = {}
    endpoints = defaultdict(dict)
    name = banner = None
    hold = defaultdict(dict)
    hold_report = False
    with gzip.open(path, "rb") if path.suffix == ".gz" else path.open("rb") as stream:
        for action, node in ET.iterparse(stream, events=("start", "end")):
            if action == "start":
                if node.tag == "twRacePathRpt":
                    banner = None
                    hold_report = True
                continue
            if node.tag == "twConstHead":
                label = node.findtext("twConstName", "").split(" = ")[0]
                name = label if label in timing["periods"] else None
                if name:
                    if name in heads:
                        raise ValueError("repeated constraint")
                    heads[name] = {
                        t: int(node.findtext(t))
                        for t in [
                            "twErrCntSetup",
                            "twErrCntHold",
                            "twErrCntEndPt",
                            "twEndPtCnt",
                            "twPathErrCnt",
                        ]
                    }
            elif node.tag == "twRacePath" and name and hold_report:
                detail = node.find("twDetPath")
                src, dst = node.findtext("twSrc"), node.findtext("twDest")
                slack = round(float(node.findtext("twSlack")) * 1000)
                loc = tuple(n.text for n in detail.iter("twSite"))
                key = (src, dst, loc)
                if slack >= 0 or not loc or key in hold[name]:
                    raise ValueError(("invalid hold record", key, slack))
                hold[name][key] = {
                    "source": src,
                    "destination": dst,
                    "slack_ps": slack,
                    "physical_path": loc,
                }
                node.clear()
            elif node.tag == "twRacePathRpt":
                hold_report = False
                node.clear()
            elif node.tag == "twPathRptBanner" and name and not hold_report:
                if node.get("sType") == "PathClass":
                    continue
                if banner is not None or node.get("sType") != "EndPoint":
                    raise ValueError("expected per-endpoint groups")
                m = re.search(r"\(([^()]+)\), [0-9]+ paths?", node.text)
                if not m:
                    raise ValueError(node.text)
                banner = (node.text.split(" (")[0], m[1])
                node.clear()
            elif node.tag == "twConstPath" and name:
                if banner is None or banner in endpoints[name]:
                    raise ValueError(
                        ("missing or repeated site", banner, node.findtext("twDest"))
                    )
                slack = round(float(node.findtext("twSlack")) * 1000)
                if slack > 0 or node.get("twDataPathType") != "twDataPathMaxDelay":
                    raise ValueError("unexpected slack or path kind")
                detail = node.find("twDetPath")
                endpoints[name][banner] = (
                    slack,
                    node.findtext("twSrc"),
                    node.findtext("twDest"),
                    float(detail.findtext("twLogDel")),
                    float(detail.findtext("twRouteDel")),
                    int(detail.findtext("twLogLvls")),
                )
                banner = None
                node.clear()
            elif node.tag == "twConst":
                name = None
                node.clear()
    result = {}
    for key, clock in timing["periods"].items():
        head = heads[key]
        min_delay = list(hold[key].values())
        if not len(min_delay) == head["twErrCntHold"] == clock["hold"]["par_errors"]:
            raise ValueError(("incomplete hold records", key, len(min_delay), head))
        if (
            min_delay
            and min(r["slack_ps"] for r in min_delay) / 1000
            != clock["hold"]["slack_ns"]
        ):
            raise ValueError(("hold slack mismatch", key))
        rows = list(endpoints[key].values())
        if head["twEndPtCnt"] != clock["endpoints"] or not (
            len(rows) == head["twErrCntSetup"] == clock["setup"]["par_errors"]
        ):
            raise ValueError(("incomplete endpoint set", key, len(rows), head))
        if (
            not head["twErrCntEndPt"]
            == clock["failed_endpoints"]
            == len(rows) + len(min_delay)
        ):
            raise ValueError(("endpoint count mismatch", key))
        if not rows and min_delay:
            raise ValueError(("hold-only constraint requires separate review", key))
        if not rows:
            result[key] = {"tns_ns": 0, "endpoints": 0}
            continue
        overall = summarize(rows)
        if overall["wns_ns"] != clock["setup"]["slack_ns"]:
            raise ValueError("different worst path")
        grouped = defaultdict(list)
        for row in rows:
            grouped[group(row[2])].append(row)
        overall["paths_in_error"] = head["twPathErrCnt"]
        overall["destinations"] = {
            g: summarize(grouped[g])
            for g in sorted(grouped, key=lambda g: sum(r[0] for r in grouped[g]))
        }
        overall["source_counts"] = dict(Counter(r[1] for r in rows).most_common(30))
        overall["slack_bins_ps"] = dict(
            sorted(Counter((r[0] // 500) * 500 for r in rows).items())
        )
        if min_delay:
            overall["hold_records"] = min_delay
        result[key] = overall
    return result


if __name__ == "__main__":
    path, reference, dest = map(Path, sys.argv[1:])
    periods = read(path, json.loads(reference.read_bytes()))
    with gzip.open(path, "rb") if path.suffix == ".gz" else path.open("rb") as stream:
        h = hashlib.file_digest(stream, "sha256").hexdigest()
    record = {
        "scope": "TRCE -e 1 -n 120000 -nodatasheet. Sum one worst setup slack per distinct endpoint name and site and PERIOD at reported ps precision. No external or unconstrained paths included. Histogram lower bounds in ps.",
        "uncompressed_twx_sha256": h,
        "timing_reference_sha256": hashlib.sha256(reference.read_bytes()).hexdigest(),
        "periods": periods,
    }
    dest.write_text(json.dumps(record, indent=2) + "\n", encoding="ascii", newline="\n")
    print([(k, v["endpoints"], v["tns_ns"]) for k, v in periods.items()])
