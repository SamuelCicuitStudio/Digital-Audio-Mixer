# SPDX-License-Identifier: MIT
"""Offline arithmetic and byte budget for one group Main. No production codec change."""

import hashlib
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
import link

MASK = (1 << 45) - 1
BOUND = 12 << 40  # PCM24 times signed Q3.15, up to twelve local terms per side
PAD = slice(36, 321, 4)  # last byte of each PCM word after the header and bitmap


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pack_group(raw, parts, owner, scene):
    # Reuse only padding. Six ordered pairs (540 bits), six presence bits,
    # six reserved zeros, a byte for PA position and two bytes for scene.
    body = bytearray(link.checked(raw))
    require(len(body) == 321 and body[2] == 1 and not any(body[PAD]), "original layout")
    field = 0
    present = 0
    for box in range(6):
        if box in parts:
            present |= 1 << box
        for word in parts.get(box, (0, 0)):
            require(abs(word) <= BOUND, "partial overflow")
            field = (field << 45) | (word & MASK)
    body[2] = 2
    body[PAD] = (
        bytes([owner])
        + scene.to_bytes(2, "big")
        + ((present << 540) | field).to_bytes(69, "big")
    )
    return link.crc_append(body)


def unpack_group(packet, ctx, expected):
    epoch, tag, generation, owner, scene = ctx
    body = bytearray(link.checked(packet))
    require(len(body) == 321 and body[2] == 2, "version or length")
    data = body[PAD]
    require(data[:3] == bytes([owner]) + scene.to_bytes(2, "big"), "PA or scene")
    field = int.from_bytes(data[3:], "big")
    require(
        field >> 540 == sum(1 << i for i in expected), "membership or reserved bits"
    )
    parts = {}
    for box in range(6):
        pair = []
        for side in range(2):
            code = (field >> (45 * (11 - 2 * box - side))) & MASK
            word = code - (1 << 45) if code >> 44 else code
            require(abs(word) <= BOUND, "invalid contribution")
            pair.append(word)
        if box in expected:
            parts[box] = tuple(pair)
        else:
            require(not any(pair), "unadvertised contribution")
    body[2] = 1
    body[PAD] = bytes(72)
    raw = link.parse(link.crc_append(body), epoch, tag, generation, 72)
    return raw, parts


def pcm(total):
    # One rounding at the end, even for a negative half step.
    q, r = divmod(total, 32768)
    q += r > 16384 or (r == 16384 and q % 2)
    return min(8388607, max(-8388608, q))


def vectors(n, kind, rng):
    for i in range(12 * n):
        if kind == "all positive":
            yield -(1 << 23), -(1 << 17), -(1 << 17)
        elif kind == "all negative":
            yield -(1 << 23), 131071, 131071
        elif kind == "cancellation":
            # Equal, opposite boxes followed by one quiet signal on box three.
            yield (
                (6000000 if i < 12 else -6000000 if i < 24 else 1 if i == 24 else 0),
                32768,
                -32768,
            )
        elif kind == "ties":
            yield (1 if i == 0 else 0), 16384, -49152
        elif kind == "sparse" and i % 12 >= (i // 12 * 5) % 13:
            yield 0, 0, 0
        else:
            yield (
                rng.randrange(-300000, 300001),
                rng.randrange(-131072, 131072),
                rng.randrange(-131072, 131072),
            )


def trial(n, owner, kind, tag, rng, stats):
    ctx = 3, tag, 17, owner, 29
    terms = list(vectors(n, kind, rng))
    partials = []
    for i in range(n):
        local = terms[12 * i : 12 * i + 12]
        partials.append(tuple(sum(x * k[side] for x, *k in local) for side in (0, 1)))
    # Work one logical frame at a time. Each direction advances one physical hop
    # per tick. Completed neighbors may have to wait for the opposite branch.
    received = {owner: partials[owner]}
    for branch in (range(owner), range(n - 1, owner, -1)):
        pending = {}
        slots = [None] * 72
        seen = set()
        for box in branch:
            seen.add(box)
            pending[box] = partials[box]
            slots[box * 12 : box * 12 + 12] = [
                rng.randrange(-8388608, 8388608) if (j + tag) % 3 else None
                for j in range(12)
            ]
            raw = link.record(*ctx[:3], slots)
            packet = pack_group(raw, pending, *ctx[3:])
            restored, pending = unpack_group(packet, ctx, seen)
            require(
                slots == restored and len(packet) == len(raw) == 325,
                "raw channel change",
            )
            stats["directed_hops"] += 1
            stats["slot_checks"] += 72
        require(received.keys().isdisjoint(pending), "double counted unit")
        received.update(pending)
    require(set(received) == set(range(n)), "incomplete group")
    for side in range(2):
        total = sum(pair[side] for pair in received.values())
        require(-(1 << 47) <= total < (1 << 47), "final accumulator")
        # Independent flattened rational calculation, no per-box rounding.
        exact = sum(Fraction(x * k[side], 32768) for x, *k in terms)
        reference = max(-8388608, min(8388607, round(exact)))
        require(total == exact * 32768 and pcm(total) == reference, "sum mismatch")
        clipped_first = pcm(sum(pcm(pair[side]) for pair in partials) * 32768)
        stats["sides_changed_by_premature_round_or_clip"] += int(
            clipped_first != reference
        )
        stats["sides_compared"] += 1
    fields = [str(n)]
    levels = [
        round(Fraction(sum(x * k[side] for x, *k in terms), 32768)) for side in (0, 1)
    ]
    for level in levels:
        fields.append(f"{max(-8388608, min(8388607, level)) & 0xFFFFFF:06x}")
    fields.append(str(int(any(not -8388608 <= a <= 8388607 for a in levels))))
    for box in range(6):
        fields.append(str(int(box in received)))
        fields.extend(f"{x & MASK:012x}" for x in received.get(box, (0, 0)))
    stats["stereo_frames"] += 1
    return " ".join(fields)


def negative():
    ctx = (3, 2**32 + 2, 17, 5, 29)
    slots = [-8388608, 8388607] * 36
    raw = link.record(*ctx[:3], slots)
    parts = {i: (BOUND, -BOUND) for i in range(5)}
    packet = pack_group(raw, parts, *ctx[3:])
    require(
        unpack_group(packet, ctx, set(parts)) == (slots, parts),
        "codec positive control",
    )
    broken = bytearray(packet)
    broken[36] ^= 1
    bad_body = bytearray(packet[:-4])
    bad_body[48] |= 128
    checks = {
        "legacy receiver": lambda: link.parse(packet, *ctx[:3], 72),
        "legacy sender": lambda: unpack_group(raw, ctx, set(parts)),
        "corrupt owner byte": lambda: unpack_group(broken, ctx, set(parts)),
        "reserved bit with valid CRC": lambda: unpack_group(
            link.crc_append(bad_body), ctx, set(parts)
        ),
        "missing unit": lambda: unpack_group(packet, ctx, set(range(6))),
        "wrong branch": lambda: unpack_group(packet, ctx, set(range(1, 6))),
        "malformed length": lambda: unpack_group(
            link.crc_append(packet[:-5]), ctx, set(parts)
        ),
    }
    for i, name in enumerate(("epoch", "sample", "map", "PA", "scene")):
        wrong = list(ctx)
        wrong[i] -= 1
        checks[name] = lambda wrong=wrong: unpack_group(packet, wrong, set(parts))
    for label, test in checks.items():
        try:
            test()
        except ValueError:
            continue
        raise AssertionError(label)
    return list(checks)


def main():
    frames = []
    stats = Counter()
    rng = Random(0xB317)
    profiles = [
        "all positive",
        "all negative",
        "cancellation",
        "ties",
        "sparse",
        "random",
    ]
    for n in range(1, 7):
        for owner in range(n):
            for frame in range(48):
                frames.append(
                    trial(
                        n,
                        owner,
                        profiles[frame % 6],
                        (1 << 32) - 24 + frame,
                        rng,
                        stats,
                    )
                )
    # Clipping both local outputs loses a quiet residue after cancellation.
    example = [12000000, -11999000]
    report = {
        "scope": "Python record and rational model, isolated RTL sum only. No integrated, timing or physical validation.",
        "group_sizes": [1, 2, 3, 4, 5, 6],
        "owner_positions": sum(range(1, 7)),
        "profiles": profiles,
        "record_bytes": 325,
        "preserved_raw_slots": 72,
        "bits_per_local_sum": 45,
        "bits_per_group_sum": 48,
        "max_abs_local": BOUND,
        "max_abs_group": 6 * BOUND,
        "fraction_bits": 38,
        "separate_pcm24_clip_example": {
            "partial_pcm_units": example,
            "correct": sum(example),
            "clipped_first": sum(pcm(x << 15) for x in example),
        },
        **stats,
        "rejected": negative(),
        "sha256": {
            p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (
                Path(__file__).resolve(),
                ROOT / "reference_models/link.py",
                ROOT / "rtl/dsp/arithmetic/round_sat.v",
                *(
                    Path(__file__).resolve().parent / name
                    for name in ("group_sum.v", "tb_group_sum.v", "group.sh")
                ),
            )
        },
    }
    vectors_path = Path(sys.argv[1])
    data = ("\n".join(frames) + "\n").encode()
    if len(sys.argv) == 2:
        vectors_path.write_bytes(data)
        return
    require(vectors_path.read_bytes() == data, "vectors changed")
    work = vectors_path.parent
    for sim in ("icarus", "verilator"):
        require(
            (work / (sim + ".log")).read_text().splitlines()[0]
            == "PASS 1008 stereo results, 9 cancellations",
            sim,
        )
    trace = (work / "sums.txt").read_bytes()
    require(
        trace == (work / "icarus.txt").read_bytes()
        and len(trace.splitlines()) == len(frames),
        "trace",
    )
    require(
        trace.decode().splitlines() == [" ".join(f.split()[1:4]) for f in frames],
        "reference mismatch",
    )
    cells = json.loads((work / "sum.json").read_text())["modules"]["group_sum"]["cells"]
    report["isolated_rtl"] = {
        "tools": (work / "versions.txt").read_text().splitlines(),
        "input_sha256": hashlib.sha256(data).hexdigest(),
        "trace_sha256": hashlib.sha256(trace).hexdigest(),
        "matched_pairs_per_simulator": len(frames),
        "cancellations_per_simulator": 9,
        "clocks_from_start": 7,
        "yosys_xc7_cells": dict(
            sorted(Counter(v["type"] for v in cells.values()).items())
        ),
    }
    target = Path(sys.argv[2])
    target.write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    print(stats)


if __name__ == "__main__":
    main()
