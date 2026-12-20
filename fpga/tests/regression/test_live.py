# SPDX-License-Identifier: MIT
import cmath
import json
import math
import sys
import unittest
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
sys.path.insert(0, str(ROOT / "audit"))
from ae_source import FROZEN, source
from fixed_point.live import (
    SCALE, Band, bank, cue, page, scene_words, show, spi_frame, suggest,
)


class Live(unittest.TestCase):
    def test_ae_and_current_are_distinct(self):
        # The simulator and synthesizer consume today's system. The AE validator
        # alone sees the frozen, hash-checked historical versions.
        measured = json.loads((ROOT / "reports/audit/vivado-AE-routed.json").read_text())
        files = (ROOT / "projects/vivado/live.f").read_text().splitlines()
        for name in FROZEN:
            current = ROOT / name
            self.assertIn(name, files)
            old = source(current)
            self.assertEqual(sha256(old.read_bytes()).hexdigest(), measured["inputs"][name])
            self.assertNotEqual(old.read_bytes(), current.read_bytes())
        for item in files:
            self.assertTrue((ROOT / item).is_file())
            self.assertFalse(item.endswith(".ae"))
        self.assertEqual(len(files), len(set(files)))

    def test_stage(self):
        initial, drummer = show(), show(bass=0.1875)
        self.assertEqual((len(initial.words), initial.ticks), (68, 166))
        for src in [*range(12, 20), 24, 25]:
            sources = {s: (1 << 23 if src == s else 0) for s in [*range(12, 20), 24, 25]}
            first = initial.mix(sources)
            next_mix = drummer.mix(sources)
            diff = [i for i in range(14) if first[i] != next_mix[i]]
            self.assertEqual(diff, [13] if src == 15 else [])
            self.assertEqual(next_mix[2:], show(bass=0.1875, house=0).mix(sources)[2:])
        self.assertEqual(len(scene_words(initial, 0, 1)), 72)
        with self.assertRaises(ValueError):
            show(bass=2)

    def test_cut_response(self):
        for rate in (48000, 96000):
            for hz in (80, 120, 250, 1000, 3200, 12000):
                cut = suggest(rate, (9 << 28) | round(rate * 16 / hz), 9)
                self.assertIsNotNone(cut)
                b0,b1,b2,f1,f2 = cut.quantize(rate)
                z = cmath.exp(-2j * math.pi * cut.hz / rate)
                response = (b0 + b1*z + b2*z*z) / (SCALE - f1*z - f2*z*z)
                self.assertAlmostEqual(20 * math.log10(abs(response)), -9, delta=0.03)
                self.assertLess(abs(f1), SCALE - f2)
                words = bank(9, rate, cuts=[cut])
                self.assertEqual(words[-1], (0x24c0, 1))
                self.assertEqual(len(words), 51)

    def test_control(self):
        self.assertEqual(spi_frame(0xc00, 0xb7d00025).hex(), "a20c00b7d0002557")
        self.assertEqual(spi_frame(0xc00, read=True).hex(), "510c0000000000a2")
        self.assertEqual(cue("pfl", 1, 6), (0xd00, 0x80000016))
        self.assertEqual(page(13), 0x2680)
        for f, args in ((page, (14,)), (cue, ("afl", 1, 14)), (cue, ("pfl", 1.5)),
                        (bank, (12, 48000, (), [Band(1000, 6, 10)])),
                        (bank, (12, 192000)), (bank, (12, 96000, [Band(1, 6, 2)]))):
            with self.assertRaises(ValueError):
                f(*args)
        self.assertIsNone(suggest(96000, 0x80000600, 9))
        self.assertIsNone(suggest(96000, 0x80000000, 8))
