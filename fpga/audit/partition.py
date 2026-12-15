# SPDX-License-Identifier: MIT
"""Account for the current single-FPGA design before considering a split."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def breakdown(report):
    costs = report["xc7_direct_cost_by_type"]
    top = report["top"]
    children = defaultdict(set)
    for edge in report["edges"]:
        children[edge["parent"]].add(edge["child"])

    def below(*roots):
        pending = list(roots)
        seen = set()
        while pending:
            name = pending.pop()
            if name not in seen:
                seen.add(name)
                pending.extend(children[name])
        return seen

    if top != "betty_system" or below(top) != costs.keys():
        raise ValueError("unexpected top or unaccounted module type")
    if {k: v["instances"] for k, v in costs.items()} != report["elaborated_instances"]:
        raise ValueError("hierarchy and directly mapped instance counts differ")

    link = below("system_group")
    network = below("betty_network")
    if link & network != {"crc32_byte"}:
        raise ValueError("revisit attribution of shared module types")
    groups = {
        "LINK and coordination": link - network,
        "NETWORK": network - link,
        "All transport CRCs": link & network,
        "Mix, DSP, meters": below("system_mixer"),
        "Both TDM bridges": below("audio_bridge"),
        "Top and FLEX guard": {top} | below("flex_guard"),
    }
    # Costs already include every instance. Sum each type exactly once.
    if Counter(k for group in groups.values() for k in group) != Counter(costs.keys()):
        raise ValueError("revisit shared or unassigned logic")
    if children[top] != {
        "system_group",
        "betty_network",
        "system_mixer",
        "audio_bridge",
        "flex_guard",
    }:
        raise ValueError("revisit top-level boundaries")

    def total(names):
        return sum((Counter(costs[k]) for k in names), Counter())

    rows = {label: total(names) for label, names in groups.items()}
    rows["Transport subtotal"] = total(link | network)
    rows["Total"] = total(costs)
    return rows


if __name__ == "__main__":
    rows = breakdown(json.loads(Path(sys.argv[1]).read_bytes()))
    print("Group                     LUTs      FD  DSP48 RAMB18 RAMB36  LUT share")
    for name, row in rows.items():
        cells = " ".join(
            f"{row[k]:6}" for k in ("LUT", "FD", "DSP48", "RAMB18", "RAMB36")
        )
        print(f"{name:23} {cells} {row['LUT'] / rows['Total']['LUT']:9.2%}")
    print("Payload only, Mbit/s at 32 bits per slot")
    for rate in (48000, 96000, 192000):
        for slots in (12, 72, 144):
            print(rate, slots, f"{rate * slots * 32 / 1e6:.3f}")
