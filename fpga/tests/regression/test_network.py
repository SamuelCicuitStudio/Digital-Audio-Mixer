# SPDX-License-Identifier: MIT
import dataclasses
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from ethernet import checksum, ethernet
from pc_peer import Packet, Playout, pattern


class Network(unittest.TestCase):
    def test_playout(self):
        for base in (1, 2**32 - 2):
            q = Playout(96000, 12, base)
            packets = [pattern(2, base + i, 96000, 12) for i in range(6)]
            for i in (3, 2, 0):
                self.assertTrue(q.insert(packets[i]))
            self.assertFalse(q.insert(packets[3]))
            self.assertFalse(q.insert(packets[4]))
            self.assertFalse(q.insert(dataclasses.replace(packets[1], generation=8)))
            for i in range(4):
                self.assertEqual(q.play(), packets[i].pcm if i != 1 else (0,) * 12)
            self.assertFalse(q.insert(packets[1]))
            self.assertEqual((q.high, q.lost, q.refused), (3, 1, 4))

    def test_frame(self):
        for channels in (1, 2, 12, 36, 72, 84):
            original = pattern(1, 2**32 + 99, 48000, channels)
            self.assertEqual(Packet.read(original.pack()), original)
            frame = ethernet(original)
            self.assertEqual(checksum(frame[22:42]), 0)
            self.assertEqual(
                checksum(frame[34:42] + b"\0\x11" + frame[46:48] + frame[42:-4]), 0
            )
            with self.assertRaises(ValueError):
                Packet.read(original.pack()[:-1])
            with self.assertRaises(ValueError):
                Packet.read(original.pack()[:-1] + b"\x01")
            with self.assertRaises(ValueError):
                dataclasses.replace(original, pcm=(0,) * (channels * 369)).pack()
