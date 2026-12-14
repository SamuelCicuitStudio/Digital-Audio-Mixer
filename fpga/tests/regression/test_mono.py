# SPDX-License-Identifier: MIT
import itertools
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from floating_point.mono import Bell, edit_steps, mono
from floating_point.strip import SCALE


class MonoTests(unittest.TestCase):
    def test_slots(self):
        for rate in (48000, 96000, 192000):
            a = Bell(1100, -2.5, 1.25)
            b = Bell(1700, 6, 2)
            full = mono(rate, [a] * 7 + [b], hp=None, lp=None)
            gap = mono(rate, [None] + [a] * 6 + [b], hp=None, lp=None)
            self.assertEqual(len(full), 585)
            self.assertEqual(full[15:], gap[15:])
            self.assertEqual(gap[5:15], [SCALE, 0, 0, 0, 0] * 2)
            self.assertEqual(gap[45:50], b.row(rate))
            self.assertEqual(gap[50:55], [SCALE, 0, 0, 0, 0])
            with self.assertRaises(ValueError):
                mono(rate, [a] * 9)

    def test_edit_limits(self):
        for rate in (48000, 96000, 192000):
            a, b = Bell(20, -15, 0.3), Bell(20000, 15, 12)
            points = [a, *edit_steps(rate, a, b)]
            self.assertEqual(points[-1], b)
            for x, y in itertools.pairwise(points):
                self.assertLessEqual(abs(x.db - y.db), 0.250001)
                self.assertLessEqual(abs(math.log2(x.hz / y.hz)), 1 / 24 + 1e-8)
                self.assertLessEqual(abs(math.log2(x.q / y.q)), 1 / 24 + 1e-8)
            for bad in [Bell(1, 2, 1), Bell(120, 16, 1), Bell(500, 0, 0)]:
                with self.assertRaises(ValueError):
                    mono(rate, [bad])
            with self.assertRaises(ValueError):
                mono(rate, [a], hp=1000, lp=200)
