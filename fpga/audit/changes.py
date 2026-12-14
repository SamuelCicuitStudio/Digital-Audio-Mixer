# SPDX-License-Identifier: MIT
"""Check the timing-focused changes against Icarus, Verilator and two Yosys runs."""

import argparse
import json
from pathlib import Path

from costs import group
from flight_report import check, digest


def compare(old, updated, first, second, sweep):
    counts = {}
    for name, path in (("before", old), ("after", updated)):
        counts[name] = group(path)
    original = json.loads(old.read_bytes())["files"]
    latest = json.loads(updated.read_bytes())["files"]
    if original.keys() != latest.keys() or old.name == updated.name:
        raise ValueError("different source sets or ambiguous filenames")
    if any(digest(Path(n)) != s for n, s in latest.items()):
        raise ValueError("structural inputs do not match checkout")
    for key, measurement in counts["after"].items():
        prior = counts["before"][key]
        measurement["change"] = {
            k: measurement.get(k, 0) - prior.get(k, 0)
            for k in sorted(set(measurement) | set(prior))
            if measurement.get(k, 0) != prior.get(k, 0)
        }
    engines = []
    for out in [first, second]:
        log = (out / "run.log").read_text().splitlines()
        if (
            "PASS prefetch layouts=126 frames=2394 word_checks=344736 reset_writes=256"
            not in log
            or any("FAIL" in row for row in log)
        ):
            raise ValueError("prefetch")
        engines.append((out / "version").read_text().strip())
    if "Icarus" not in engines[0] or "Verilator" not in engines[1]:
        raise ValueError("need two engines")
    if (first / "sources").read_text() != (second / "sources").read_text():
        raise ValueError("source mismatch")
    hashes = {
        p: s
        for s, p in (
            row.split() for row in (first / "sources").read_text().splitlines()
        )
    }
    if len(hashes) != 5 or any(digest(Path(n)) != h for n, h in hashes.items()):
        raise ValueError("stale source")
    flight = check(sweep, Path("."))
    if any(
        row["audio_delay"] != 134 or row["grant_delay"] != 147 or row["first"] != 4
        for row in flight["rates"].values()
    ):
        raise ValueError("LINK schedule change")
    return {
        "scope": "Paired history and reset tests, transport sweep and hierarchical xc7 synthesis. No placement or physical timing.",
        "engines": engines,
        "result": log[0],
        "sha256": hashes,
        "flight": flight,
        "structural_report_digests": {p.name: digest(p) for p in [old, updated]},
        "changed_sources": [n for n, h in latest.items() if original[n] != h],
        "xc7": counts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["before", "after", "icarus", "verilator", "flight", "output"]:
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    result = compare(args.before, args.after, args.icarus, args.verilator, args.flight)
    args.output.write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(result["result"], result["xc7"]["after"]["Total"])
