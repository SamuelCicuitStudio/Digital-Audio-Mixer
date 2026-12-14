# SPDX-License-Identifier: MIT
"""Admission at the trusted controller, prior to staging a group map."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Member:
    uid: int
    slot: int
    a: tuple[int, ...]  # nearest first, to preceding unit
    b: tuple[int, ...]  # nearest first, to following unit
    epoch: int
    generation: int
    inputs: int
    rate: int
    preferred: int = 0
    version: int = 1
    lock: bool = True


def _integer(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def admit(
    members, *, assigned, epoch, generation, rate, returns=(), flight=(0, 0), margin=0
):
    """Require agreement with an independent, persisted roster.

    The supervisor supplies a fresh session and expected members. No quorum,
    stale subset takeover, discovery allocation, cable qualification or live
    register write is implied by successful validation.
    """
    boxes = tuple(members)
    if not 1 <= len(boxes) <= 6 or len(boxes) != len(assigned):
        raise ValueError("incomplete roster")
    if (
        not _integer(epoch, 1, 2**32 - 1)
        or not _integer(generation, 1, 65535)
        or rate not in (48000, 96000, 192000)
    ):
        raise ValueError("invalid session")
    if (
        len(flight) != 2
        or any(not _integer(x, 0, 134) for x in (*flight, margin))
        or max(flight) + margin > 134
    ):
        raise ValueError("propagation budget")
    seen = set()
    masks = {}
    preferred = boxes[0].preferred
    for unit in boxes:
        if (
            not _integer(unit.uid, 1, 65535)
            or unit.uid in seen
            or assigned.get(unit.uid) != unit.slot
        ):
            raise ValueError("unexpected identity or assignment")
        if (
            not _integer(unit.slot, 0, 5)
            or unit.slot in masks
            or not _integer(unit.inputs, 0, 4095)
        ):
            raise ValueError("invalid or duplicate slot")
        if not _integer(unit.preferred, 0, 65535) or unit.preferred != preferred:
            raise ValueError("inconsistent clock preference")
        if (unit.epoch, unit.generation, unit.rate, unit.version) != (
            epoch,
            generation,
            rate,
            1,
        ) or unit.lock is not True:
            raise ValueError("incompatible or unlocked")
        seen.add(unit.uid)
        masks[unit.slot] = unit.inputs

    order = tuple(u.uid for u in sorted(boxes, key=lambda u: len(u.a)))
    for unit in boxes:
        index = order.index(unit.uid)
        if unit.a != order[:index][::-1] or unit.b != order[index + 1 :]:
            raise ValueError("not one reciprocal, ordered line")
    return_mask = 0
    for channel in returns:
        if (
            len(boxes) < 2
            or not _integer(channel, 0, 71)
            or (return_mask >> channel) & 1
        ):
            raise ValueError("invalid or repeated return")
        block, pin = divmod(channel, 12)
        if block not in masks or masks[block] >> pin & 1:
            raise ValueError("return collides with live or absent input block")
        return_mask |= 1 << channel
    return {
        "order": order,
        "leader": preferred if preferred in seen else min(seen),
        "masks": masks,
        "return_mask": return_mask,
    }
