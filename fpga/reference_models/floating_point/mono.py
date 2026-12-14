# SPDX-License-Identifier: MIT
"""Compile a mono channel profile from up to eight independent bell handles."""

import math
from dataclasses import dataclass

from floating_point.strip import SCALE, equalizer, preset


@dataclass(frozen=True)
class Bell:
    hz: float
    db: float
    q: float

    def row(self, rate):
        if not (
            20 <= self.hz <= 20000 and -15 <= self.db <= 15 and 0.3 <= self.q <= 12
        ):
            raise ValueError("Point outside the controller range")
        codes = equalizer("peaking", rate, self.hz, self.q, self.db)
        cosine = math.cos(2 * math.pi * self.hz / rate)
        # Close to DC the pole angle depends on the difference between
        # two nearly equal words. Preserve unity DC and Nyquist and choose
        # the nearest angle given the already quantized second pole term.
        if SCALE * (1 - cosine) < 2048:
            codes[2] = SCALE - codes[4] - codes[0]
            codes[3] = round((SCALE - codes[4]) * cosine)
            codes[1] = -codes[3]
        return codes


def mono(rate, points, *, hp=65, lp=18000, **dynamics):
    if rate not in (48000, 96000, 192000) or len(points) > 8:
        raise ValueError("Unsupported rate or more than eight points")
    if any(x is not None and not 20 <= x <= 20000 for x in (hp, lp)) or (
        hp is not None and lp is not None and hp >= lp
    ):
        raise ValueError("Invalid passband")
    identity = [SCALE, 0, 0, 0, 0]
    bands = [identity if p is None else p.row(rate) for p in points]
    bands.extend([[SCALE, 0, 0, 0, 0]] * (8 - len(points)))
    rows = [
        equalizer("dc", rate, 10),
        identity if hp is None else equalizer("highpass", rate, hp),
        *bands,
        identity if lp is None else equalizer("lowpass", rate, lp),
        equalizer("bandpass", rate, 6500, 1.4),
    ]
    return preset(rows, count=12, **dynamics)


def edit_steps(rate, current, target):
    """Yield validated steps. The caller controls their timing and coalesces drags."""
    current.row(rate)
    target.row(rate)
    octaves = math.log2(target.hz / current.hz)
    width = math.log2(target.q / current.q)
    db = target.db - current.db
    count = math.ceil(max(1, abs(octaves) * 24, abs(width) * 24, abs(db) * 4))
    for i in range(1, count):
        t = i / count
        point = Bell(
            current.hz * 2 ** (octaves * t),
            current.db + db * t,
            current.q * 2 ** (width * t),
        )
        point.row(rate)
        yield point
    yield target
