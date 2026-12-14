# SPDX-License-Identifier: MIT
"""Compile a topologically ordered mixer graph for the sparse FPGA MAC."""

from dataclasses import dataclass
from math import cos, pi, sin

UNITY = 32768
SEED = 0x42545901


def pan(position):
    if not -1 <= position <= 1:
        raise ValueError("Pan outside range")
    angle = (position + 1) * pi / 4
    return cos(angle), sin(angle)


def balance(position):
    if not -1 <= position <= 1:
        raise ValueError("Balance outside range")
    return min(1, 1 - position), min(1, 1 + position)


def reduce_sum(x, bits):
    integer, frac = divmod(x, 1 << bits)
    halfway = 1 << (bits - 1)
    rounded = integer + int(frac > halfway or (frac == halfway and integer % 2))
    result = min(2**31 - 1, max(-(2**31), rounded))
    return result, result != rounded


def checksum(words):
    c = SEED
    for w in words:
        c = ((c << 5) & 0xFFFFFFFF) ^ (c >> 27) ^ w
    return c


@dataclass(frozen=True)
class Graph:
    names: tuple
    rows: tuple

    @property
    def words(self):
        return [
            (int(i == len(row) - 1) << 26) | (src << 18) | (k & 0x3FFFF)
            for row in self.rows
            for i, (src, k) in enumerate(row)
        ]

    @property
    def ticks(self):
        return sum(len(row) + 7 for row in self.rows)

    def mix(self, samples):
        if any(
            not 0 <= i < 192 or not -(2**31) <= x < 2**31 for i, x in samples.items()
        ):
            raise ValueError("Invalid stream")
        bank = {i: (x, False, False) for i, x in samples.items()}
        out = []
        for i, row in enumerate(self.rows):
            wide = 0
            lost = False
            for src, k in row:
                sample, partial, _ = bank.get(src, (0, True, False))
                wide += sample * k
                lost |= partial and k != 0
            x, clip = reduce_sum(wide, 15)
            bank[192 + i] = (x, lost, clip)
            out.append(bank[192 + i])
        return out

    def transition(self, previous, samples, step):
        if previous.names != self.names or not 1 <= step <= 16:
            raise ValueError("Transition layout mismatch")
        new = self.mix(samples)
        if step == 16:
            return new
        result = []
        for (x, p, c), (y, q, d) in zip(previous.mix(samples), new):
            value, clip = reduce_sum(x * (16 - step) + y * step, 4)
            result.append((value, p or q, c or d or clip))
        return result


def compile_graph(buses, *, available=range(192), budget=480):
    """A reference by name is a dependency. Numeric IDs are external only."""
    if not 1 <= len(buses) <= 64:
        raise ValueError("Bus capacity")
    order = {}
    rows = []
    visiting = set()

    def visit(name):
        if name in visiting or name not in buses:
            raise ValueError("Feedback or unknown bus")
        if name not in order:
            visiting.add(name)
            row = []
            for src, scale in buses[name]:
                if isinstance(src, str):
                    src = visit(src)
                elif (
                    not isinstance(src, int)
                    or not 0 <= src < 192
                    or src not in available
                ):
                    raise ValueError("Source unavailable for this profile")
                k = round(scale * UNITY)
                if not -131072 <= k <= 131071:
                    raise ValueError("Gain overflow")
                if k:
                    row.append((src, k))
            order[name] = 192 + len(rows)
            rows.append(tuple(row or [(0, 0)]))
            visiting.remove(name)
        return order[name]

    for name in buses:
        visit(name)
    graph = Graph(tuple(order), tuple(rows))
    if len(graph.words) > 1023 or graph.ticks > budget:
        raise ValueError("Overbooked route table")
    return graph


def local(mask, *, playback=72, insert=False, fader=1, budget=480):
    """A set bit enables its ADC. Clear bits drive DAC sends from Main."""
    if not 0 <= mask < 4096:
        raise ValueError("FLEX mask")
    inputs = [i for i in range(12) if mask >> i & 1]
    base = 12 if insert else 0
    buses = {}
    for j, name in enumerate(("Main L", "Main R")):
        buses[name] = [(base + i, fader * pan((i % 3) - 1)[j]) for i in inputs]
        if playback is not None:
            buses[name].append((playback + j, 1))
    for i in range(12):
        buses[f"FLEX {i + 1}"] = (
            [] if i in inputs else [(("Main L", "Main R")[i % 2], 1)]
        )
    return compile_graph(
        buses, available={i + base for i in inputs} | {72, 73}, budget=budget
    )


def console(
    *,
    insert=True,
    mute=(),
    solo=(),
    destructive=False,
    listen="PFL",
    input_gain=0.75,
    output_gain=0.8,
    dca=0.5,
    position=0,
    stereo=0.25,
):
    """Example scene with stereo-linked channels 0/1, a mono channel and host."""
    if listen not in ("AFL", "PFL") or (solo and not destructive):
        raise ValueError("Solo-in-place needs explicit authorization")
    rows = {}
    for i in range(3):
        rows[f"pre{i}"] = [(i + 12 if insert else i, 1)]
        off = i in mute or (solo and i not in solo)
        rows[f"post{i}"] = [(f"pre{i}", 0 if off else input_gain * dca)]
    rows["aux pre"] = [(f"pre{i}", 0.25) for i in range(3)]
    for j, side in enumerate("LR"):
        rows[f"aux {side}"] = [(f"post{j}", 0.75)]
        rows[f"group {side}"] = [
            (f"post{j}", balance(stereo)[j]),
            ("post2", pan(position)[j]),
        ]
        rows[f"Main {side}"] = [(f"group {side}", output_gain), (72 + j, 0.5)]
    rows["matrix"] = [("Main L", 0.5), ("Main R", 0.5)]
    rows["minus host"] = [("group L", 0.5), ("group R", 0.5)]
    rows["monitor"] = [("pre2" if listen == "PFL" else "post2", 1)]
    rows["sidechain"] = [(2, 1)]
    rows["raw record"] = [(0, 1)]
    rows["processed record"] = [("pre0", 1)]
    rows["post EQ record"] = [(24, 1)]
    return compile_graph(rows)
