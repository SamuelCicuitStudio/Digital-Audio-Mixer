# SPDX-License-Identifier: MIT
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reference_models"))
from control import ROWS, Wire
from scene_session import Report, SceneSession


def scenes():
    return {b: {name: [] for name in ROWS} for b in (0, 5)}


def session(active=None, cables=(), generation=1):
    return SceneSession(
        epoch=11,
        generation=generation,
        settled_frame=3,
        active=scenes() if active is None else active,
        masks={0: 3, 5: 3},
        gateway=0,
        rate=96000,
        commit_lead=2,
        extra=cables,
    )


def done(ticket=1, frame=25, generation=2):
    return [Report(11, ticket, b, frame, (generation << 24) | 3, 0) for b in (0, 5)]


class Staging(unittest.TestCase):
    def test_daw_monitor_send_keeps_local_mix_and_rejects_feedback(self):
        old = scenes()
        old[0]["FLEX 9"] = [(12, 0.5)]
        with self.assertRaisesRegex(ValueError, "endpoint"):
            session(old, [Wire("out/0/FLEX 09", "adc/1")])
        s = session(old, [Wire("out/0/FLEX 9", "adc/1"), Wire("capture/1", "usb/3")])
        mixed = scenes()
        mixed[0]["FLEX 9"] = [(12, 0.5), (27, 0.25)]
        with self.assertRaisesRegex(ValueError, "feedback"):
            s.stage(mixed, now=4, target=10)
        self.assertEqual((s.state, s.generation), ("settled", 1))
        # Switch to a separate DAW output. The existing strip is still sent.
        mixed[0]["FLEX 9"][1] = (28, 0.25)
        staged, warnings = s.stage(mixed, now=5, target=10)
        self.assertEqual(warnings, {})
        self.assertEqual([x.ticket for x in staged], [1, 1])
        jobs = [word for addr, word in staged[0].writes if addr == 0x901]
        self.assertEqual(
            jobs[10:12], [(12 << 18) | 16384, (1 << 26) | (28 << 18) | 8192]
        )
        self.assertEqual(len(jobs), 15)

    def test_private_active_state_and_crossfade(self):
        old, new = scenes(), scenes()
        old[0]["Main R"] = [[0, 1.5]]
        new[5]["Main L"] = [(1, 1.5)]
        links = [Wire("out/0/Main R", "adc/61", 2), Wire("out/5/Main L", "adc/0", 2)]
        s = session(old, links)
        session(new, links)
        old[0]["Main R"][0][1] = 0
        links.clear()
        with self.assertRaisesRegex(ValueError, "feedback"):
            s.stage(new, now=4, target=10)
        self.assertEqual(s.state, "settled")
        with self.assertRaisesRegex(ValueError, "settled"):
            s.release([], now=5)

    def test_promote_only_after_fade_then_rollback(self):
        current = scenes()
        current[0]["Main R"] = [[0, 1.5]]
        other = scenes()
        other[5]["Main L"] = [(1, 1.5)]
        s = session(
            cables=[Wire("out/0/Main R", "adc/61"), Wire("out/5/Main L", "adc/0")]
        )
        writes, warnings = s.stage(current, now=4, target=10)
        self.assertIn("out/0/Main R", warnings)
        current[0]["Main R"].clear()
        self.assertTrue(all(0x902 not in dict(x.writes) for x in writes))
        with self.assertRaisesRegex(ValueError, "staged"):
            s.stage(other, now=5, target=11)
        commits = s.release(reversed(writes), now=8)
        self.assertEqual([x.writes[0][0] for x in commits], [0x902] * 2)
        self.assertEqual(s.generation, 1)
        with self.assertRaisesRegex(ValueError, "fade"):
            s.finish(done(frame=24), now=24)
        with self.assertRaisesRegex(ValueError, "released"):
            s.discard()
        s.finish(done(), now=25)
        with self.assertRaisesRegex(ValueError, "feedback"):
            s.stage(other, now=26, target=32)
        # Restore the original legal all-silent scene as a new transaction.
        writes, _ = s.stage(scenes(), now=26, target=32)
        s.release(writes, now=27)
        s.finish(done(2, 47, 3), now=47)
        self.assertEqual(s.generation, 3)

    def test_lost_duplicate_late_or_mismatched_upload(self):
        for error in ("missing", "duplicate", "epoch", "ticket", "last", "late"):
            s = session()
            (a, b), _ = s.stage(scenes(), now=4, target=10)
            receipts = {
                "missing": [a],
                "duplicate": [b, b],
                "epoch": [replace(a, epoch=12), b],
                "ticket": [a, replace(b, ticket=0)],
                "last": [a, replace(b, writes=b.writes[:-1])],
                "late": [a, b],
            }
            with self.assertRaisesRegex(ValueError, "discard"):
                s.release(receipts[error], now=9 if error == "late" else 8)
            self.assertEqual(s.state, "settled")
            self.assertEqual(s.generation, 1)
            s.stage(scenes(), now=10, target=15)
            with self.assertRaisesRegex(ValueError, "discard"):
                s.release([a, b], now=11)

    def test_stale_or_failed_readback(self):
        invalid = [
            {"epoch": 12},
            {"ticket": 0},
            {"unit": 5},
            {"frame": 24},
            {"misses": 1},
        ]
        invalid.extend(
            {"status": v}
            for v in (3, 0x2000001, 0x2000007, 0x200000B, 0x2000013, 0x1000003)
        )
        for patch in [None, *invalid]:
            s = session()
            writes, _ = s.stage(scenes(), now=4, target=10)
            s.release(writes, now=5)
            a, b = done()
            with self.assertRaises(ValueError):
                s.finish([b] if patch is None else [replace(a, **patch), b], now=25)
            self.assertEqual(s.generation, 1)
            with self.assertRaisesRegex(ValueError, "inhibit"):
                s.stage(scenes(), now=26, target=31)

    def test_stopped_clock_and_session_replacement(self):
        for state in ("staged", "released"):
            s = session()
            writes, _ = s.stage(scenes(), now=4, target=10)
            if state == "released":
                s.release(writes, now=5)
            s.invalidate()
            with self.assertRaisesRegex(ValueError, "inhibit"):
                s.release(writes, now=5)
            with self.assertRaisesRegex(ValueError, "inhibit"):
                s.finish(done(), now=25)

    def test_clock_boundaries(self):
        s = session(generation=255)
        for target in (4, 5, 4 + 2**31):
            with self.assertRaisesRegex(ValueError, "target"):
                s.stage(scenes(), now=4, target=target)
        tick = 2**32 - 2
        writes, _ = s.stage(scenes(), now=tick, target=tick + 4)
        self.assertEqual(writes[0].writes[:3], ((2, 2), (3, 0), (0x900, 0)))
        s.release(writes, now=tick + 1)
        s.finish(done(1, tick + 19, 0), now=tick + 19)
        self.assertEqual(s.generation, 0)
        with self.assertRaisesRegex(ValueError, "clock restart"):
            s.stage(scenes(), now=1, target=10)
        self.assertEqual(s.state, "inhibit")
