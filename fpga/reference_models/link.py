# SPDX-License-Identifier: MIT
"""BT v1 common records and control plane for the line topology experiment."""

from struct import Struct, pack, unpack
from zlib import crc32

HEADER = Struct(">2sBBIIQHH")
MASK32 = 0xFFFFFFFF


def crc_append(body):
    return body + pack(">I", crc32(body))


def checked(frame):
    if len(frame) < 4 or frame[-4:] != pack(">I", crc32(frame[:-4])):
        raise ValueError("Bad CRC")
    return frame[:-4]


def record(epoch, sample, generation, slots):
    if not 1 <= len(slots) <= 192:
        raise ValueError("Slot count")
    header = HEADER.pack(
        b"BT", 1, 1, epoch, sample & MASK32, sample, generation, len(slots)
    )
    mask = sum(1 << i for i, x in enumerate(slots) if x is not None)
    audio = b"".join(pack(">i", (x or 0) << 8) for x in slots)
    return crc_append(header + mask.to_bytes((len(slots) + 7) // 8, "little") + audio)


def parse(frame, epoch, sample, generation, count):
    body = checked(frame)
    if len(body) != 24 + (count + 7) // 8 + 4 * count or not 1 <= count <= 192:
        raise ValueError("Record length")
    if HEADER.unpack_from(body) != (
        b"BT",
        1,
        1,
        epoch,
        sample & MASK32,
        sample,
        generation,
        count,
    ):
        raise ValueError("Unexpected record")
    end = 24 + (count + 7) // 8
    mask = int.from_bytes(body[24:end], "little")
    if mask >> count:
        raise ValueError("Excess validity")
    words = unpack(f">{count}i", body[end:])
    if any(x & 255 or (x and not (mask >> i & 1)) for i, x in enumerate(words)):
        raise ValueError("Padding or muted slot")
    return [x >> 8 if mask >> i & 1 else None for i, x in enumerate(words)]


CONTROL = Struct(">2sBBIHHQ")
TYPES = {"hello": 2, "sync": 3, "stage": 4, "ack": 5, "status": 6, "activate": 7}


def message(kind, epoch, unit, generation, value):
    return crc_append(
        CONTROL.pack(b"BT", 1, TYPES[kind], epoch, unit, generation, value)
    )


def control(frame, epoch):
    magic, version, kind, e, unit, g, value = CONTROL.unpack(checked(frame))
    if (
        (magic, version, e) != (b"BT", 1, epoch)
        or kind not in TYPES.values()
        or not unit
    ):
        raise ValueError("Control header")
    return kind, unit, g, value


def discover(ids, preferred, epoch):
    if not 1 <= len(ids) <= 6 or not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("Duplicate, loop or size")
    # Each port advertises the ordered path away from its neighbour.
    left = [() for _ in ids]
    right = left.copy()
    for _ in range(len(ids)):
        left = [()] + [left[i] + (ids[i],) for i in range(len(ids) - 1)]
        right = [(ids[i],) + right[i] for i in range(1, len(ids))] + [()]
    paths = [left[i] + (uid,) + right[i] for i, uid in enumerate(ids)]
    if any(p != tuple(ids) for p in paths):
        raise ValueError("Nonconvergent")
    for i, uid in enumerate(ids):
        control(message("hello", epoch, uid, 0, i), epoch)
    return preferred if preferred in ids else min(ids)


def stage(ids, epoch, generation, apply_at, loss=()):
    """Bounded three attempts. An incomplete group retains its prior map."""
    missing = set(ids)
    attempts = 0
    for request in range(3):
        for uid in sorted(missing.copy()):
            attempts += 1
            if (request, uid) in loss:
                continue
            _, who, g, s = control(
                message("stage", epoch, uid, generation, apply_at), epoch
            )
            if control(message("ack", epoch, who, g, s), epoch) == (
                5,
                uid,
                generation,
                apply_at,
            ):
                missing.remove(uid)
        if not missing:
            return message("activate", epoch, ids[0], generation, apply_at), attempts
    return None, attempts


def servo(ppm, delay):
    """Two-way timestamp trial, 1 ms control interval, 125 MHz ticks."""
    phase = 55.0
    correction = 0.0
    last = None
    peak = 0
    for i in range(500):
        t = i * 125000
        forward = delay + (i % 3) - 1
        reverse = delay + ((i + 1) % 3) - 1
        a = t + forward + phase
        b = a + 20
        c = t + forward + 20 + reverse
        estimate = ((a - t) + (b - c)) / 2
        propagation = ((a - t) + (c - b)) / 2
        if abs(propagation - delay) > 1:
            raise ValueError("Propagation")
        if last is not None:
            correction = max(
                -25, min(25, correction + 0.2 * (estimate - last) + 0.04 * estimate)
            )
        phase += ppm / 8 - correction
        last = estimate
        if i >= 400:
            peak = max(peak, abs(phase))
    if peak > 2:
        raise ValueError("Simulated lock")
    return peak
