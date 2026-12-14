# SPDX-License-Identifier: MIT
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reference_models"))
from fixed_point.fabric import balance, compile_graph, console, local, pan, reduce_sum


class Mixer(unittest.TestCase):
    def test_physical(self):
        for mask in range(4096):
            graph = local(mask)
            left, right, *flex = graph.mix(
                {i: 32768 for i in range(12)} | {72: 0, 73: 0}
            )
            for j, main in enumerate((left, right)):
                weights = (32768, 23170, 0) if j == 0 else (0, 23170, 32768)
                self.assertEqual(
                    main,
                    (
                        sum(weights[i % 3] for i in range(12) if mask >> i & 1),
                        False,
                        False,
                    ),
                )
            self.assertEqual(len(flex), 12)
            for i, (x, p, c) in enumerate(flex):
                self.assertEqual(x, 0 if mask >> i & 1 else (left, right)[i % 2][0])
                self.assertFalse(p or c)

    def test_control(self):
        g = console()
        samples = {i: (i + 1) * 65536 for i in range(32)} | {72: 131072, 73: 262144}

        def get(scene, values=samples):
            return {n: o[0] for n, o in zip(scene.names, scene.mix(values))}

        result = get(g)
        self.assertEqual(result["pre0"], samples[12])
        self.assertEqual(result["post0"], samples[12] * 3 // 8)
        self.assertEqual(result["monitor"], samples[14])
        self.assertEqual(get(console(listen="AFL"))["monitor"], result["post2"])
        self.assertEqual(get(console(insert=False))["pre0"], samples[0])
        self.assertEqual(result["raw record"], samples[0])
        self.assertEqual(result["post EQ record"], samples[24])
        self.assertEqual(result["processed record"], samples[12])
        self.assertEqual(result["aux pre"], sum(samples[i] for i in (12, 13, 14)) // 4)
        self.assertEqual(result["aux L"], result["post0"] * 3 // 4)
        dry = get(g, samples | {72: 0, 73: 0})
        self.assertEqual(result["minus host"], dry["minus host"])
        self.assertEqual(result["Main L"] - dry["Main L"], 65536)
        self.assertEqual(
            result["matrix"], round((result["Main L"] + result["Main R"]) / 2)
        )
        self.assertEqual(get(console(mute=(0, 1)))["post1"], 0)
        self.assertEqual(get(console(solo=(1,), destructive=True))["post2"], 0)
        self.assertEqual(get(console(output_gain=0))["Main R"], samples[73] // 2)
        with self.assertRaises(ValueError):
            console(solo=(0,))

    def test_pan(self):
        for i in range(-100, 101):
            left, right = pan(i / 100)
            self.assertAlmostEqual(left * left + right * right, 1)
            self.assertEqual(max(balance(i / 100)), 1)
        self.assertAlmostEqual(pan(0)[0], math.sqrt(0.5))
        self.assertEqual(balance(1), (0, 1))

    def test_bounds(self):
        for buses in (
            {"a": [("b", 1)], "b": [("a", 1)]},
            {"a": [("a", 1)]},
            {"a": [(192, 1)]},
            {"a": [(-1, 1)]},
            {"a": [(0, 4)]},
            {"a": [(0, 1)] * 474},
            {i: [(j, 1) for j in range(192)] for i in range(32)},
        ):
            with self.assertRaises(ValueError):
                compile_graph(buses)
        with self.assertRaises(ValueError):
            compile_graph({"a": [(0, 1)]}, available={1})
        self.assertEqual(reduce_sum(-3, 1), (-2, False))
        self.assertEqual(reduce_sum(-5, 1), (-2, False))
        self.assertEqual(reduce_sum(1 << 47, 15), (2**31 - 1, True))

    def test_ramp(self):
        a = compile_graph({"out": [(0, 1)]})
        b = compile_graph({"out": [(1, -1)]})
        self.assertEqual(
            [b.transition(a, {0: 160, 1: 160}, i)[0][0] for i in range(1, 17)],
            list(range(140, -161, -20)),
        )
        self.assertEqual(a.mix({}), [(0, True, False)])
        self.assertEqual(a.mix({0: 0}), [(0, False, False)])
