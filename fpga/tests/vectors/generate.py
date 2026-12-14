# SPDX-License-Identifier: MIT
"""Write hexadecimal transactions with expected post-edge outputs for the HDL bench."""

import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from fixed_point.arithmetic import Arithmetic
from floating_point.signals import gain_reference, waveforms

SEED = 0xB377
LO, HI = -(1 << 23), (1 << 23) - 1
FAST = (1 << 18) - 1
WIDTHS = (1, 1, 1, 1, 24, 18, 18, 18, 1, 24, 1, 48, 1)


def stimulus():
    yield 1, 0, 0, 0, 0, 0, 0
    for gain in (32768, 16384, -32768, 0, 131071, -131072):
        yield 0, 1, 1, 0, 0, gain, FAST
        for sample in (0, LO, HI, 1, -1, 3, -3, 5, -5, LO + 1, HI - 1):
            yield 0, 1, 0, 0, sample, gain, FAST
    for x in (LO, HI):
        for i in range(150):  # force both signs of 48-bit overflow
            yield 0, 1, int(i == 0), 0, x, -131072, FAST
        yield 0, 1, 1, 1, HI, 32768, 0
        yield 1, 1, 0, 1, LO, 0, 0
    for data in waveforms(SEED):
        for i, sample in enumerate(data):
            yield 0, 1, int(i % 64 == 0), 0, sample, (40000 if i < 512 else -12000), 173
    rng = random.Random(SEED)
    for i in range(4096):
        yield (
            int(i % 701 == 0),
            int(rng.random() > 0.1),
            rng.randrange(2),
            rng.randrange(2),
            rng.randint(LO, HI),
            rng.randint(-131072, 131071),
            rng.choice((0, 1, 99, 32768, FAST, rng.randrange(FAST))),
        )
    yield 0, 0, 0, 0, 0, 0, 0


def generate(directory):
    directory.mkdir(parents=True, exist_ok=True)
    model = Arithmetic()
    lines = []
    gain_clips = mac_clips = compared = 0
    for inputs in stimulus():
        before = model.pending
        outputs = model.cycle(*inputs)
        if outputs[1] and not before[3]:
            if outputs[2] != gain_reference(*before[:2]):
                raise ValueError(
                    "Fixed-point gain disagrees with floating-point reference"
                )
            compared += 1
        gain_clips += outputs[3]
        mac_clips += outputs[5]
        lines.append(
            " ".join(
                f"{v & ((1 << n) - 1):x}" for v, n in zip(inputs + outputs, WIDTHS)
            )
        )
    data = ("\n".join(lines) + "\n").encode("ascii")
    (directory / "vectors.hex").write_bytes(data)
    (directory / "count.vh").write_text(
        f"localparam ROWS={len(lines)};\n", encoding="ascii"
    )
    summary = {
        "seed": SEED,
        "transactions": len(lines),
        "float_checks": compared,
        "gain_clips": gain_clips,
        "mac_clips": mac_clips,
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    (directory / "vectors.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    print(generate(ROOT / "build" / "vectors"))
