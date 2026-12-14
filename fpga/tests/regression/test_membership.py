# SPDX-License-Identifier: MIT
import sys
import unittest
from dataclasses import replace
from itertools import permutations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reference_models"))
from membership import Member, admit

IDS = (45, 4, 18, 8, 63, 11)
SLOTS = (3, 0, 5, 1, 4, 2)
ASSIGNED = dict(zip(IDS, SLOTS, strict=True))
SESSION = {"assigned": ASSIGNED, "epoch": 22, "generation": 5, "rate": 96000}


def roster(ids=IDS):
    return [
        Member(uid, ASSIGNED[uid], ids[:i][::-1], ids[i + 1 :], 22, 5, 63, 96000)
        for i, uid in enumerate(ids)
    ]


class Membership(unittest.TestCase):
    def test_physical_order_and_arrival(self):
        for order in permutations(IDS):
            result = admit(
                reversed(roster(order)),
                **SESSION,
                returns=[6, 71],
                flight=(124, 114),
                margin=10,
            )
            self.assertEqual(result["order"], order)
            self.assertEqual(result["leader"], 4)
            self.assertEqual(result["return_mask"], (1 << 6) | (1 << 71))
            self.assertEqual(set(result["masks"]), set(SLOTS))
        for order in permutations(roster()):
            self.assertEqual(admit(order, **SESSION)["order"], IDS)

    def test_conflicting_reports(self):
        for patch in [
            {"slot": 3},
            {"uid": 45},
            {"a": (45, 45)},
            {"b": ()},
            {"version": 2},
            {"lock": False},
            {"epoch": 21},
            {"generation": 4},
            {"rate": 48000},
            {"preferred": 4},
            {"inputs": 4096},
        ]:
            data = roster()
            data[1] = replace(data[1], **patch)
            with self.assertRaises(ValueError):
                admit(data, **SESSION)
        data = roster()
        data[1] = replace(data[1], slot=3)
        with self.assertRaises(ValueError):
            admit(data, **{**SESSION, "assigned": {**ASSIGNED, 4: 3}})
        for extra in [
            {"returns": [0]},
            {"returns": [6, 6]},
            {"returns": [72]},
            {"flight": (134, 119), "margin": 1},
            {"flight": (12, 135)},
        ]:
            with self.assertRaises(ValueError):
                admit(roster(), **SESSION, **extra)

    def test_partition_and_reconnection(self):
        for i in range(1, 6):
            for part in [IDS[:i], IDS[i:]]:
                with self.assertRaises(ValueError):
                    admit(roster(part), **SESSION)
            with self.assertRaises(ValueError):
                admit(roster(IDS[:i]) + roster(IDS[i:]), **SESSION)
        newer = {**SESSION, "epoch": 23}
        with self.assertRaises(ValueError):
            admit(roster(), **newer)
        updated = [replace(u, epoch=23, preferred=18) for u in roster()]
        self.assertEqual(admit(updated, **newer)["leader"], 18)
