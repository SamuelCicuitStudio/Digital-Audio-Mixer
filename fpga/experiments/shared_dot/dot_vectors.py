# SPDX-License-Identifier: MIT
"""Signed FIR and boundary dot products. Preserve the full Python integer sum."""

import random
from pathlib import Path

import numpy as np
from scipy import signal


def generate(destination):
    rng = random.Random(0xB389)
    rows = []

    def dot(pairs, bubbles=False):
        total = 0
        for j, (x, k) in enumerate(pairs):
            total += x * k
            rounded = round_to_even(total, 29)
            y = max(-(2**31), min(2**31 - 1, rounded))
            if bubbles and rng.random() < 0.06:
                rows.append((0,) * 8)
            rows.append(
                (
                    0,
                    1,
                    int(j == 0),
                    int(j + 1 == len(pairs)),
                    x,
                    k,
                    y,
                    int(rounded != y),
                )
            )

    rows.append((1,) + (0,) * 7)
    dot([(123, 456)])
    rows.append((1,) + (0,) * 7)
    for x in (0, 1, -1, 3, -3, 2**31 - 1):
        dot([(x, 2**28)])
    dot([(-(2**31), -(2**31))] * 1024)
    dot([(-(2**31), 2**31 - 1)] * 1024)
    f = np.linspace(0, 1, 257)
    taps = signal.firwin2(65, f, 1 / (1 - 0.45 * (0.5 - 0.5 * np.cos(np.pi * f))))
    q = [round(x * (2**29)) for x in taps]
    history = [0] * 65
    for i in range(256):
        history = [
            2**26 if i == 0 else rng.randrange(-(2**27), 2**27) if i > 70 else 0
        ] + history[:-1]
        dot(list(zip(history, q, strict=True)), bubbles=i >= 128)
    rows.extend([(0,) * 8] * 4)
    destination.write_bytes(
        (
            str(len(rows))
            + "\n"
            + "".join(
                " ".join(f"{n & 0xFFFFFFFF:x}" for n in row) + "\n" for row in rows
            )
        ).encode("ascii")
    )


def round_to_even(x, shift):
    base, low = divmod(x, 2**shift)
    return base + int(low > 2 ** (shift - 1) or (low == 2 ** (shift - 1) and base % 2))


if __name__ == "__main__":
    build = Path(__file__).resolve().parents[2] / "build"
    build.mkdir(exist_ok=True)
    generate(build / "dot.hex")
