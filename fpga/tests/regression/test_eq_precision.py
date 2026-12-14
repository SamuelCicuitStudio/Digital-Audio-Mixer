# SPDX-License-Identifier: MIT
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reference_models"))
from eq_precision import _sign, screen
from floating_point.mono import Bell


class Magnitude(unittest.TestCase):
    def test_subdivision(self):
        self.assertEqual(_sign([1, -1, 1], 8).status, "within")
        self.assertEqual(_sign([1, -2, 1], 8).witness, Fraction(1, 2))
        self.assertEqual(_sign([1, -1, 1], 1).status, "unresolved")

    def test_aggregate_error(self):
        point = Bell(23.095639693789167, -15, 12)
        self.assertEqual(screen(48000, [point]).status, "within")
        self.assertEqual(screen(48000, [point] * 8).status, "outside")
        self.assertEqual(screen(192000, [point]).status, "outside")
        self.assertEqual(screen(192000, [point], budget=1).status, "unresolved")
        for fs in [48000, 96000, 192000]:
            self.assertEqual(screen(fs, [None] * 8).status, "within")
            self.assertEqual(screen(fs, [Bell(1500, 3, 0.7)] * 8).status, "within")

    def test_bounds(self):
        for rate, points in [
            (44100, []),
            (96000, [None] * 9),
            (48000, [Bell(0, 0, 1)]),
        ]:
            with self.assertRaises(ValueError):
                screen(rate, points)
        with self.assertRaises(ValueError):
            screen(48000, [], Fraction(1))
