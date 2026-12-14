# SPDX-License-Identifier: MIT
"""Phase 1 deterministic stimuli with per-sample expected values."""

import hashlib
import json
import random
import sys
from pathlib import Path

from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from fixed_point.filters import ONE, Biquad, Fir, Lane, Meter
from floating_point.design import design, quantize
from floating_point.signals import waveforms

SEED = 0xB378
LO, HI = -(1 << 23), (1 << 23) - 1
FAST = 262143


def encode(row):
    return " ".join(f"{v & ((1 << bits) - 1):x}" for v, bits in row)


def pack(words):
    return sum((word & 0xFFFFFFFF) << (32 * i) for i, word in enumerate(words))


def lane_vectors():
    rng = random.Random(SEED)
    lane = Lane()
    widths = (4, 4, 32, 18, 18, 3, 1, 32, 32, 24, 1, 64, 1, 16, 24, 24)

    def command(op, address=0, value=0):
        if op == 1 and address < 13:
            lane.coeff[address] = value
        return encode(zip((op, address, value) + (0,) * 13, widths, strict=True))

    def push(x, k=32768, step=FAST, bypass=0, first=0):
        expected = lane.process(x, k, step, bypass, first)
        fields = (2, 0, x, k, step, bypass, first, *expected)
        return encode(zip(fields, widths, strict=True))

    yield command(0)
    yield command(1, 15, HI)
    for x in (HI, LO, HI, 1, -1, 0):
        yield push(x)
    for k in (-131072, 131071):
        for i in range(192):
            yield push(LO, k, first=int(i == 0))
    for x in (0, LO, HI, 1):
        for _ in range(64):
            yield push(x, bypass=1)
    for delay in (1, 8, 16, 24):
        yield command(3, 0, delay)
        lane = Lane()
        yield push(0)
        yield push(HI)

    for rate in (48000, 96000, 192000):
        yield command(0)
        lane = Lane()
        for i, c in enumerate(
            quantize(signal.firwin(8, 0.4)) + design(rate, 4200, "lowpass")[0]
        ):
            yield command(1, i, c)
        yield push(0)
        for x in [HI] + [0] * 255:
            yield push(x)
        for i in range(384):
            yield push(
                rng.randint(LO, HI), bypass=(i // 17) % 8, first=int(i % 27 == 0)
            )
        for i, c in enumerate(design(rate, 1600, "highpass")[0]):
            yield command(1, 8 + i, c)
        for i in range(128):
            yield push(HI if i < 32 else 0)
    for samples in waveforms(SEED, 128):
        for x in samples:
            yield push(
                x,
                rng.randint(-131072, 131071),
                rng.choice([0, 11, 1024, FAST]),
                rng.randrange(8),
                rng.randrange(2),
            )
    for i in range(8):
        yield command(1, i, 3 * ONE)
    for i in (8, 9, 10, 11, 12):
        yield command(1, i, 3 * ONE if i == 8 else 0)
    for x in (HI, LO):
        for _ in range(64):
            yield push(x, bypass=1)


def filter_vectors():
    rng = random.Random(SEED + 1)
    fir, iir = Fir(3), Biquad()
    coeff = design(96000, 12000, "lowpass")[0]
    for i in range(1024):
        x = rng.randint(-(2**31), 2**31 - 1)
        k = [rng.randint(-(2**31), 2**31 - 1) for _ in range(3)]
        if i < 8:
            x = -(2**31) if i < 4 else 2**31 - 1
            k = [-(2**31)] * 3
        if i == 512:
            coeff = design(96000, 20000, "highpass")[0]
        bypass = int(i % 17 == 7)
        y, c = fir.apply(x, k, bypass)
        z, d = iir.apply(x, coeff, bypass)
        yield encode(
            [
                (x, 32),
                (pack(k), 96),
                (pack(coeff), 160),
                (bypass, 1),
                (y, 32),
                (c, 1),
                (z, 32),
                (d, 1),
            ]
        )


def meter_vectors():
    rng = random.Random(SEED + 2)
    meter = Meter(32)
    for i in range(2048):
        x = [LO, HI, 0, 1, -1][i // 32] if i < 160 else rng.randint(LO, HI)
        if 160 <= i < 192:
            x = LO if i == 160 else 0
        reading = meter.push(x)
        peak, rms = reading or (0, 0)
        yield encode(
            [
                (x, 24),
                (i + 65520, 16),
                (int(reading is not None), 1),
                (peak, 24),
                (rms, 24),
            ]
        )


def decay_vectors():
    for fs in (48000, 96000, 192000):
        words = design(fs, 20, "lowpass")[0]
        yield encode([(pack(words), 160), (fs // 4, 16)])


def generate():
    path = ROOT / "build" / "vectors"
    path.mkdir(parents=True, exist_ok=True)
    manifest = {"seed": SEED}
    constants = []
    for name, stimulus in (
        ("lane", lane_vectors),
        ("filters", filter_vectors),
        ("meter", meter_vectors),
        ("decay", decay_vectors),
    ):
        lines = list(stimulus())
        data = ("\n".join(lines) + "\n").encode("ascii")
        (path / f"{name}.hex").write_bytes(data)
        manifest[name] = {
            "rows": len(lines),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        constants.append(f"localparam {name.upper()}_ROWS={len(lines)};")
    (path / "phase1.vh").write_text("\n".join(constants) + "\n", encoding="ascii")
    (path / "phase1.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="ascii"
    )
    print(manifest)


if __name__ == "__main__":
    generate()
