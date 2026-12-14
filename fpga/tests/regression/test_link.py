# SPDX-License-Identifier: MIT
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from link import control, discover, message, parse, record, stage


class Link(unittest.TestCase):
    def test_topology(self):
        for n in range(1, 7):
            ids = tuple(range(21, 21 + n))
            self.assertEqual(discover(ids, 19, 2), 21)
            for uid in ids:
                self.assertEqual(discover(ids, uid, 2), uid)
        for invalid in ((), (2, 2), (1, 2, 3, 4, 5, 6, 7), (0, 1)):
            with self.assertRaises(ValueError):
                discover(invalid, 1, 2)

    def test_control(self):
        ids = (8, 18, 3, 7, 22, 14)
        result, count = stage(ids, 12, 5, 1000, [(0, 3), (1, 3)])
        self.assertEqual(control(result, 12), (7, 8, 5, 1000))
        self.assertEqual(count, 8)
        self.assertEqual(stage(ids, 12, 5, 1000, [(i, 3) for i in range(3)]), (None, 8))
        for name in ("hello", "sync", "status"):
            data = message(name, 22, 42, 9, 1337)
            self.assertEqual(control(data, 22)[1:], (42, 9, 1337))
            with self.assertRaises(ValueError):
                control(data, 21)
            with self.assertRaises(ValueError):
                control(data[:-1] + bytes([data[-1] ^ 4]), 22)

    def test_wrap(self):
        for tick in (0, 2**32 - 1, 2**32, 2**64 - 1):
            for count in (1, 12, 60, 72, 192):
                samples = [(x - 80) * 123 if x % 3 else None for x in range(count)]
                data = record(11, tick, 1, samples)
                self.assertEqual(parse(data, 11, tick, 1, count), samples)
                for bad in (data[:-1], data + b"0", data[:-4] + bytes(4)):
                    with self.assertRaises(ValueError):
                        parse(bad, 11, tick, 1, count)
                with self.assertRaises(ValueError):
                    parse(data, 11, tick + 1, 1, count)
