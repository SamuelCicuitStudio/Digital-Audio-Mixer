# SPDX-License-Identifier: MIT
"""Reference policy for the local supervisor. No transport or hardware access."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Approval:
    boot: int
    generation: int
    target: int
    stage: int
    # These are read locally by a trusted interlock, never from the host.
    inhibited: bool
    old_path_drained: bool
    isolated: bool
    physical_readback_ok: bool
    mapping_ready: bool


def _uint(value, bits):
    # Equality alone accepts True as 1 and whole-number floats as integers.
    return type(value) is int and 0 <= value < 1 << bits


def _valid_receipt(receipt):
    return (
        type(receipt) is Approval
        and _uint(receipt.boot, 64)
        and _uint(receipt.generation, 64)
        and _uint(receipt.target, 12)
        and _uint(receipt.stage, 3)
        and all(
            type(flag) is bool
            for flag in (
                receipt.inhibited,
                receipt.old_path_drained,
                receipt.isolated,
                receipt.physical_readback_ok,
                receipt.mapping_ready,
            )
        )
    )


class Interlock:
    """Begin only after inhibited startup and verified idle configuration.

    Use a fresh boot ID on every reset, including FPGA-only resets. One
    authority serializes all reads and writes. A fault requires reinitializing
    under physical mute. Times are monotonic supervisor ticks, not audio ticks.
    """

    def __init__(self, boot, profile, active, nonce):
        if not (
            _uint(boot, 64)
            and boot != 0
            and _uint(profile, 3)
            and profile in (0, 1, 2, 4, 5, 6)
            and _uint(active, 12)
            and _uint(nonce, 12)
        ):
            raise ValueError("initial status")
        self.boot = boot
        self.profile = profile
        self.active = active
        self.nonce = nonce
        self.generation = 0
        self.stage = 0
        self.last = 0
        self.deadline = 0
        self.target = active
        self.fault = False

    @property
    def inhibit(self):
        return self.fault or self.stage != 0

    def check(self, ok):
        if self.fault or not ok:
            self.fault = True
            raise ValueError("hold external mute and restart")

    def watch(self, now):
        self.check(
            type(now) is int
            and now >= self.last
            and (not self.stage or now < self.deadline)
        )
        self.last = now

    def _readback(self, txn, status, txn_again):
        self.check(all(_uint(word, 32) for word in (txn, status, txn_again)))
        self.check(txn == txn_again)

    def idle_readback(self, txn, status, txn_again, now):
        """Poll even without a pending change. Inhibit on an unexpected state."""
        self.watch(now)
        self._readback(txn, status, txn_again)
        self.check(self.stage == 0 and txn == (self.nonce << 12) | self.active)
        self.check(
            status & 0xFFFFFF
            == (1 << 23) | (self.profile << 20) | (32 << 14) | self.active
        )

    def begin(self, target, now, deadline):
        self.watch(now)
        self.check(
            not self.stage
            and _uint(target, 12)
            and self.active != target
            and type(deadline) is int
            and deadline > now
            and self.generation < 2**64 - 1
        )
        self.generation += 1
        self.target = target
        self.nonce = (self.nonce + 1) % 4096
        self.stage = 3
        self.deadline = deadline
        return self.boot, self.generation

    def approve(self, receipt, txn, status, txn_again, now):
        """Consume a fresh local check at a stable stage. Caller must poll
        watch() through intermediate states, timeouts and stopped audio clocks.
        Return one immediate write word or None on completed idle readback.
        """
        self.watch(now)
        stage = self.stage
        self._readback(txn, status, txn_again)
        self.check(stage in (3, 4, 6) and _valid_receipt(receipt))
        self.check(
            (receipt.boot, receipt.generation, receipt.target, receipt.stage)
            == (self.boot, self.generation, self.target, stage)
        )
        self.check(
            receipt.inhibited
            and receipt.old_path_drained
            and receipt.physical_readback_ok
        )
        self.check(stage == 6 or receipt.isolated)
        self.check(stage == 3 or receipt.mapping_ready)
        token = (self.nonce << 12) | self.target
        state = 0 if stage == 6 else stage
        active = self.target if state == 0 else self.active
        level = 32 if state == 0 else 0
        self.check(txn == (state << 24) | token)
        self.check(
            status & 0xFFFFFF
            == (1 << 23) | (self.profile << 20) | (level << 14) | active
        )
        if stage == 6:
            self.active = self.target
            self.stage = 0
            return None
        self.stage = 4 if stage == 3 else 6
        return ((0x51 if stage == 3 else 0xA2) << 24) | token
