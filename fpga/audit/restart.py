# SPDX-License-Identifier: MIT
"""Executable supervisor specification. No guest, converter or device control."""

import hashlib
import json
import struct
import sys
from dataclasses import dataclass, field
from itertools import permutations, product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference_models"))
from floating_point.mono import Bell, mono
from floating_point.strip import Controls

RATES = (48000, 96000, 192000)
STEPS = (
    "mute_and_drain",
    "isolate_and_reset",
    "reference_locked",
    "rebuild_scene",
    "prime_queues",
    "fresh_lease",
    "common_tick",
    "fade_in_complete",
)


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def profile(fs):
    require(fs in RATES, "rate")
    # Requested times are in seconds across rate changes. Use peak mode.
    c = Controls(
        attack=round(32768 / (fs * 0.002)),
        release=round(32768 / (fs * 0.005)),
        hold=round(0.003 * fs),
        gate_hold=round(0.01 * fs),
    )
    words = mono(fs, [Bell(1850, -3.0, 2.5)], controls=c)
    link_bytes = 325 + 20
    network_bytes = 366 + 12  # BP1 including preamble and FCS, then gap
    params = {
        "rate_hz": fs,
        "short_interval": 125000000 // fs,
        "tdm8_bclk_hz": 256 * fs,
        "delay_25ms_samples": round(0.025 * fs),
        "playout_lead_0_5ms": round(0.0005 * fs),
        "usb_nominal_frames_per_microframe": fs // 8000,
        "usb_nominal_local_12x24_bytes": 36 * (fs // 8000),
        "link_bps_each_way_before_coding": link_bytes * 8 * fs,
        "network_bps_each_way_with_gap": network_bytes * 8 * fs,
        "network_tx_bps_with_test_arp_and_gaps": (network_bytes + 72 + 12) * 8 * fs,
        "scene_sha256": hashlib.sha256(
            b"".join(struct.pack("<I", x & 0xFFFFFFFF) for x in words)
        ).hexdigest(),
        "attack_step": c.attack,
        "release_step": c.release,
        "hold_samples": c.hold,
        "gate_hold_samples": c.gate_hold,
    }
    require(
        params["short_interval"] >= 616
        and params["playout_lead_0_5ms"] < 256
        and params["network_bps_each_way_with_gap"] <= 10**9,
        "admission",
    )
    return params


@dataclass
class Restart:
    members: tuple
    epoch: int
    target: dict
    at: int = 0
    seen: set = field(default_factory=set)
    failed: bool = False

    def __post_init__(self):
        if (
            not 1 <= len(self.members) <= 6
            or len(set(self.members)) != len(self.members)
            or any(type(m) is not int or m not in range(6) for m in self.members)
            or not 1 <= self.epoch < 2**32
        ):
            raise ValueError("invalid membership or epoch")

    @property
    def released(self):
        return not self.failed and self.at == len(STEPS)

    def abort(self):
        self.failed = True
        self.seen.clear()

    def acknowledge(self, member, epoch, stage, digest, ok=True):
        if (
            self.failed
            or self.released
            or epoch != self.epoch
            or stage != STEPS[self.at]
        ):
            return False
        if (
            not ok
            or member not in self.members
            or digest != self.target["scene_sha256"]
        ):
            self.abort()
            return False
        if member in self.seen:
            return False
        self.seen.add(member)
        if len(self.seen) == len(self.members):
            self.at += 1
            self.seen.clear()
        return True


def exercise():
    plans = {fs: profile(fs) for fs in RATES}
    require(len({p["scene_sha256"] for p in plans.values()}) == 3, "stale coefficients")
    counts = {
        "released": 0,
        "aborted": 0,
        "withheld": 0,
        "rejected": 0,
        "bad_groups": 0,
    }
    for ids in ((0, 0), (1, 6), (-1, 0), (), tuple(range(7))):
        try:
            Restart(ids, 2, plans[48000])
        except ValueError:
            counts["bad_groups"] += 1
        else:
            raise ValueError("illegal membership accepted")
    for old, new in permutations(RATES, 2):
        for width, fault in product((1, 2, 3, 6), range(-1, len(STEPS))):
            members = tuple(reversed(range(width)))
            s = Restart(members, 3, plans[new])
            signature = plans[new]["scene_sha256"]
            for n, step in enumerate(STEPS):
                require(not s.released, "premature unmute")
                require(not s.acknowledge(0, 2, step, signature), "old epoch")
                require(
                    not s.acknowledge(0, 3, STEPS[(n + 1) % len(STEPS)], signature),
                    "out of order",
                )
                counts["rejected"] += 2
                for m in members:
                    if m == 0 and n == fault:
                        require(not s.released and s.at == n, "member missing")
                        counts["withheld"] += 1
                        if n == 3:
                            require(
                                not s.acknowledge(
                                    m, 3, step, plans[old]["scene_sha256"]
                                ),
                                "old profile",
                            )
                        elif n % 2:
                            s.abort()
                        else:
                            require(
                                not s.acknowledge(m, 3, step, signature, False),
                                "negative reply",
                            )
                        require(
                            not s.acknowledge(m, 3, step, signature) and not s.released,
                            "late recovery",
                        )
                        break
                    require(s.acknowledge(m, 3, step, signature), "valid confirmation")
                    require(not s.acknowledge(m, 3, step, signature), "duplicate")
                    counts["rejected"] += 1
                if s.failed:
                    break
            require(s.released == (fault < 0), "release condition")
            counts["released" if s.released else "aborted"] += 1
    return {
        "scope": "Supervisor reference only. Checks acknowledgement ordering, simulated failures and digital profile calculations. Assumes trusted confirmations. No PLL, driver, MCU, PHY or analog measurements.",
        "profiles": plans,
        "sequences": list(permutations(RATES, 2)),
        "members": [1, 2, 3, 6],
        "steps": STEPS,
        "results": counts,
    }


if __name__ == "__main__":
    result = exercise()
    Path(sys.argv[1]).write_text(
        json.dumps(result, indent=2) + "\n", encoding="ascii", newline="\n"
    )
    print(result["results"])
