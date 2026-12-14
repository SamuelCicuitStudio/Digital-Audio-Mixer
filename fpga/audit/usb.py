# SPDX-License-Identifier: MIT
"""Charge for indivisible sample frames, including asynchronous rate error."""

import argparse
import json
from collections import Counter
from pathlib import Path


def intervals(rate, ppm):
    phase = 0
    counts = Counter()
    for _ in range(80_000):
        phase += rate * (1_000_000 + ppm)
        size, phase = divmod(phase, 8_000_000_000)
        counts[size] += 1
    expected = rate * 10 * (1_000_000 + ppm) // 1_000_000
    if sum(k * v for k, v in counts.items()) != expected:
        raise ValueError("frame accounting")
    return counts


def profile(rate):
    runs = {p: intervals(rate, p) for p in (-200, -100, -50, -10, 0, 10, 50, 100, 200)}
    maximum = max(max(x) for x in runs.values())
    rows = []
    for width in (4, 3):
        frame = 12 * width
        limit = 1024 // frame
        tx = (maximum + limit - 1) // limit
        nominal = frame * rate // 8000
        if tx > 3:
            raise ValueError("over capacity")
        rows.append(
            {
                "container_bytes": width,
                "bytes_per_frame": frame,
                "nominal_bytes": nominal,
                "peak_bytes": maximum * frame,
                "transactions_at_peak": tx,
                "frames_per_1024_bytes": limit,
                "duplex_payload_bps": frame * rate * 16,
                "excess_intervals_per_run_at_one_transaction": {
                    p: sum(n for k, n in counts.items() if k > limit)
                    for p, counts in runs.items()
                },
                "one_transaction_max_channels_at_peak": 1024 // (width * maximum),
            }
        )
    return {
        "rate": rate,
        "tdm8_hz": rate * 8 * 32,
        "samples_per_microframe_histogram_by_ppm": runs,
        "one_direction": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rates = [profile(fs) for fs in (48000, 96000, 192000)]
    if [[row["transactions_at_peak"] for row in r["one_direction"]] for r in rates] != [
        [1, 1],
        [1, 1],
        [2, 1],
    ]:
        raise ValueError("unexpected envelope")
    result = {
        "scope": "High-Speed payload model only. Twelve local channels each direction, one endpoint per direction at 125 us, 80,000 intervals per clock error. Assume ideal explicit feedback, no bus, controller or host tests.",
        "profiles": rates,
    }
    args.output.write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print([(r["rate"], [p["peak_bytes"] for p in r["one_direction"]]) for r in rates])
