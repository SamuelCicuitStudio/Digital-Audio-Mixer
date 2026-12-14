# SPDX-License-Identifier: MIT
"""Compare measured delay thresholds against a pristine pre-change tree."""

import argparse
import hashlib
import json
import re
from pathlib import Path

FIELDS = [
    "first",
    "last",
    "crc_ok",
    "grant_first",
    "grant_last",
    "audio_delay",
    "grant_delay",
]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(folder, root):
    files = {
        "audit/flight.v",
        *(
            p
            for p in (root / "simulation/group.f").read_text().splitlines()
            if p.startswith("rtl/")
        ),
    }
    hashes = {
        p: h
        for h, p in (s.split() for s in (folder / "sources").read_text().splitlines())
    }
    if files != set(hashes):
        raise ValueError("missing flight input")
    for name in files:
        if (
            digest(Path(name) if name.startswith("audit/") else root / name)
            != hashes[name]
        ):
            raise ValueError("mismatched source " + name)
    log = (folder / "run.log").read_text()
    if "FAIL" in log or "PASS flight rates=3 delays=177 frames=7965" not in log:
        raise ValueError("incomplete delay sweep")
    rows = {}
    for s in re.findall("^FLIGHT (.*)$", log, re.MULTILINE):
        row = {k: int(v) for k, v in (p.split("=") for p in s.split())}
        rate = row.pop("rate")
        if (
            rate in rows
            or set(row) != set(FIELDS)
            or row["last"] - row["first"] != 324
            or row["grant_last"] - row["grant_first"] != 19
        ):
            raise ValueError(s)
        row["common_ns"] = 8 * min(row["audio_delay"], row["grant_delay"])
        rows[rate] = row
    if set(rows) != {48000, 96000, 192000}:
        raise ValueError("rate coverage")
    return {
        "engine": (folder / "version").read_text().strip(),
        "rates": rows,
        "sha256": hashes,
        "log_sha256": digest(folder / "run.log"),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["prior_tree", "before", "after", "output"]:
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    before = check(a.before, a.prior_tree)
    after = check(a.after, Path("."))
    rates = {}
    for fs, measured in after["rates"].items():
        if measured["common_ns"] <= before["rates"][fs]["common_ns"]:
            raise ValueError("no improvement")
        rates[fs] = {
            "tick_min_clocks": 125000000 // fs,
            "bytes_per_direction": 345,
            "logical_bps": 345 * 8 * fs,
            "ethernet_example_bps": (325 + 38 + 84) * 8 * fs,
        }
    data = {
        "before": before,
        "after": after,
        "link_budget": rates,
        "method": "Two system_group instances. 0..176 inserted core cycles per direction, equal fixed delay. Last four of 15 samples per case check remote audio, masks and gateway. Envelopes are last passing delay values. No board or PHY. Ethernet example assumes two untagged layer-2 records including padding, preamble, FCS and IFG.",
    }
    a.output.write_text(
        json.dumps(data, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print([(f, x["common_ns"]) for f, x in after["rates"].items()])
