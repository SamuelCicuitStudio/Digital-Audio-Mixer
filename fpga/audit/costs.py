# SPDX-License-Identifier: MIT
"""Direct specialized xc7 cells only. Each instantiated cell counted once."""

import json
import sys
from collections import Counter
from pathlib import Path

GROUPS = {
    "Input processing": "betty_strip dot_with_error linked_dynamics strip_bank strip_eq strip_output",
    "Observers": "meter_bank peak_rms",
    "LINK": "system_group gateway gateway_advert line_map link_path link_rx link_stamps link_sync link_tx map_lease",
    "NETWORK": "betty_network mac_rx mac_tx pcm_packet playout",
    "Serial bridges": "audio_bridge frame_fifo reset_release serial_audio",
    "Mix and control": "betty_system system_mixer betty_fabric route_table bus_mac flex_guard",
    "Shared definitions": "crc32_byte round_sat",
}


def group(report):
    costs = json.loads(report.read_bytes())["xc7_direct_cost_by_type"]
    results = {}
    seen = set()
    for label, modules in GROUPS.items():
        row = Counter()
        for key in modules.split():
            if key in seen:
                raise ValueError(key)
            seen.add(key)
            if key not in costs and key not in ("meter_bank", "flex_guard"):
                raise ValueError(key)
            row.update(costs.get(key, {}))
        results[label] = dict(row)
    if costs.keys() - seen:
        raise ValueError("missing costs")
    results["Total"] = dict(sum((Counter(d) for d in results.values()), Counter()))
    return results


if __name__ == "__main__":
    baseline, guarded, out = map(Path, sys.argv[1:])
    result = {"baseline": group(baseline), "guarded": group(guarded)}
    for k, v in result["guarded"].items():
        print(
            k,
            *[v.get(tag, 0) for tag in ("LUT", "FD", "DSP48", "RAMB18", "RAMB36")],
            v.get("LUT", 0) - result["baseline"][k].get("LUT", 0),
        )
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n")
