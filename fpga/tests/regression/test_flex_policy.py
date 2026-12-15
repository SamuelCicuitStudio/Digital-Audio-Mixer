# SPDX-License-Identifier: MIT
"""Challenge supervisor input types at idle and all three FLEX checkpoints."""

import sys
import unittest
from copy import copy
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reference_models"))
from flex_policy import Approval, Interlock


def challenge(pairs):
    """Accept real RTL readbacks. Corrupt one local observation at a time."""
    bad = (None, False, True, "false", float("inf"), -1, 1 << 64)
    counts = {"setup": 0, "idle": 0, "request": 0, "watch": 0, "receipt": 0, "read": 0}
    start = (1, 1, 63, 0)

    def inputs(args, index, replacements):
        for val in replacements:
            yield (*args[:index], val, *args[index + 1 :])

    for i in range(len(start)):
        for args in inputs(start, i, (*bad, float(start[i]))):
            try:
                Interlock(*args)
            except ValueError:
                counts["setup"] += 1
            else:
                raise ValueError(("accepted invalid setup", args))

    gate = Interlock(*start)

    def reject(label, method, args, retry):
        trial = copy(gate)
        fn = getattr(trial, method)
        try:
            fn(*args)
        except ValueError:
            if not (trial.inhibit and trial.fault):
                raise ValueError(("fault did not latch", label, args))
            try:
                fn(*retry)
            except ValueError:
                if trial.inhibit and trial.fault:
                    counts[label] += 1
                    return
        raise ValueError(("unexpected permission or restart", label, args))

    idle = (63, 0x0098003F, 63, 1)
    gate.idle_readback(*idle)
    for i, normal in enumerate(idle):
        for args in inputs(idle, i, (*bad[:-1], float(normal))):
            reject("idle", "idle_readback", args, idle)
    request = (62, 2, 7)
    for i, normal in enumerate(request):
        for args in inputs(request, i, (*bad[:-1], float(normal))):
            reject("request", "begin", args, request)
    boot, generation = gate.begin(*request)
    for now in (*bad, 2.0, float("nan")):
        reject("watch", "watch", (now,), (2,))

    for index, stage in enumerate((3, 4, 6)):
        txn, status = pairs[index]
        receipt = Approval(
            boot, generation, 62, stage, True, True, stage != 6, True, stage != 3
        )
        normal = (receipt, txn, status, txn, index + 3)
        for replacement in (None, {}, 1, "true"):
            reject("receipt", "approve", (replacement, *normal[1:]), normal)
        for field, value in vars(receipt).items():
            replacements = (
                (None, "false", "true", 0, 1, 2, -1, float("nan"))
                if type(value) is bool
                else (*bad, float(value))
            )
            for malformed in replacements:
                altered = replace(receipt, **{field: malformed})
                reject("receipt", "approve", (altered, *normal[1:]), normal)
        for i in range(1, len(normal)):
            for args in inputs(normal, i, (*bad, float(normal[i]))):
                reject("read", "approve", args, normal)
        result = gate.approve(*normal)
        if result != (0x5100103E, 0xA200103E, None)[index]:
            raise ValueError("valid response rejected")
    if gate.inhibit or gate.fault or gate.active != 62:
        raise ValueError("valid idle failed")
    return counts


class MalformedObservations(unittest.TestCase):
    def test_wrong_types_latch_inhibit(self):
        # First three snapshots of the alternating direction bench.
        stats = challenge(
            [
                (0x0300103E, 0x0090003F),
                (0x0400103E, 0x0090003F),
                (0x0000103E, 0x0098003E),
            ]
        )
        self.assertEqual(
            stats,
            {
                "setup": 32,
                "idle": 28,
                "request": 21,
                "watch": 9,
                "receipt": 228,
                "read": 96,
            },
        )


if __name__ == "__main__":
    unittest.main()
