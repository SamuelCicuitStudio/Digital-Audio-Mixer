# SPDX-License-Identifier: MIT
"""Authority, transport loss and post-strip requirements for a live scene."""

import sys
import unittest
from dataclasses import replace
from pathlib import Path
from threading import Thread

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reference_models"))
from control import ROWS
from scene_session import Report, SceneSession


def scenes():
    return {b: {name: [] for name in ROWS} for b in (0, 5)}


def session(masks=None):
    return SceneSession(
        epoch=8,
        generation=12,
        settled_frame=3,
        active=scenes(),
        masks={0: 4095, 5: 4095} if masks is None else masks,
        gateway=0,
        rate=96000,
        commit_lead=2,
    )


def reports():
    return [Report(8, 1, u, 25, 0x0D000003, 0) for u in (0, 5)]


class SceneAuthority(unittest.TestCase):
    def staged(self, s, new=None):
        return s.stage(new if new is not None else scenes(), now=4, target=10)[0]

    def released(self, new=None):
        s = session()
        s.release(self.staged(s, new), now=5)
        return s

    def test_membership_once(self):
        s = session(iter([(5, 3), (0, 3)]))
        writes = self.staged(s)
        self.assertEqual([w.unit for w in writes], [0, 5])
        self.assertEqual([w.unit for w in s.release(iter(writes), now=5)], [0, 5])
        s.finish(iter(reversed(reports())), now=25)
        self.assertEqual((s.state, s.generation), ("settled", 13))

    def test_duplicate_member(self):
        for extra in [(0, 3), (0, 7), (False, 3), (0.0, 3)]:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                session(iter([(0, 3), (5, 3), extra]))

    def test_watchdog_wins(self):
        # Fire a real independent watchdog before the iterator returns.
        for step in ("stage", "release", "finish"):
            s = session()

            def halted(values, session=s):
                yield from values
                t = Thread(target=session.invalidate, daemon=True)
                t.start()
                t.join(timeout=2)
                self.assertFalse(t.is_alive(), "blocked watchdog")

            with self.subTest(step=step):
                new = scenes()
                if step == "stage":
                    new[0]["Main L"] = halted([(0, 1)])
                with self.assertRaisesRegex(ValueError, "inhibit"):
                    writes = self.staged(s, new)
                    s.release(halted(writes) if step == "release" else writes, now=5)
                    s.finish(
                        halted(reports()) if step == "finish" else reports(), now=25
                    )
                self.assertEqual((s.state, s.generation), ("inhibit", 12))

    def test_receipts_use_integers(self):
        for pair in [(2, 10.0), (2.0, 10), (True, 10), [2, 10]]:
            s = session()
            a, b = self.staged(s)
            with self.subTest(pair=pair), self.assertRaises(ValueError):
                s.release([replace(a, writes=(pair, *a.writes[1:])), b], now=5)
            self.assertEqual((s.state, s.generation), ("settled", 12))

    def test_reject_alias_of_zero(self):
        s = session()
        a, b = self.staged(s)
        fake = replace(a, writes=(*a.writes[:2], (0x900, False), *a.writes[3:]))
        with self.assertRaises(ValueError):
            s.release([fake, b], now=5)
        self.assertEqual(s.state, "settled")

    def test_interrupted_stream(self):
        def broken(record):
            yield record
            raise TimeoutError

        for step in ("release", "finish"):
            for none in (True, False):
                s = session()
                writes = self.staged(s)
                if step == "finish":
                    s.release(writes, now=5)
                with self.subTest(step=step, none=none), self.assertRaises(ValueError):
                    if step == "release":
                        s.release(None if none else broken(writes[0]), now=5)
                    else:
                        s.finish(None if none else broken(reports()[0]), now=25)
                self.assertEqual((s.state, s.generation), ("inhibit", 12))

    def test_bounded_batch(self):
        for step in ("release", "finish"):
            s = session()
            writes = self.staged(s)
            consumed = []

            def extra(rows, seen=consumed):
                for x in list(rows) * 10:
                    seen.append(x)
                    yield x

            with self.subTest(step=step), self.assertRaises(ValueError):
                if step == "release":
                    s.release(extra(writes), now=5)
                else:
                    s.release(writes, now=5)
                    s.finish(extra(reports()), now=25)
            self.assertEqual(len(consumed), 3)
            self.assertEqual(s.state, "settled" if step == "release" else "inhibit")

    def test_reserved_status_bits(self):
        for bit in range(5, 12):
            s = self.released()
            a, b = reports()
            with self.subTest(bit=bit), self.assertRaises(ValueError):
                s.finish([a, replace(b, status=b.status | 1 << bit)], now=25)
            self.assertEqual((s.state, s.generation), ("inhibit", 12))

    def test_per_unit_strip_dependencies(self):
        new = scenes()
        new[0]["Main L"] = [(12, 0.25), (12, 0.5), (23, -0.5), (18, 1e-9)]
        new[5]["Main R"] = [(18, 1)]
        for i, j, ok in [
            (0x801, 64, True),
            (0xFFF, 0xFFF, True),
            (1, 64, False),
            (0x800, 64, False),
            (64, 0x801, False),
            (0x801, 0, False),
        ]:
            s = self.released(new)
            a, b = reports()
            batch = [
                replace(a, status=a.status | i << 12),
                replace(b, status=b.status | j << 12),
            ]
            with self.subTest(masks=(i, j)):
                if ok:
                    s.finish(batch, now=25)
                    self.assertEqual((s.state, s.generation), ("settled", 13))
                else:
                    with self.assertRaises(ValueError):
                        s.finish(batch, now=25)
                    self.assertEqual((s.state, s.generation), ("inhibit", 12))
