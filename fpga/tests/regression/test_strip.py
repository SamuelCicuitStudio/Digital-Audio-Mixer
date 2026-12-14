# SPDX-License-Identifier: MIT
import sys
import unittest
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from fixed_point.strip import Strip
from floating_point.strip import SCALE, Controls, Curve, equalizer, preset


class Channel(unittest.TestCase):
    def test_linked_ceiling(self):
        model = Strip(preset(controls=Controls(ceiling=1 << 21)))
        l, r, g, c, *_ = model.apply(-(1 << 23), 1 << 22)
        self.assertEqual((l, r, g, c), (-(1 << 21), 1 << 20, 8192, 0))

    def test_expansion_and_knee(self):
        curve = Curve(-20, 4, 6, -60, 2)
        self.assertAlmostEqual(curve.gain(8388608), 10 ** (-15 / 20))
        self.assertAlmostEqual(curve.gain(8388608 / 10000), 0.1)
        self.assertLess(curve.gain(838860.8), 1)
        self.assertEqual(Curve(-20, 4).gain(838860.8), 1)

    def test_gate(self):
        model = Strip(
            preset(
                controls=Controls(
                    external=True,
                    gate=True,
                    gate_open=100,
                    gate_close=50,
                    gate_hold=2,
                    attack=8192,
                    release=4096,
                    hold=1,
                )
            )
        )
        levels = [100, 80, 42, 40, 39, 38, 110, 110, 110]
        gains = [model.apply(100000, 50000, k)[2] for k in levels]
        self.assertEqual(gains, [32768] * 4 + [24576, 16384, 16384, 20480, 24576])

    def test_silence_freezes_automatic_gain(self):
        for control in ("agc", "alc"):
            m = Strip(preset(controls=Controls(auto=control, maximum=40000, step=500)))
            for _ in range(64):
                m.apply(100000, 3000)
            self.assertEqual(m.auto, 40000)
            for _ in range(64):
                m.apply(0, 0)
            self.assertEqual(m.auto, 40000)
            for _ in range(128):
                m.apply(6500000, 1)
            self.assertEqual(m.auto, 8192)
        default = Strip(preset())
        for _ in range(128):
            default.apply(100000, 5000)
        self.assertEqual(default.auto, 32768)

    def test_sibilance(self):
        key = equalizer("bandpass", 96000, 6500, 2.0)
        words = preset([[SCALE, 0, 0, 0, 0]] * 6 + [key], deess=Curve(-30, 10))

        def gain(freq):
            m = Strip(words)
            return np.mean(
                [
                    m.apply(int(v), 0)[2]
                    for v in (
                        2500000 * np.sin(2 * np.pi * freq * np.arange(512) / 96000)
                    )
                ][128:]
            )

        self.assertLess(gain(6500), gain(150) * 0.4)

    def test_eq_response(self):
        for fs in (48000, 96000, 192000):
            for kind, db in (
                ("peaking", 3),
                ("bandpass", 0),
                ("allpass", 0),
                ("notch", 0),
                ("highshelf", 3),
                ("lowshelf", -3),
            ):
                words = equalizer(kind, fs, 1500, 0.707, db)
                w = signal.freqz(
                    words[:3],
                    [SCALE, -words[3], -words[4]],
                    worN=[0, 1500, fs / 2],
                    fs=fs,
                )[1]
                if kind == "notch":
                    self.assertLess(abs(w[1]), 1e-5)
                elif kind == "allpass":
                    self.assertTrue(np.allclose(abs(w), 1, atol=1e-6))
                else:
                    idx = {"highshelf": 2, "lowshelf": 0}.get(kind, 1)
                    self.assertAlmostEqual(abs(w[idx]), 10 ** (db / 20), places=5)

    def test_reject(self):
        for control in (
            Controls(ceiling=0),
            Controls(gate_open=1),
            Controls(attack=0),
            Controls(trim=131072),
            Controls(auto="unknown"),
        ):
            with self.assertRaises(ValueError):
                preset(controls=control)
        with self.assertRaises(ValueError):
            preset([[0, 0, 0, 0, SCALE]] * 7)
        with self.assertRaises(ValueError):
            preset([[0, 0, 0, 0, 0]] * 6)
