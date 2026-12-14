# SPDX-License-Identifier: MIT
"""Control-side monitor. No sample-rate interrupt or per-sample readout."""

from dataclasses import dataclass
from math import log10, sqrt

LABELS = tuple(
    f"{kind} {i + 1}" for kind in ("Raw", "EQ", "Strip", "FLEX") for i in range(12)
) + ("Main L", "Main R")


def dbfs(x):
    return max(-150.0, 20 * log10(max(1e-9, x / (1 << 23))))


@dataclass(frozen=True)
class Reading:
    peak_db: float
    rms_db: float
    clipped: bool


def snapshot(read, attempts=3):
    """read(address) must implement two-clock register cycles."""
    for _ in range(attempts):
        if not read(0x119) & 1:
            continue
        tag = read(0x117)
        values = {}
        for i, name in enumerate(LABELS):
            word = read(0x300 + i)
            energy = read(0x340 + i) | (read(0x380 + i) << 32)
            values[name] = Reading(
                dbfs(word & 0xFFFFFF), dbfs(sqrt(energy)), bool(word >> 31)
            )
        if read(0x117) == tag and read(0x119) & 1:
            return tag, values
    raise TimeoutError("meter bank changed or is warming up")


def dynamics(read, i):
    if i not in range(12):
        raise ValueError("strip index")
    detail = read(0x3C0 + i)
    applied = read(0x108 + i) & 0x1FFFF
    return {
        "automatic_linear": (detail & 0x1FFFF) / 32768,
        "gate_closed": bool(detail & (1 << 17)),
        "sample_limited": bool(detail & (1 << 18)),
        "combined_reduction_db": max(0, -20 * log10(max(applied, 1) / 32768)),
    }


@dataclass
class Display:
    """Follow the peak at UI rate, hold 750 ms, then decay 20 dB/s."""

    peak: float = -150
    hold_until: float = 0
    previous: float = 0

    def update(self, now, value):
        if now < self.previous:
            raise ValueError("time reversal")
        self.peak = max(
            -150, self.peak - 20 * max(0, now - max(self.previous, self.hold_until))
        )
        if value >= self.peak:
            self.peak = value
            self.hold_until = now + 0.75
        self.previous = now
        return self.peak
