# SPDX-License-Identifier: MIT
"""Check arbitration, maintenance stalls, optional failover and storage budgets."""

import json
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

from history import History, Request, optional


def check(ok):
    if not ok:
        raise ValueError("history contract")


def trial():
    h = History()
    dry = (0x123456,)
    r = Request(0, 1, 1, 0, 1, 500)
    for _ in range(128):
        check(
            not h.offer(r)
            and h.step() is None
            and optional(dry, r, h.response, h.now) == dry
        )
    h.initialized = True
    check(h.offer(r))
    rejected = 0
    for bad in [
        r,
        replace(r, address=-4, tag=2),
        replace(r, words=17, tag=3),
        replace(r, tag=4, address=3),
        replace(r, tag=5, address=h.region - 4, words=2),
        replace(r, tag=6, payload=(1, 2)),
        replace(r, generation=0),
    ]:
        try:
            h.offer(bad)
        except ValueError:
            rejected += 1
    check(rejected == 7)
    h.reset()
    check(not h.response and not h.outstanding and not h.pending)
    h.initialized = True
    # Expired burst cannot affect history. A second read explicitly fails.
    late = replace(r, generation=h.generation, deadline=h.now + 5, payload=(7,))
    fault = replace(r, generation=h.generation, tag=2, deadline=h.now + 500)
    check(h.offer(late) and h.offer(fault) and not h.offer(replace(fault, tag=3)))
    for _ in range(80):
        check(h.step(busy=True) is None)
    done = []
    for _ in range(200):
        out = h.step(read_error=True)
        if out:
            done.append(out.error)
            check(optional(dry, fault, out, h.now) == dry)
    check(done == ["deadline", "read"] and not h.store)
    # 4 independent producers, 2 outstanding each, unique disjoint locations.
    counts = Counter()
    worst = 0
    shortest = 10000
    served = Counter()
    for frame in range(1024):
        origin = h.now
        patterns = {}
        for wr in (True, False):
            staged = []
            for client in range(4):
                for lane in range(2):
                    tag = frame * 16 + client * 2 + lane + (0 if wr else 8)
                    address = client * h.region + 64 * (2 * (frame % 256) + lane)
                    n = (1, 4, 8, 16)[(client + frame + lane) % 4]
                    if wr:
                        patterns[address] = tuple((tag << 12) + k for k in range(n))
                    req = Request(
                        client,
                        h.generation,
                        tag,
                        address,
                        n,
                        origin + 651,
                        patterns[address] if wr else None,
                    )
                    check(h.offer(req))
                    staged.append(req)
            bykey = {req.key: req for req in staged}
            while bykey:
                check(h.now < origin + 651)
                ready = h.now % 9 != 3
                before = h.response
                out = h.step(ready, busy=h.now % 67 in (5, 6, 7))
                if before and not ready:
                    check(h.response == before and out is None)
                if out is None:
                    continue
                req = bykey.pop(out.key)
                check(not out.error)
                if wr:
                    check(out.data == ())
                else:
                    check(optional(dry, req, out, h.now) == patterns[req.address])
                    check(optional(dry, req, out, req.deadline) == dry)
                    check(optional(dry, replace(req, generation=0), out, h.now) == dry)
                counts["write_bursts" if wr else "read_bursts"] += 1
                counts["words"] += req.words
                served[req.client] += 1
        worst = max(worst, h.now - origin)
        shortest = min(shortest, h.now - origin)
        while h.now < origin + 651:
            h.step()
    check(
        min(served.values()) == 4096
        and h.held
        and h.refresh_cycles
        and not h.outstanding
    )
    return {
        "calibration_refusals_before_reset": 128,
        "malformed_or_duplicate_rejections": rejected,
        "injected_errors": done,
        "frames": 1024,
        "clocks_per_frame": 651,
        "refresh_cycles_since_reset": h.refresh_cycles,
        "busy_cycles_since_reset": h.busy_cycles,
        "response_hold_cycles": h.held,
        "burst_limit_stalls": h.stalls,
        "frame_min_cycles": shortest,
        "frame_max_cycles": worst,
        "per_client": dict(served),
        **counts,
    }


def size(fs):
    # history duration or transform length, resident 32-bit words, reads,
    # writes per sample. FIR/adaptive assume hot taps retained on chip.
    rows = {
        "input_delay_12x1s": (12 * fs, 12, 12),
        "output_delay_14x1s": (14 * fs, 14, 14),
        "stereo_echo_2s": (4 * fs, 2, 2),
        "reverb_8x100ms": (8 * (fs // 10), 8, 8),
        "chorus_2x50ms": (fs // 10, 4, 2),
        "flange_2x10ms": (fs // 50, 4, 2),
        "fir_2x1024_cached": (4096, 0, 0),
        "adaptive_2x128_cached": (512, 0, 0),
        "aec_1x250ms_reference_and_weights": (fs // 2, fs // 2, fs // 4 + 1),
        "history_12x5s": (60 * fs, 0, 12),
        "loop_2x30s": (60 * fs, 2, 2),
        "fft_2x4096_complex_ping_pong": (32768, 2, 2),
        "network_72x10ms_duplex": (144 * (fs // 100), 144, 144),
    }
    bundles = {
        "mix_only": [],
        "time_fx": list(rows)[:6],
        "time_fx_loop": list(rows)[:6] + ["loop_2x30s"],
        "time_fx_loop_history": list(rows)[:6] + ["loop_2x30s", "history_12x5s"],
    }
    detail = {
        k: {"bytes": w * 4, "read_Bps": r * fs * 4, "write_Bps": p * fs * 4}
        for k, (w, r, p) in rows.items()
    }
    results = {}
    for name, keys in bundles.items():
        space = sum(detail[k]["bytes"] for k in keys)
        traffic = sum(detail[k]["read_Bps"] + detail[k]["write_Bps"] for k in keys)
        results[name] = {
            "bytes": space,
            "Bps": traffic,
            "smallest_MiB_with_20pct_free": next(
                (m for m in (0, 64, 128, 256) if space * 5 <= 4 * m * 2**20), None
            ),
            "fraction_of_budget": {
                "stream": round(traffic / (1.6e9 * 0.75 * 0.95), 6),
                "scattered": round(traffic / (1.6e9 * 0.25 * 0.95), 6),
            },
        }
    return {"scenarios": detail, "combined": results}


if __name__ == "__main__":
    result = {
        "scope": "Behavioral bursts. No DDR controller. Rates model a hypothetical x16 at 800 MT/s, 5% refresh, 75% or 25% useful transfer. FFT counts external streaming only. AEC is an illustrative uncached upper-cost case.",
        "test": trial(),
        "rates": {fs: size(fs) for fs in (48000, 96000, 192000)},
    }
    print(result["test"])
    Path(sys.argv[1]).write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
