# SPDX-License-Identifier: MIT
"""Device-timed model of pacing, FIFO drift and supported network profiles."""

import json
import math
import random
import sys
from dataclasses import replace
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "reference_models"))
from pc_peer import RATES, TIME_MASK, Packet, Playout, loopback, pattern


def drift(fs, ppm):
    # One second per accelerated iteration. Compare an unpaced 512-frame
    # host buffer with feed-forward pacing based on successive device counts.
    duration = 86400
    error = minimum = maximum = 0
    estimate = 0
    count = 0
    raw = 0
    for n in range(1, duration + 1):
        sample = round(n * fs * (1 + ppm / 1e6))
        deviation = sample - count - fs
        raw += deviation
        error += deviation - estimate
        maximum = max(maximum, error)
        minimum = min(minimum, error)
        estimate = deviation
        count = sample
    if max(maximum, -minimum) > 20 or abs(raw - round(fs * ppm * duration / 1e6)) > 1:
        raise AssertionError("drift")
    return {
        "ppm": ppm,
        "seconds": duration,
        "free_running_samples": raw,
        "seconds_to_half_512": round(256e6 / (abs(ppm) * fs), 3),
        "paced_error_min_max": [minimum, maximum],
        "last_counter": count,
    }


def jitter(fs, depth):
    # Model a scheduled sender whose wakeup error is typically within
    # +/-40 us, with an injected 0.8 ms pause every 4096 frames.
    rng = random.Random(0xB377)
    frames = 32768
    events = []
    lead = min(depth // 2, 192)
    for k in range(frames):
        shift = round(rng.uniform(-40, 40) * fs / 1e6)
        stamp = k - lead + shift
        stall = (k // 4096) * 4096 + 1024
        if stall <= stamp < stall + fs * 0.0008:
            stamp = stall + math.ceil(fs * 0.0008)
        events.append((stamp, k))
    # Serialize one packet at a time, including preamble, FCS and IFG.
    wire = 378 * 8 * fs / 1e9
    last = -1e6
    late = early = 0
    for start, k in sorted(events):
        last = max(start, last) + wire
        if last >= k:
            late += 1
        elif k - math.floor(last) >= 256:
            early += 1
    return {
        "host_frames": depth,
        "host_bytes_one_way": depth * 72 * 4,
        "host_ms": round(depth * 1000 / fs, 5),
        "transmit_lead_samples": lead,
        "late": late,
        "outside_256": early,
        "simulated_frames": frames,
    }


def traffic(fs):
    count = 0
    for n in [0, (1 << 32) - 1, (1 << 64) - 1]:
        start = (n - 8) & TIME_MASK
        q = Playout(fs, 72, start, 256)
        for i in range(255, -1, -1):
            p = pattern(2, (start + i) & TIME_MASK, fs, 72)
            if not q.insert(Packet.read(p.pack())):
                raise AssertionError("reorder")
        if q.insert(p) or q.insert(replace(p, generation=8)):
            raise AssertionError("rejection")
        for i in range(256):
            if q.play() != pattern(2, (start + i) & TIME_MASK, fs, 72).pcm:
                raise AssertionError("timestamp")
            count += 1
        if q.high != 256 or q.lost or q.refused != 2:
            raise AssertionError("counters")
    # Local UDP only, paced by completions, never a line-rate assertion.
    return {"parsed_and_played": count, "localhost_datagrams": loopback(fs, 72, 2048)}


def run():
    record = {
        "model": "synthetic scheduled sender and exact device-count feedback, 72 channels per direction",
        "limits": "No real network timing, OS callback, converter clock, SRC quality or hardware soak. One second ideal timestamps. Fixed device window of 256, host ring varied.",
        "seed": 0xB377,
        "rates": {},
    }
    for fs in RATES:
        rates = {
            "drift": [drift(fs, p) for p in (-100, -50, -10, 10, 50, 100)],
            "jitter": [jitter(fs, n) for n in (32, 64, 128, 256, 512, 1024)],
            "peer": traffic(fs),
            "link_bps": {str(b): (345 + 2 * b) * 8 * fs for b in (0, 38, 60)},
            "link_segments_by_leader": {str(pos): [pos, 5 - pos] for pos in range(6)},
            "network_per_direction_bps": 378 * 8 * fs,
            "management_body_limit": 80 if fs == 192000 else 256,
        }
        if rates["jitter"][0]["late"] <= 0 or rates["jitter"][-1]["late"]:
            raise AssertionError("jitter control")
        record["rates"][fs] = rates
        print("PASS network", fs, rates["peer"], [d["late"] for d in rates["jitter"]])
    Path(sys.argv[1]).write_text(
        json.dumps(record, indent=2) + "\n", encoding="ascii", newline="\n"
    )


if __name__ == "__main__":
    run()
