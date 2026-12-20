# SPDX-License-Identifier: MIT
"""Host-side scene compiler for the live profile. No hardware access."""

from dataclasses import dataclass
from math import cos, pi, sin

from .fabric import checksum, compile_graph

SCALE = 1 << 29
UNITY = (SCALE, 0, 0, 0, 0)
RATES = (48000, 96000)


@dataclass(frozen=True)
class Band:
    hz: float
    db: float
    q: float

    def quantize(self, rate):
        if rate not in RATES or not 20 <= self.hz <= min(20000, 0.45 * rate):
            raise ValueError("Frequency or rate out of range")
        if not 0.3 <= self.q <= 40 or not -24 <= self.db <= 12:
            raise ValueError("Gain or Q out of range")
        if self.db == 0:
            return UNITY
        angle = 2 * pi * self.hz / rate
        alpha = sin(angle) / (2 * self.q)
        a = 10 ** (self.db / 40)
        terms = (1 + alpha*a, -2*cos(angle), 1 - alpha*a, 2*cos(angle), alpha/a - 1)
        words = tuple(round(SCALE * x / (1 + alpha/a)) for x in terms)
        f1, f2 = words[-2:]
        if any(not -(1 << 31) <= w < 1 << 31 for w in words):
            raise ValueError("Unrepresentable coefficient")
        if abs(f2) >= SCALE or abs(f1) >= SCALE - f2:
            raise ValueError("Unstable after quantization")
        return words


def page(channel):
    """Physical order, zero-based FLEX 0..11, Main L/R 12..13."""
    if not 0 <= channel < 14:
        raise ValueError("Unknown destination")
    return 0x2000 + channel * 128


def bank(channel, rate, eq=(), cuts=()):
    """Upload one inactive bank. Confirm pending=0 before sending."""
    if rate not in RATES or len(eq) > 6 or len(cuts) > 4 or any(c.db >= 0 for c in cuts):
        raise ValueError("Require six or fewer EQ bands and up to four cuts")
    rows = [b.quantize(rate) for b in eq] + [UNITY] * (6 - len(eq))
    rows += [b.quantize(rate) for b in cuts] + [UNITY] * (4 - len(cuts))
    base = page(channel)
    return [(base + 5*i + j, v & 0xffffffff)
            for i, row in enumerate(rows) for j, v in enumerate(row)] + [(base + 64, 1)]


def suggest(rate, reading, expected_bus):
    """Decode the advisory latch. Returning a Band never changes a live mix."""
    if rate not in RATES or not 0 <= expected_bus < 14 or reading >> 28 != expected_bus:
        return None
    period = reading & 65535
    if not period:
        return None
    frequency = 16 * rate / period
    if 20 <= frequency <= min(rate / 3, 20000):
        return Band(frequency, -9, 18)
    return None


def cue(mode, gain, channel=0):
    limits = {"off": 1, "pfl": 12, "afl": 14, "main": 1}
    if mode not in limits or not 0 <= channel < limits[mode] or not 0 <= gain <= 1:
        raise ValueError("Cue out of range")
    return 0x0d00, (round(gain * 32768) << 16) | (list(limits).index(mode) << 4) | channel


def show(bass=0.0625, house=0.0625):
    """Eight post-strip sources and USB 1/2, four independent mono sends."""
    if not 0 <= bass <= 0.25 or not 0 <= house <= 0.09375:
        raise ValueError("Mix exceeds the demonstration headroom")
    sources = [*range(12, 20), 24, 25]
    rows = {side: [(src, house) for src in sources] for side in ("L", "R")}
    for socket in range(12):
        rows[socket] = [] if socket < 8 else [
            (src, bass if socket == 11 and src == 15 else 0.0625) for src in sources
        ]
    return compile_graph(rows, budget=184)


def scene_words(graph, frame, generation):
    if graph.ticks > 184 or graph.names != ("L", "R", *range(12)):
        raise ValueError("Matrix order or capacity")
    if not 0 <= frame < 2**32 or not 0 <= generation < 256:
        raise ValueError("Invalid scene tag")
    return [(2, frame), (3, generation), (0x900, 0),
            *((0x901, word) for word in graph.words), (0x902, checksum(graph.words))]


def spi_frame(addr, data=0, *, read=False):
    """One mode-0 frame. The reply is clocked during the next transfer."""
    frame = bytes([0x51 if read else 0xa2]) + addr.to_bytes(2, "big") + data.to_bytes(4, "big")
    crc = 0
    for byte in frame:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ (7 if crc & 128 else 0)) & 255
    return frame + bytes([crc])
