# SPDX-License-Identifier: MIT
import sys
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "reference_models")]
from budget import PRODUCTS, calculate, rows
from fixed_point.arithmetic import Arithmetic, round_sat


class ArithmeticTests(unittest.TestCase):
    def test_exhaustive_small_precision(self):
        for x in range(-2048, 2048):
            y = round(Fraction(x, 8))
            self.assertEqual(
                round_sat(x, 3, 7), (max(-64, min(63, y)), int(y < -64 or y > 63))
            )

    def test_reset_and_hold(self):
        m = Arithmetic()
        self.assertEqual(m.cycle(0, 1, 0, 1, 101, -7, 5)[0], -5)
        self.assertEqual(m.cycle(0, 0, 0, 0, 0, 9, 8)[:3], (-5, 1, 101))
        self.assertEqual(m.cycle(0, 1, 1, 0, 0, -7, 5)[0], -7)
        self.assertEqual(m.cycle(1, 1, 1, 1, 0, 25, 80), (0,) * 6)

    def test_mac_overflow_and_restart(self):
        m = Arithmetic()
        for _ in range(130):
            m.cycle(0, 1, 0, 0, -(2**23), -(2**17), 2**18 - 1)
        self.assertEqual(m.cycle(0, 1, 1, 0, -1, 0, 0)[-2:], (2**47 - 1, 1))
        self.assertEqual(m.cycle(0, 0, 0, 0, 0, 0, 0)[-2:], (2**17, 0))

    def test_deadlines(self):
        mid = calculate(125_000_000, 96_000)
        self.assertEqual(
            (mid["short_cycles"], mid["long_cycles"], mid["pattern_frames"]),
            (1302, 1303, 12),
        )
        for case in rows():
            self.assertLess(case["usable_cycles"], case["short_cycles"])
            self.assertGreaterEqual(
                case["usable_cycles"] * case["ideal_lanes"], PRODUCTS
            )
            self.assertLess(case["usable_cycles"] * (case["ideal_lanes"] - 1), PRODUCTS)


if __name__ == "__main__":
    unittest.main()
