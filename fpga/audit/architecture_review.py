# SPDX-License-Identifier: MIT
"""Read archived BETTY reports and group one routed setup path per endpoint."""

import argparse
import gzip
import hashlib
import io
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports/audit"
REVISIONS = dict(
    zip("TUVWXY", ["8461e05", "580d2b4", "2a7e5d3", "5fafad5", "51d2077", "0175849"])
)


def load(name):
    return json.loads((REPORTS / (name + ".json")).read_bytes())


def verify_sources(rev, files):
    """Hash raw Git blobs. Checkout settings can change line endings."""
    command = ["git", "cat-file", "--batch"]
    names = "".join(f"{rev}:fpga/{name}\n" for name in files)
    stream = io.BytesIO(
        subprocess.check_output(command, input=names.encode(), cwd=ROOT)
    )
    for name, expected in files.items():
        _, kind, size = stream.readline().split()
        digest = hashlib.sha256(stream.read(int(size))).hexdigest()
        if kind != b"blob" or digest != expected or stream.read(1) != b"\n":
            raise ValueError(f"Input mismatch {rev} {name}")
    return len(files)


def revisions():
    result = {}
    before = None
    for label, rev in REVISIONS.items():
        report = load("structure-" + label)
        files = report["files"]
        totals = Counter()
        for module in report["xc7_direct_cost_by_type"].values():
            totals.update(module)
        result[label] = {
            "commit": rev,
            "inputs_verified": verify_sources(rev, files),
            "changed_since_previous": None
            if before is None
            else sorted(
                n for n in files.keys() | before.keys() if files.get(n) != before.get(n)
            ),
            "yosys_xc7": {
                n: totals[n] for n in ("LUT", "FD", "DSP48", "RAMB36", "RAMB18")
            },
        }
        before = files
    return result


def origin(source):
    for prefix in ("group/lease/active_", "group/map/elected_", "group/slot_id_"):
        if source.startswith(prefix) and source[len(prefix) :].isdigit():
            return prefix[:-1]
    if source in ("delay_2", "join_group_1", "group/map/units_0"):
        return source
    return "other"


def stats(rows, total):
    worst = min(rows)
    tns = sum(r[0] for r in rows)
    return {
        "endpoints": len(rows),
        "tns_ns": tns / 1000,
        "tns_pct": round(100 * tns / total, 3),
        "wns_ns": worst[0] / 1000,
        "worst_source": worst[1],
        "worst_destination": worst[2],
    }


def routed(path, rev, mapping, timing, endpoints):
    placement, route, reference = map(load, (mapping, timing, endpoints))
    if placement["report_sha256"] != route["report_sha256"]["mapped.mrp"]:
        raise ValueError("Different MAP report")
    digest = hashlib.sha256((REPORTS / (timing + ".json")).read_bytes()).hexdigest()
    if digest != reference["timing_reference_sha256"]:
        raise ValueError("Different timing summary")
    with gzip.open(path, "rb") as stream:
        raw = hashlib.file_digest(stream, "sha256").hexdigest()
    if raw != reference["uncompressed_twx_sha256"]:
        raise ValueError("Different endpoint archive")
    core = reference["periods"]["TS_core_clk"]
    groups, by_net = defaultdict(list), defaultdict(list)
    rows = []
    active = False
    with gzip.open(path, "rb") as source:
        for _, node in ET.iterparse(source):
            if node.tag == "twConstHead":
                active = (
                    node.findtext("twConstName", "").split(" = ")[0] == "TS_core_clk"
                )
            elif node.tag == "twConst":
                active = False
                node.clear()
            elif node.tag == "twConstPath":
                if active and node.get("twDataPathType") == "twDataPathMaxDelay":
                    slack = round(1000 * float(node.findtext("twSlack")))
                    row = slack, node.findtext("twSrc"), node.findtext("twDest")
                    rows.append(row)
                    groups[origin(row[1])].append(row)
                    nets = [
                        item
                        for item in node.findall("twDetPath/twPathDel")
                        if item.findtext("twDelType") == "net"
                    ]
                    slowest = max(nets, key=lambda n: float(n.findtext("twDelInfo")))
                    by_net[slowest.findtext("twComp")].append(row)
                node.clear()
    total = sum(r[0] for r in rows)
    overall = stats(rows, total)
    if any(overall[k] != core[k] for k in ("endpoints", "tns_ns", "wns_ns")):
        raise ValueError("Inconsistent core coverage")
    top = sorted(by_net, key=lambda k: sum(r[0] for r in by_net[k]))[:6]
    return {
        "commit": rev,
        "verified_map_inputs": verify_sources(rev, placement["inputs"]),
        "twx_sha256": raw,
        "setup": overall,
        "origin": {k: stats(v, total) for k, v in sorted(groups.items())},
        "longest_net": {k: stats(by_net[k], total) for k in top},
        "hold": route["periods"]["TS_core_clk"]["hold"],
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("baseline", type=Path)
    cli.add_argument("revision_t", type=Path)
    args = cli.parse_args()
    result = {
        "scope": "Historical core setup endpoints only. Origin and longest individual net are alternative groupings of the same paths. Never add across them. Ties use the first net. No prediction of recovered slack.",
        "structure": revisions(),
        "baseline": routed(
            args.baseline,
            "a8a760f",
            "baseline-map",
            "baseline-timing",
            "baseline-endpoints",
        ),
        "T": routed(
            args.revision_t, REVISIONS["T"], "map-T", "timing-T", "route-endpoints-T"
        ),
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
