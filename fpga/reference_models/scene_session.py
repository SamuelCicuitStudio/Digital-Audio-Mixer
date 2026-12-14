# SPDX-License-Identifier: MIT
"""Reference sequencer for one authorized, stable BETTY line.

The caller serializes all writers and supplies trusted post-frame snapshots
and adapter acknowledgements. Nothing here touches hardware. An epoch denotes
one uninterrupted controller boot, topology, wiring and stream assignment.
"""

from dataclasses import dataclass

from control import compile_line
from fixed_point.fabric import checksum

MAX_TICK = (1 << 64) - 1
HALF_RANGE = 1 << 31


@dataclass(frozen=True)
class Receipt:
    epoch: int
    ticket: int
    unit: int
    writes: tuple


@dataclass(frozen=True)
class Report:
    epoch: int
    ticket: int
    unit: int
    frame: int
    status: int  # 0x0100, sampled after the mix and before the next tick
    misses: int  # 0x0101, require zero since the authorized reset


def _snapshot(scenes):
    # Own all lists, including individual mutable [source, gain] pairs.
    return {
        u: {
            name: tuple((src, gain) for src, gain in row) for name, row in scene.items()
        }
        for u, scene in scenes.items()
    }


def _uint(value, maximum=MAX_TICK):
    return type(value) is int and 0 <= value <= maximum


class SceneSession:
    """Begin with an externally established, settled scene on every unit.

    A lost or partial commit requires independent inhibition, a fresh epoch
    and verified reconstruction of the active map. Never guess a rollback.
    """

    def __init__(
        self,
        *,
        epoch,
        generation,
        settled_frame,
        active,
        masks,
        gateway,
        rate,
        commit_lead,
        returns=(),
        extra=(),
        **transport,
    ):
        if not (
            _uint(epoch)
            and epoch
            and _uint(generation, 255)
            and _uint(settled_frame)
            and _uint(commit_lead, HALF_RANGE - 1)
            and commit_lead
        ):
            raise ValueError("invalid session")
        self._line = {
            "masks": dict(masks),
            "gateway": gateway,
            "rate": rate,
            "returns": tuple(returns),
            "extra": tuple(extra),
            **transport,
        }
        if {"previous", "scenes"} & transport.keys():
            raise ValueError("reserved scene option")
        self._active = _snapshot(active)
        compile_line(scenes=self._active, **self._line)
        self._epoch = epoch
        self._generation = generation
        self._now = settled_frame
        self._lead = commit_lead
        self._ticket = 0
        self._state = "settled"
        self._units = tuple(sorted(masks))

    @property
    def state(self):
        return self._state

    @property
    def generation(self):
        return self._generation

    def invalidate(self):
        """An independent watchdog may invalidate a stalled or changed line."""
        self._state = "inhibit"

    def _require(self, state):
        if self._state != state:
            raise ValueError("scene session is " + self._state)

    def _fail(self, message):
        self._state = "inhibit"
        raise ValueError(message)

    def _observe(self, frame):
        if not _uint(frame) or frame < self._now:
            self._fail("invalid frame or clock restart")
        self._now = frame

    def stage(self, scenes, *, now, target):
        """Make only shadow writes. Return the coherent peak warnings too."""
        self._require("settled")
        self._observe(now)
        if (
            not _uint(target, MAX_TICK - 15)
            or not self._lead <= target - now < HALF_RANGE
        ):
            raise ValueError("invalid target or insufficient lead")
        candidate = _snapshot(scenes)
        plans, warnings = compile_line(
            scenes=candidate, previous=self._active, **self._line
        )
        self._target = target
        self._next = (self._generation + 1) & 255
        self._candidate = candidate
        self._ticket += 1
        self._stage = {}
        self._commits = {}
        for u in self._units:
            words = plans[u].words
            writes = (
                (2, target & 0xFFFFFFFF),
                (3, self._next),
                (0x900, 0),
                *((0x901, word) for word in words),
            )
            self._stage[u] = Receipt(self._epoch, self._ticket, u, writes)
            self._commits[u] = Receipt(
                self._epoch, self._ticket, u, ((0x902, checksum(words)),)
            )
        self._state = "staged"
        return tuple(self._stage.values()), warnings

    def discard(self):
        """Before release no bank switch is possible. A new 0900 restarts staging."""
        self._require("staged")
        self._state = "settled"

    def release(self, acknowledged, *, now):
        """Only issue commits after all shadow words arrived with time to spare."""
        self._require("staged")
        self._observe(now)
        items = tuple(acknowledged)
        if (
            self._target - now < self._lead
            or len(items) != len(self._units)
            or any(
                type(x) is not Receipt
                or not _uint(x.unit, 5)
                or not _uint(x.epoch)
                or type(x.ticket) is not int
                for x in items
            )
            or {x.unit: x for x in items} != self._stage
        ):
            self.discard()
            raise ValueError("discard incomplete, stale or late staging")
        self._state = "released"
        return tuple(self._commits.values())

    def finish(self, reports, *, now):
        """Accept only a common post-fade snapshot. Call on timeout with missing reports."""
        self._require("released")
        self._observe(now)
        if now - self._target >= HALF_RANGE:
            self._fail("ambiguous frame wrap")
        if now < self._target + 15:
            raise ValueError("fade not complete")
        items = tuple(reports)
        if (
            len(items) != len(self._units)
            or any(type(x) is not Report or not _uint(x.unit, 5) for x in items)
            or {x.unit for x in items} != set(self._units)
        ):
            self._fail("incomplete readback")
        for x in items:
            if not (
                _uint(x.epoch)
                and x.epoch == self._epoch
                and type(x.ticket) is int
                and _uint(x.frame)
                and x.ticket == self._ticket
                and x.frame == now
                and _uint(x.status, 0xFFFFFFFF)
                and (x.status >> 24) == self._next
                and (x.status & 31) == 3
                and _uint(x.misses, 0)
            ):
                self._fail("unverified scene activation")
        self._active = self._candidate
        self._generation = self._next
        self._state = "settled"
