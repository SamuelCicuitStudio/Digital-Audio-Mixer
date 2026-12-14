# SPDX-License-Identifier: MIT
"""Compile 36 distinct mono presets and expected parallel digital paths."""

import random
import sys
from pathlib import Path

from numeric import POINTS, RATES, Bell, Controls, Curve, Strip, mono


def configuration(rate, lane):
    points = [Bell(hz, db * (1 - lane / 18), q + 0.05 * lane) for hz, db, q in POINTS]
    return mono(
        rate,
        points,
        hp=35 + 5 * lane,
        lp=18500 - 300 * lane,
        controls=Controls(
            gate=True,
            gate_hold=3 + lane,
            rms=bool(lane % 2),
            auto=("off", "alc", "agc")[lane % 3],
            trim=(-1 if lane % 4 == 1 else 1) * (30000 + lane * 512),
            ceiling=3300000 + lane * 120000,
            attack=1200 + 50 * lane,
            release=90 + lane * 2,
        ),
        dynamics=Curve(-18 + lane / 2, 3, 6, -48, 2),
        deess=Curve(-26 + lane / 3, 4, 4),
    )


def pack(codes, w):
    return sum((v & ((1 << w) - 1)) << (w * i) for i, v in enumerate(codes))


def main(folder):
    folder.mkdir(exist_ok=True, parents=True)
    rng = random.Random(310519)
    with (
        (folder / "samples.hex").open("w", encoding="ascii", newline="\n") as data,
        (folder / "lanes.hex").open("w", encoding="ascii", newline="\n") as cfg,
    ):
        for rate in RATES:
            presets = [configuration(rate, i) for i in range(12)]
            for p in presets:
                print(*(f"{w & 0xFFFFFFFF:x}" for w in p), file=cfg)
            for source in range(13):
                strips = [Strip(p) for p in presets]
                mix = [32] * 12
                for n in range(16 if source < 12 else 512):
                    bypass = 0
                    samples = []
                    results = []
                    gains = []
                    for i, s in enumerate(strips):
                        x = (
                            rng.randint(-(1 << 23), (1 << 23) - 1)
                            if source == 12
                            else (1 << 21 if source == i and n == 0 else 0)
                        )
                        if source == 12 and (n + 5 * i) % 128 < 49:
                            bypass |= 1 << i
                            mix[i] = max(0, mix[i] - 1)
                        else:
                            mix[i] = min(32, mix[i] + 1)
                        y, _, gain, *_ = s.apply(x, 0, mix=mix[i])
                        if source < 12 and i != source and y:
                            raise ValueError("crosstalk")
                        samples.append(x)
                        results.append(y)
                        gains.append(gain)
                    print(
                        f"{pack(samples, 24):x} {bypass:x} {pack(results, 24):x} {pack(gains, 17):x}",
                        file=data,
                    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
