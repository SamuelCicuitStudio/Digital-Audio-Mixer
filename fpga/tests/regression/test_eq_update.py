# SPDX-License-Identifier: MIT
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reference_models"))
from eq_update import plan
from floating_point.mono import Bell, mono


class EqTransactions(unittest.TestCase):
    start = Bell(18000, 15, 12)
    target = Bell(24, -15, 0.4)

    def test_drag(self):
        for fs in (48000, 96000, 192000):
            old = [self.start, None, self.target]
            new = [self.target, None, self.target]
            programs = plan(fs, old, new, drag=True)
            self.assertEqual(len(programs), 230)
            self.assertTrue(
                all(
                    p.commit_address == 0x801
                    and p.wait_samples >= 4
                    and len(p.words) == 585
                    for p in programs
                )
            )
            self.assertEqual(
                programs[-1].words, tuple(n & 0xFFFFFFFF for n in mono(fs, new))
            )
            self.assertEqual(old[0], self.start)
            self.assertEqual(plan(fs, new, new, drag=True), ())

    def test_fade(self):
        for old, new in [
            (None, [self.start]),
            ([], [self.target]),
            ([self.target], []),
            ([None], [self.target]),
            ([self.start, self.start], [self.target, self.target]),
        ]:
            (upload,) = plan(96000, old, new, drag=True)
            self.assertEqual((upload.commit_address, upload.wait_samples), (0x800, 64))
        self.assertEqual(
            plan(48000, [self.start], [self.target])[0].commit_address, 0x800
        )

    def test_reject_before_writing(self):
        for fs, end in [
            (44100, self.target),
            (192000, Bell(21, 8, 14)),
            (96000, Bell(500, 16, 3)),
        ]:
            with self.assertRaises(ValueError):
                plan(fs, [self.start], [end], drag=True)
