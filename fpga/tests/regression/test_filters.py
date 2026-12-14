# SPDX-License-Identifier: MIT
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from fixed_point.filters import ONE, Biquad, Fir, Meter
from floating_point.design import design, quantize, section


class FilterTests(unittest.TestCase):
    def test_clipping_and_bypass(self):
        fir = Fir(3)
        self.assertEqual(fir.apply(-(2**31), [-2 * ONE, 0, 0]), (2**31 - 1, 1))
        self.assertEqual(fir.apply(13, [0, 0, 0], True), (13, 0))
        self.assertEqual(fir.apply(7, [0, ONE, 0]), (13, 0))

    def test_feedback_clears_residue_on_saturation(self):
        filt = Biquad()
        filt.apply(1, [ONE // 2, 0, 0, 0, 0])
        self.assertEqual(filt.error, ONE // 2)
        self.assertEqual(filt.apply(2**30, [3 * ONE, 0, 0, 0, 0]), (2**31 - 1, 1))
        self.assertEqual(filt.error, 0)

    def test_reject_poles_and_range(self):
        for a in (
            [1, -1, 0],
            [1, 1, 0],
            [1, 0, 1],
            [1, 0, -2],
            [1, -1 + 1e-11, 0],
            [0, 1, 1],
        ):
            with self.assertRaises(ValueError):
                section([1, 0, 0], a)
        with self.assertRaises(ValueError):
            quantize([4])
        self.assertEqual(quantize([-4]), [-(2**31)])

    def test_dc_constraints(self):
        for rate in (48000, 96000, 192000):
            for hz in (20, 80, 4200):
                lp = design(rate, hz, "lowpass")[0]
                hp = design(rate, hz, "highpass")[0]
                self.assertEqual(sum(lp), ONE)
                self.assertEqual(sum(hp[:3]), 0)

    def test_meter_extremes(self):
        m = Meter(64)
        for _ in range(63):
            self.assertIsNone(m.push(0))
        self.assertEqual(m.push(-(2**23)), (2**23, 2**20))
        for _ in range(63):
            self.assertIsNone(m.push(-(2**23)))
        self.assertEqual(m.push(-(2**23)), (2**23, 2**23))


if __name__ == "__main__":
    unittest.main()
