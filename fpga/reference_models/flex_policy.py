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


class Interlock:
    """Begin only after inhibited startup and verified idle configuration.

    Use a fresh boot ID on every reset, including FPGA-only resets. One
    authority serializes all reads and writes. A fault requires reinitializing
    under physical mute. Times are monotonic supervisor ticks, not audio ticks.
    """

    def __init__(self, boot, profile, active, nonce):
        if not (
            0 < boot < 2**64
            and profile in (0, 1, 2, 4, 5, 6)
            and 0 <= active < 4096
            and 0 <= nonce < 4096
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
        self.check(now >= self.last and (not self.stage or now < self.deadline))
        self.last = now

    def idle_readback(self, txn, status, txn_again, now):
        """Poll even without a pending change. Inhibit on an unexpected state."""
        self.watch(now)
        self.check(
            self.stage == 0 and txn == txn_again == (self.nonce << 12) | self.active
        )
        self.check(
            0 <= status < 2**32
            and status & 0xFFFFFF
            == (1 << 23) | (self.profile << 20) | (32 << 14) | self.active
        )

    def begin(self, target, now, deadline):
        self.watch(now)
        self.check(
            not self.stage
            and self.active != target
            and 0 <= target < 4096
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
        self.check(stage in (3, 4, 6))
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
        self.check(txn == txn_again == (state << 24) | token)
        self.check(
            0 <= status < 2**32
            and status & 0xFFFFFF
            == (1 << 23) | (self.profile << 20) | (level << 14) | active
        )
        if stage == 6:
            self.active = self.target
            self.stage = 0
            return None
        self.stage = 4 if stage == 3 else 6
        return ((0x51 if stage == 3 else 0xA2) << 24) | token
