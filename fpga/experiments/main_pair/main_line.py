# SPDX-License-Identifier: MIT
"""Compare complete bidirectional LINK records and one PA sum with a flat model."""

import hashlib
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
from random import Random

import group
from group import link, require

ROOT = group.ROOT
BASE = 0x1_FFFF_FFFC
FAIL = 4
RAW_LOST = {"drop", "checksum", "payload", "field", "epoch", "time", "map", "v1"}
MALFORMED = ["owner", "scene", "reserved", "missing", "extra", "range", "ghost"]
WIRE = sorted(RAW_LOST) + MALFORMED
STOP = ["inhibit", "profile", "jump"]
FAULTS = WIRE + ["duplicate start", "missing wet"] + STOP
KINDS = ["all positive", "all negative", "cancellation", "ties", "sparse", "random"]


def join(values, width):
    return sum((v & ((1 << width) - 1)) << (i * width) for i, v in enumerate(values))


def raw_data(n, t, gateway, positions):
    raw = [None] * 72
    if t >= 0:
        for i in positions:
            for j in range(12):
                if t % 3 and (j + 2 * i + t) % 4 == 0:
                    continue
                raw[(5 - i) * 12 + j] = ((i + 1) * 65536 + j * 256 + t) * (-1) ** j
        if t % 2:
            # Slot 71 is reserved for computer playback on odd frames.
            raw[71] = -(90000 + t) if gateway in positions else None
    return raw


def slots(values):
    return join([int(v is not None) for v in values], 1), join(
        [v or 0 for v in values], 24
    )


def source(n, t, rng):
    kind = KINDS[min(t, len(KINDS) - 1)]
    terms = list(group.vectors(n, kind, rng))
    result = []
    for i in range(n):
        active = (1 << ((5 * i) % 13)) - 1 if kind == "sparse" else 0xFFF
        # Put a deliberately loud sample in every disabled lane.
        data = [
            (x if active >> j & 1 else -8388608, l, r)
            for j, (x, l, r) in enumerate(terms[12 * i : 12 * i + 12])
        ]
        pair = tuple(
            sum(tup[0] * tup[k] for j, tup in enumerate(data) if active >> j & 1)
            for k in (1, 2)
        )
        result.append((active, data, pair))
    return result


def damage(packet, fault, source_id):
    if fault == "drop":
        return bytes(325)
    if fault in ("checksum", "field", "payload"):
        damaged = bytearray(packet)
        damaged[{"checksum": 324, "field": 316, "payload": 33}[fault]] ^= 1
        return damaged
    body = bytearray(link.checked(packet))
    header = {"epoch": 7, "time": 19, "map": 21, "owner": 36, "scene": 44}
    if fault in header:
        body[header[fault]] ^= 1
        if fault == "time":
            body[11] ^= 1
    elif fault == "v1":
        body[2] = 1
        body[group.PAD] = bytes(72)
    else:
        extra = (source_id + 1) % 6
        field = int.from_bytes(body[group.PAD], "big")
        shift = 495 - source_id * 90
        if fault == "reserved":
            field |= 1 << 546
        elif fault == "range":
            field = (field & ~(group.MASK << shift)) | ((group.BOUND + 1) << shift)
        elif fault == "missing":
            field &= ~(1 << (540 + source_id))
        elif fault == "extra":
            field |= 1 << (540 + extra)
        elif fault == "ghost":
            field |= 1 << (450 - extra * 90)
        else:
            raise ValueError(fault)
        body[group.PAD] = field.to_bytes(72, "big")
    return link.crc_append(body)


def stereo(frame):
    # Flatten all enabled sources. Do not use the candidate's partial sums,
    # final adder or quantizer to predict the PA output.
    totals = [
        sum(
            row[0] * row[k]
            for mask, rows, _ in frame
            for j, row in enumerate(rows)
            if (mask >> j) & 1
        )
        for k in (1, 2)
    ]
    rounded = [round(Fraction(total, 32768)) for total in totals]
    pcm = [min(8388607, max(-8388608, x)) for x in rounded]
    return (1 << 49) | (int(pcm != rounded) << 48) | join(reversed(pcm), 24)


def trial(n, owner, case, fault, west, inp, out, stats):
    gateway = (owner + 1) % n
    epoch, generation, scene = 0x903010 + case, 17 + case, 320 + case
    period = (2604, 1302, 651)[case % 3]
    edge = n - 1 if west else 0
    bad_unit = edge if fault in WIRE else owner
    rng = Random(72000 + case)
    frames = []
    steps = n + 8
    for t in range(steps):
        frame = source(n, t, rng)
        frames.append(frame)
        sample = BASE + t + int(fault == "jump" and t >= FAIL)
        active_scene = scene + int(fault == "profile" and t >= FAIL)
        stopped = fault in STOP and t >= FAIL
        # Permission drops four clocks after dispatch. The wire record is
        # already in flight on that edge. On later starts the field is empty.
        inhibited = stopped and (fault != "inhibit" or t > FAIL)
        effect = fault if t == FAIL else ""
        control = {"inhibit": 1, "duplicate start": 2}.get(effect, 0)
        present = raw_data(n, t, gateway, range(n))
        host_mask, host_pcm = (
            (1 << 71, (present[71] & 0xFFFFFF) << (24 * 71)) if t % 2 else (0, 0)
        )
        inject, replacement = 0, 0
        lines, obs, pa, packets = [], [], [], []
        for i, (enabled, rows, _) in enumerate(frame):
            valid = enabled ^ int(effect == "missing wet" and bad_unit == i)
            raw = present[(5 - i) * 12 : (6 - i) * 12]
            if t % 2 and i == 0:
                raw[11] = None
            words = [
                join(column, width) for column, width in zip(zip(*rows), (24, 18, 18))
            ]
            lines.append(
                " ".join(f"{x:x}" for x in (enabled, valid, *words, *slots(raw)))
            )
            # Every receiver aligns its two raw records at lag n-1.
            r = t - n + 1
            contributors = set(range(n))
            if fault in RAW_LOST and r == FAIL and i != edge:
                contributors.remove(edge)
            bitmap, pcm = slots(raw_data(n, r, gateway, contributors))
            obs.append(f"{3 if r >= 0 else 0} {(bitmap << 1728) | pcm:0450x}")
            stats["aligned_raw_slot_checks"] += 72
            # Main in dispatch t belongs to source frame t-n.
            missing = (fault in WIRE and r == FAIL) or (
                fault in ("duplicate start", "missing wet") and t - n == FAIL
            )
            deliver = i == owner and t >= n and not missing and not stopped
            result = stereo(frames[t - n]) if deliver else 0
            pa.append(f"{result:013x}")
            stats["pa_pairs"] += int(deliver)
            stats["silent_unit_frames"] += int(not deliver)
            stats["clipped_pairs"] += (result >> 48) & 1
            for direction in (0, 1):
                rank = n - 1 - i if direction else i
                positions = set(range(i, n) if direction else range(i + 1))
                logical = t - rank
                broken = direction == west and rank != 0 and logical == FAIL
                raw_positions = (
                    positions - {edge} if broken and fault in RAW_LOST else positions
                )
                values = raw_data(n, logical, gateway, raw_positions)
                original = link.record(epoch, sample - rank, generation, values)
                absent = (broken and fault in WIRE) or (
                    logical == FAIL + 1
                    and (
                        fault == "duplicate start"
                        or (fault == "missing wet" and bad_unit in positions)
                    )
                )
                parts = (
                    {b: frames[logical - 1][b][2] for b in positions}
                    if (logical > 0 and not absent and not inhibited)
                    else {}
                )
                packet = group.pack_group(
                    original,
                    parts,
                    0 if inhibited else owner,
                    0 if inhibited else active_scene,
                )
                packets.append(packet.hex())
                stats["wire_records"] += 1
                if effect in WIRE and direction == west and rank == 0:
                    replacement = int.from_bytes(damage(packet, effect, edge), "big")
                    inject = 2 * direction + (1 if effect == "drop" else 2)
        inp.append(
            f"{int(t == 0)} {period} {n} {owner} {sample:x} {epoch:x} {generation:x} "
            f"{active_scene:x} {gateway} {host_mask:x} {host_pcm:x} {inject} "
            f"{n - 2 if west else 1} {replacement:x} {control}"
        )
        inp.extend(lines)
        out.extend(obs + pa + packets)
        stats["dispatches"] += 1
        stats[f"period_{period}"] += 1


def generate():
    inp, out, stats = [], [], Counter()
    cases = [(n, p, "", False) for n in range(1, 7) for p in range(n)]
    cases += [(3, 1, fault, west) for fault in WIRE for west in (False, True)]
    cases += [
        (1 if fault == "jump" else 3, 0 if fault == "jump" else 1, fault, False)
        for fault in FAULTS
        if fault not in WIRE
    ]
    for case, params in enumerate(cases):
        trial(*params[:2], case, *params[2:], inp, out, stats)
    return ("\n".join(inp) + "\n").encode(), ("\n".join(out) + "\n").encode(), stats


def compare(expected, actual):
    if actual != expected:
        for k, (a, b) in enumerate(zip(expected.splitlines(), actual.splitlines())):
            if a != b:
                raise ValueError(
                    f"line {k + 1} expected {a[:100]} ... {a[-24:]} read {b[:100]} ... {b[-24:]}"
                )
        raise ValueError(f"trace length {len(actual)} != {len(expected)}")


def evidence(target, data, trace, counts):
    require(Path("stim.txt").read_bytes() == data, "stimulus changed")
    require(Path("expected.txt").read_bytes() == trace, "reference changed")
    for engine in ("icarus", "verilator"):
        compare(trace, Path(f"{engine}.txt").read_bytes())
        log = Path(f"{engine}.log").read_text().splitlines()
        require(log and log[0] == f"PASS {counts['dispatches']} dispatches", engine)
    cells = json.loads(Path("node.json").read_text())["modules"]["main_node"]["cells"]
    report = {
        "scope": "B31 candidate only. Synchronous byte links and synthetic post-strip samples. No ISE timing or physical ports.",
        "line_sizes": list(range(1, 7)),
        "positions": 21,
        "negative_runs": len(WIRE) * 2 + len(FAULTS) - len(WIRE),
        "each_direction": WIRE,
        "other_faults": FAULTS[len(WIRE) :],
        "raw_frames_before_main": 1,
        "dispatch_to_valid_cycles": 7,
        "record_bytes": 325,
        "per_simulator": dict(counts),
        "tools": Path("versions.txt").read_text().splitlines(),
        "input_sha256": hashlib.sha256(data).hexdigest(),
        "trace_sha256": hashlib.sha256(trace).hexdigest(),
        "yosys_xc7_main_node_only": dict(
            sorted(Counter(c["type"] for c in cells.values()).items())
        ),
        "source_sha256": {
            p: h
            for h, p in (s.split() for s in Path("sources").read_text().splitlines())
        },
    }
    target.write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    data, trace, counts = generate()
    if len(sys.argv) == 1:
        Path("stim.txt").write_bytes(data)
        Path("expected.txt").write_bytes(trace)
    else:
        evidence(Path(sys.argv[1]), data, trace, counts)
    print(dict(counts))
