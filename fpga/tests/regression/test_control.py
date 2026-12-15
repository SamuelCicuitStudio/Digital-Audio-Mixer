# SPDX-License-Identifier: MIT
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "reference_models"))
from control import ROWS, Wire, compile_line, link_margins, validate_paths


def empty():
    return {name: [] for name in ROWS}


class Admission(unittest.TestCase):
    def test_remote_mix_minus_and_host_feedback(self):
        masks = {5: 63, 2: 63}
        a, b = empty(), empty()
        a["Main L"] = [(36 + 24, 0.5), (0, 0.5)]
        a["FLEX 7"] = [(36 + 66, 1)]
        b["Main R"] = [(24, 1)]
        scenes = {5: a, 2: b}
        graphs, heads = compile_line(masks, 2, scenes, returns=[66])
        self.assertEqual(graphs[5].names, ROWS)
        self.assertEqual(heads, {})
        for patch in [
            [Wire("record/66", "net/66")],
            [Wire("out/5/Main L", "adc/24")],
            [Wire("capture/0", "usb/0"), Wire("out/2/Main R", "adc/24")],
            [Wire("send", "return"), Wire("return", "send")],
        ]:
            with self.assertRaisesRegex(ValueError, "feedback"):
                compile_line(masks, 2, scenes, returns=[66], extra=patch)
        with self.assertRaisesRegex(ValueError, "conflicting"):
            compile_line(masks, 2, scenes, returns=[60])

    def test_standalone_capture_uses_wire_positions(self):
        for block in range(6):
            for pin in range(12):
                scene = empty()
                scene["Main L"] = [(108 + pin, 1)]
                port = 12 * block + pin
                cable = Wire(f"out/{block}/Main L", f"adc/{port}")
                monitor = Wire(f"record/{pin}", f"net/{pin}")
                for prior in (None, {block: empty()}):
                    with self.assertRaisesRegex(ValueError, "feedback"):
                        compile_line(
                            {block: 1 << pin},
                            block,
                            {block: scene},
                            extra=[monitor, cable],
                            previous=prior,
                        )
                    compile_line(
                        {block: 1 << pin},
                        block,
                        {block: scene},
                        extra=[monitor],
                        previous=prior,
                    )

    def test_line_capture_keeps_persistent_blocks(self):
        for block in range(1, 6):
            masks = {block: 1, 0: 0}
            scene = empty()
            scene["Main L"] = [(108, 1)]
            port = 12 * block
            cable = Wire(f"out/{block}/Main L", f"adc/{port}")

            scenes = {block: scene, 0: empty()}
            compile_line(masks, block, scenes, extra=[Wire("record/0", "net/0"), cable])
            with self.assertRaisesRegex(ValueError, "feedback"):
                compile_line(
                    masks, block, scenes, extra=[Wire(f"record/{port}", "net/0"), cable]
                )

    def test_valid_external_addresses_only(self):
        shape = {2: 1}
        scene = {2: empty()}
        for before in (None, scene):
            for port in ["out/2/Main L", "out/2/Main R", "out/2/FLEX 12"]:
                compile_line(
                    shape,
                    2,
                    scene,
                    previous=before,
                    extra=[
                        Wire(port, "fx/insert"),
                        Wire("fx/insert", "delay/room"),
                        Wire("delay/room", "delay/room", 0.25, 4),
                        Wire("delay/room", "adc/24"),
                        Wire("capture/11", "usb/11"),
                        Wire("record/71", "net/71"),
                    ],
                )
            for source in (
                "out/2/Main l",
                "out/2/FLEX 1",
                "out/0/Main R",
                "out/2/FLEX 02",
                "record/72",
                "capture/12",
                "capture/01",
                "adc/24",
                "processed/24",
                "net/2",
                "usb/0",
                "@bank/0/out/2/Main L",
                "fx/",
                "recrd/0",
                "",
                1,
            ):
                with (
                    self.subTest(source=source),
                    self.assertRaisesRegex(ValueError, "endpoint"),
                ):
                    compile_line(
                        shape, 2, scene, previous=before, extra=[Wire(source, "adc/24")]
                    )
            for target in (
                "out/2/Main R",
                "capture/0",
                "record/1",
                "usb/12",
                "net/72",
                "adc/024",
                "adc/25",
                "adc/0",
                "adc/24 ",
                "processed/24",
                "delay/room/2",
                "@bank/1/out/2/Main R",
                None,
            ):
                with (
                    self.subTest(target=target),
                    self.assertRaisesRegex(ValueError, "endpoint"),
                ):
                    compile_line(
                        shape,
                        2,
                        scene,
                        previous=before,
                        extra=[Wire("capture/0", target)],
                    )

    def test_exact_ids_preserve_network_feedback(self):
        masks = {0: 0, 5: 0}
        scenes = {0: empty(), 5: empty()}
        scenes[5]["FLEX 7"] = [(36 + 66, 1)]
        cable = [Wire("record/66", "net/66")]
        for previous in (None, scenes):
            for bad in [66.0, "66", False, True, [], None]:
                with (
                    self.subTest(slot=bad),
                    self.assertRaisesRegex(ValueError, "conflicting"),
                ):
                    compile_line(
                        masks, 0, scenes, previous=previous, returns=[bad], extra=cable
                    )
            with self.assertRaisesRegex(ValueError, "feedback"):
                compile_line(
                    masks, 0, scenes, previous=previous, returns=[66], extra=cable
                )
            for bad in (False, 0.0):
                with self.assertRaisesRegex(ValueError, "membership"):
                    compile_line(masks, bad, scenes, previous=previous, returns=[66])
                with self.assertRaisesRegex(ValueError, "membership"):
                    compile_line(
                        masks, 0, {bad: empty(), 5: empty()}, previous=previous
                    )
            with self.assertRaisesRegex(ValueError, "profile"):
                compile_line(
                    masks, 0, scenes, previous=previous, returns=[66], rate=96000.0
                )

    def test_ownership_and_loop_propagation(self):
        scene = empty()
        scene["Main L"] = [(24, 1)]
        scene["Main R"] = [(108, 1)]
        compile_line({0: 63}, 0, {0: scene})
        scene["FLEX 7"] = [("Main L", 0.3), ("Main R", 0.3)]
        with self.assertRaisesRegex(ValueError, "choose one"):
            compile_line({0: 63}, 0, {0: scene})
        with self.assertRaisesRegex(ValueError, "unavailable"):
            compile_line({0: 63, 1: 63}, 1, {0: scene, 1: empty()})

    def test_delayed_loop_and_headroom(self):
        wire = Wire("send", "delay/echo", 0.25)
        bounds = validate_paths([wire, Wire("delay/echo", "delay/echo", 0.5, 7)])
        self.assertEqual(bounds["delay/echo"][0], 0.5)
        for gain in (1, -1, 0.9999):
            with self.assertRaises(ValueError):
                validate_paths([wire, Wire("delay/echo", "delay/echo", gain, 1)])
        scene = empty()
        scene["Main L"] = [(0, 2), (1, -1)]
        _, heads = compile_line({0: 63}, 0, {0: scene})
        self.assertEqual(heads["out/0/Main L"], 3)
        scene["Main L"] = [(0, 1)] * 16
        with self.assertRaisesRegex(ValueError, "headroom"):
            compile_line({0: 63}, 0, {0: scene})
        scene["Main L"] = [(0, 0.001)] * 74
        with self.assertRaisesRegex(ValueError, "Overbooked"):
            compile_line({0: 63}, 0, {0: scene})

    def test_admission(self):
        for n in (2, 3, 6):
            for pc in range(n):
                for rate in (48000, 96000, 192000):
                    masks = dict.fromkeys(range(n), 63)
                    scenes = {u: empty() for u in masks}
                    compile_line(
                        masks, pc, scenes, rate=rate, framing=38, grant_framing=64
                    )
                    for raw in (491520000, 614400000, 768000000):
                        kw = {"rate": rate, "capacity": raw, "coding": 1.25}
                        if 345 * 10 * rate > raw:
                            with self.assertRaisesRegex(ValueError, "bandwidth"):
                                compile_line(masks, pc, scenes, **kw)
                        else:
                            with self.assertRaisesRegex(ValueError, "audio deadline"):
                                compile_line(masks, pc, scenes, **kw)

    def test_fixed_receive_windows(self):
        masks = {0: 63, 1: 63}
        scenes = {u: empty() for u in masks}
        for fs in (48000, 96000, 192000):
            with self.assertRaisesRegex(ValueError, "audio deadline"):
                compile_line(masks, 0, scenes, rate=fs, capacity=614400000)
            compile_line(masks, 0, scenes, rate=fs, capacity=768000000, adapter_ns=286)
            with self.assertRaisesRegex(ValueError, "audio deadline"):
                compile_line(
                    masks, 0, scenes, rate=fs, capacity=768000000, adapter_ns=287
                )
            ether = {
                "framing": 38,
                "grant_framing": 64,
                "rate": fs,
                "capacity": 1000000000,
            }
            self.assertEqual(link_margins(**ether), {"audio": 768, "grant": 664})
            compile_line(masks, 0, scenes, adapter_ns=664, **ether)
            with self.assertRaisesRegex(ValueError, "grant deadline"):
                compile_line(masks, 0, scenes, adapter_ns=665, **ether)
            compile_line({0: 63}, 0, {0: empty()}, rate=fs, capacity=1)

    def test_bad_transport_fields(self):
        for kwargs in (
            {"adapter_ns": -1},
            {"grant_framing": True},
            {"adapter_ns": float("nan")},
            {"coding": float("inf")},
        ):
            with self.assertRaisesRegex(ValueError, "profile"):
                link_margins(96000, 1000000000, **kwargs)


class Transitions(unittest.TestCase):
    def test_loop_only_during_blend(self):
        old, new = empty(), empty()
        old["Main R"] = [(0, 1.5)]
        new["Main L"] = [(1, 1.5)]
        cables = [Wire("out/0/Main R", "adc/1", 2), Wire("out/0/Main L", "adc/0", 2)]
        for scene in [old, new]:
            compile_line({0: 3}, 0, {0: scene}, extra=cables)
        with self.assertRaisesRegex(ValueError, "feedback"):
            compile_line({0: 3}, 0, {0: new}, extra=cables, previous={0: old})
        # With one cable removed the same blend has no loop.
        compile_line({0: 3}, 0, {0: new}, extra=cables[:1], previous={0: old})

    def test_blend_is_not_a_sum(self):
        a, b = empty(), empty()
        a["Main L"] = [(24, 1)]
        b["Main L"] = [(108, 1)]
        _, heads = compile_line({0: 1}, 0, {0: b}, previous={0: a})
        self.assertEqual(heads, {})
        b["Main L"].append((24, 0.25))
        with self.assertRaisesRegex(ValueError, "choose one"):
            compile_line({0: 1}, 0, {0: b}, previous={0: a})

    def test_previous_bus_is_private_to_pass(self):
        a, b = empty(), empty()
        a["Main L"] = [(0, 1)]
        b["Main L"] = [(1, 1)]
        b["Main R"] = [("Main L", 1)]
        # This return is legal because the old L cannot feed the new R.
        compile_line(
            {0: 3}, 0, {0: b}, previous={0: a}, extra=[Wire("out/0/Main R", "adc/0")]
        )
