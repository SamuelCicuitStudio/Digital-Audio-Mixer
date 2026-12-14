# SPDX-License-Identifier: MIT
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reference_models"))
from meters import Display, dynamics, snapshot


class Meters(unittest.TestCase):
    def test_retry(self):
        stamps = iter((3, 4, 4, 4))

        def read(n):
            if n == 0x117:
                return next(stamps)
            if n == 0x119:
                return 1
            return {0x300: 0x80400000, 0x380: 1 << 10}.get(n, 0)

        tag, meters = snapshot(read)
        self.assertEqual((tag, len(meters)), (4, 50))
        self.assertTrue(meters["Raw 1"].clipped)
        self.assertAlmostEqual(meters["Raw 1"].peak_db, -6.0206, places=4)
        self.assertAlmostEqual(meters["Raw 1"].rms_db, -12.0412, places=4)
        self.assertEqual(meters["Main R"].peak_db, -150)
        with self.assertRaises(TimeoutError):
            snapshot(lambda n: 0)

    def test_dynamics_and_hold(self):
        level = dynamics({0x3C2: 0x50000, 0x10A: 16384}.__getitem__, 2)
        self.assertTrue(level["sample_limited"])
        self.assertFalse(level["gate_closed"])
        self.assertEqual(level["automatic_linear"], 2)
        self.assertAlmostEqual(level["combined_reduction_db"], 6.0206, places=4)
        meter = Display()
        self.assertEqual(
            [meter.update(t, v) for t, v in [(0, -5), (0.5, -22), (1, -18), (2, -16)]],
            [-5, -5, -10, -16],
        )
        with self.assertRaises(ValueError):
            meter.update(1, 0)
