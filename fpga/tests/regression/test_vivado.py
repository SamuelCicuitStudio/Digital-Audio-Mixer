# SPDX-License-Identifier: MIT
"""Exercise the baseline checks without a Vivado installation."""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "audit"))
import vivado_baseline as audit
import prototype
from ae_source import source


class VivadoBaseline(unittest.TestCase):
    def test_z_replay_against_y(self):
        reports = ROOT / "reports/audit"
        changes = {
            f"rtl/betty_link/management/{module}.v"
            for module in ("gateway", "line_map", "system_group")
        }
        for name, key in (
            ("regression", "sha256"),
            ("full-line", "sha256"),
            ("port-map", "source_sha256"),
            ("portability", "sha256"),
        ):
            with self.subTest(report=name):
                y, z = [
                    json.loads((reports / f"{name}-{rev}.json").read_bytes())
                    for rev in ("Y", "Z")
                ]
                old, new = y.pop(key), z.pop(key)
                self.assertEqual(y, z)
                self.assertEqual(old.keys(), new.keys())
                self.assertEqual({p for p in old if old[p] != new[p]}, changes)

    def test_aa_replay_against_z(self):
        reports = ROOT / "reports/audit"
        changes = {
            "rtl/betty_link/management/gateway.v",
            "rtl/betty_link/management/system_group.v",
            "rtl/betty_link/protocol/link_codec.v",
            "rtl/ethernet/mac_tx.v",
            "rtl/ethernet/pcm_packet.v",
            "rtl/top/betty_network.v",
            "rtl/top/betty_system.v",
        }
        for name, key in (("regression", "sha256"), ("full-line", "sha256"),
                          ("port-map", "source_sha256")):
            with self.subTest(report=name):
                old, new = [
                    json.loads((reports / f"{name}-{rev}.json").read_bytes())
                    for rev in ("Z", "AA")
                ]
                a, b = old.pop(key), new.pop(key)
                self.assertEqual(old, new)
                self.assertEqual(a.keys(), b.keys())
                self.assertEqual({p for p in a if a[p] != b[p]}, changes)

    def test_ab_replay_against_aa(self):
        reports = ROOT / "reports/audit"
        changes = {
            "rtl/audio_interfaces/audio_bridge.v",
            "rtl/betty_link/forwarding/link_path.v",
            "rtl/betty_link/management/system_group.v",
            "rtl/betty_link/protocol/link_codec.v",
            "rtl/ethernet/mac_rx.v",
            "rtl/ethernet/mac_tx.v",
            "rtl/ethernet/pcm_packet.v",
            "rtl/ethernet/playout.v",
            "rtl/mixer/system_mixer.v",
            "rtl/top/betty_network.v",
            "rtl/top/betty_system.v",
        }
        for name in ("regression", "full-line"):
            with self.subTest(report=name):
                old, new = [
                    json.loads((reports / f"{name}-{rev}.json").read_bytes())
                    for rev in ("AA", "AB")
                ]
                a, b = old.pop("sha256"), new.pop("sha256")
                self.assertEqual(old, new)
                self.assertEqual(a.keys(), b.keys())
                self.assertEqual({p for p in a if a[p] != b[p]}, changes)

    def test_parallel_profile(self):
        self.assertEqual(prototype.verify(), {
            "13": 22, "14": 22, "15": 40, "16": 38, "34": 32, "35": 33,
        })

    def test_ae_external_phase(self):
        reports = ROOT / "reports/audit"
        original = json.loads((reports / "vivado-AE-routed.json").read_bytes())
        peer = json.loads((reports / "vivado-AE-peer.json").read_bytes())
        for path, digest in original["inputs"].items():
            self.assertEqual(audit.digest(source(ROOT / path)), digest, path)
        self.assertEqual(peer["sha256"]["parent_route"], original["stages"]["route"]["artifact_sha256"])
        self.assertEqual(peer["sha256"]["peer.xdc"], audit.digest(ROOT / "constraints/vivado/peer.xdc"))
        for name in ("step.tcl", "peer.tcl", "report.tcl"):
            self.assertEqual(peer["sha256"][name], audit.digest(audit.PROJECT / name))
        self.assertEqual(original["post_route"]["timing"]["overall"]["hold"]["failing"], 76)
        self.assertEqual(peer["routing"], original["routing"])
        self.assertEqual(peer["routing"]["fully_routed_nets"], 81270)
        self.assertEqual(peer["routing"]["nets_with_routing_errors"], 0)
        self.assertEqual(peer["timing"]["between_clocks"], original["post_route"]["timing"]["between_clocks"])
        self.assertFalse(any(peer["timing"]["checks"].values()))
        for metric in peer["timing"]["overall"].values():
            self.assertGreater(metric["worst_ns"], 0)
            self.assertEqual(metric["failing"], 0)
        for edge in ("min", "max"):
            for direction, n in (("in", 104), ("out", 80)):
                result = peer["external"][direction + "_" + edge]
                self.assertEqual(result["ports"], n)
                self.assertGreater(result["worst_ns"], 0)
        self.assertEqual(len(peer["gray_bus_skew_ns"]), 8)
        self.assertLess(max(peer["gray_bus_skew_ns"]), 4)
        self.assertEqual(sum(peer["cdc"]["payload_paths"].values()), 1200)

    def test_ae_fifo_control(self):
        reports = ROOT / "reports/audit"
        clocks = json.loads((reports / "diagnostic-clocks-AE.json").read_bytes())
        fifo = json.loads((reports / "fifo-proof-AE.json").read_bytes())
        for evidence in (clocks, fifo):
            for path, digest in evidence["sha256"].items():
                self.assertEqual(audit.digest(source(ROOT / path)), digest, path)
        self.assertEqual(clocks["synchronizers"]["releases"], 6)
        self.assertEqual(clocks["synchronizers"]["fifo"], 4)
        for name in ("clear", "step"):
            self.assertEqual(fifo["induction"][name]["verdict"], "proved")

    def test_control_and_io_replays(self):
        reports = ROOT / "reports/audit"
        deltas = {
            "AC": {"rtl/audio_interfaces/audio_bridge.v", "rtl/synchronization/frame_fifo.v",
                   "rtl/top/betty_system.v"},
            "AD": {"rtl/audio_interfaces/audio_bridge.v", "rtl/audio_interfaces/serial_audio.v"},
            "AE": {"rtl/dsp/dynamics/strip_bank.v"},
        }
        for name in ("regression", "full-line"):
            original = json.loads((reports / f"{name}-AB.json").read_bytes())
            previous = original.pop("sha256")
            for rev, changes in deltas.items():
                with self.subTest(name=name, revision=rev):
                    data = json.loads((reports / f"{name}-{rev}.json").read_bytes())
                    current = data.pop("sha256")
                    self.assertEqual(original, data)
                    self.assertEqual(current.keys(), previous.keys())
                    self.assertEqual({p for p in current if current[p] != previous[p]}, changes)
                    previous = current
            for path, digest in previous.items():
                if path.startswith("rtl/"):
                    self.assertEqual(digest, audit.digest(source(ROOT / path)))

    def test_ab_timing_closure(self):
        reports = ROOT / "reports/audit"
        spread = json.loads((reports / "vivado-AB-spread.json").read_bytes())
        result = json.loads((reports / "vivado-AB-routed.json").read_bytes())
        self.assertEqual(result["scope"], "routed")
        self.assertEqual(result["inputs"], spread["inputs"])
        self.assertEqual(result["placement"], spread["placement"])
        self.assertEqual(len(result["inputs"]), 34)
        frozen = json.loads((reports / "regression-AB.json").read_bytes())["sha256"]
        for path, digest in result["inputs"].items():
            expected = audit.digest(ROOT / path) if path.startswith("constraints/") else frozen[path]
            self.assertEqual(expected, digest)
        route = result["routing"]
        self.assertEqual(route["fully_routed_nets"], 79434)
        self.assertEqual(route["routable_nets"], route["fully_routed_nets"])
        self.assertEqual(route["nets_with_routing_errors"], 0)
        self.assertEqual(route["final_node_overlaps"], 0)
        for check in ("setup", "hold", "pulse_width"):
            timing = result["post_route"]["timing"]["overall"][check]
            self.assertEqual(timing["failing"], 0)
            self.assertGreater(timing["worst_ns"], 0)

    def test_aa_routing_and_timing_are_separate(self):
        self.check_placement("AA")
        reports = ROOT / "reports/audit"
        spread = json.loads((reports / "vivado-AA-spread.json").read_bytes())
        result = json.loads((reports / "vivado-AA-routed.json").read_bytes())
        self.assertEqual(result["scope"], "routed")
        self.assertEqual(result["inputs"], spread["inputs"])
        self.assertEqual(result["placement"], spread["placement"])
        for stage in audit.STAGES:
            self.assertEqual(result["stages"][stage], spread["stages"][stage])
        route = result["routing"]
        self.assertEqual(route["fully_routed_nets"], route["routable_nets"])
        self.assertEqual(route["nets_with_routing_errors"], 0)
        routed = result["post_route"]
        self.assertGreater(routed["timing"]["overall"]["setup"]["failing"], 0)
        self.assertEqual(routed["timing"]["overall"]["hold"]["failing"], 0)
        for kind in ("setup", "hold"):
            self.assertEqual(routed[kind]["unique_endpoints"],
                             routed["timing"]["within_clock"]["core_clk"][kind]["failing"])

    def test_y_placement_control(self):
        self.check_placement("Y")

    def test_z_placement(self):
        self.check_placement("Z")

    def check_placement(self, revision):
        reports = ROOT / "reports/audit"
        record = json.loads((reports / f"vivado-{revision}.json").read_bytes())
        replay = json.loads((reports / f"regression-{revision}.json").read_bytes())
        self.assertEqual(record["scope"], "placement estimates only")
        self.assertEqual(set(record["stages"]), set(audit.STAGES))
        self.assertEqual(len(record["inputs"]), 34)
        for path, digest in record["inputs"].items():
            expected = (
                audit.digest(ROOT / path)
                if path.startswith("constraints/")
                else replay["sha256"][path]
            )
            self.assertEqual(digest, expected, path)
        placement = record["placement"]
        ref = placement["timing"]["within_clock"]["core_clk"]["setup"]
        self.assertEqual(placement["setup"]["unique_endpoints"], ref["failing"])
        for groups in ("by_origin", "by_pair"):
            entries = placement["setup"][groups].values()
            self.assertEqual(sum(g["count"] for g in entries), ref["failing"])
        self.assertEqual(placement["setup"]["worst"]["slack_ns"], ref["worst_ns"])

    def test_periods_and_no_exceptions(self):
        ucf = (ROOT / "constraints/ise/system.ucf").read_text()
        xdc = (ROOT / "constraints/vivado/system.xdc").read_text()
        lines = [s for s in xdc.splitlines() if s and not s.startswith("#")]
        self.assertEqual(len(lines), 3)
        for name, (port, period) in audit.CLOCKS.items():
            self.assertIn(f'NET "{port}" TNM_NET = "{name}";', ucf)
            self.assertIn(f'PERIOD "{name}" {period} ns HIGH 50%;', ucf)
            pattern = (
                rf"create_clock -name {name}\s+-period\s+{period}\.000 "
                rf"-waveform \{{0 {period // 2}\}}\s+\[get_ports {port}\]"
            )
            self.assertEqual(
                sum(bool(re.fullmatch(pattern, line)) for line in lines), 1
            )

    def test_reported_clocks(self):
        report = "\n".join(
            f"{name} {ns}.000 {{0.000 {ns / 2:.3f}}} P {{{pin}}}"
            for name, (pin, ns) in audit.CLOCKS.items()
        )
        self.assertEqual(len(audit.clock_check(report)), 3)
        for bad in (
            "",
            report.replace("usb_clk", "clk"),
            report.replace("4.000", "5.000"),
            report.replace("8.000", "9.000"),
            report + "\n" + report,
        ):
            with self.assertRaises(ValueError):
                audit.clock_check(bad)

    def test_memory_check_needs_negative_control(self):
        passed = "SAT proof finished - no model found: SUCCESS!\n"
        failed = "SAT proof finished - model found: FAIL!\n"
        text = "Yosys example\n" + passed * 4 + failed + "End of script."
        self.assertEqual(audit.rx_proof(text)["inductive_cases"], 3)
        for invalid in (
            text.replace(failed, passed),
            text.replace(passed, "", 1),
            text[:-5],
        ):
            with self.assertRaises(ValueError):
                audit.rx_proof(invalid)

    def test_endpoints_must_match_timing(self):
        header = "start\tend\tslack_ns\n"
        path = "group/map/a/C\tgroup/to_b/out/D\t-0.200\n"
        reference = {"failing": 1, "worst_ns": -0.2, "total_negative_ns": -0.2}
        result = audit.endpoints(header + path, reference)
        self.assertEqual(result["by_pair"]["group/map to group/to_b"]["count"], 1)
        self.assertEqual(
            audit.block("mixer/lanes[9].strip/eq/test/C"), "mixer/lanes.strip"
        )
        for invalid in (
            header,
            header + path * 2,
            header + path.replace("-0.2", "-0.3"),
        ):
            with self.assertRaises(ValueError):
                audit.endpoints(invalid, reference)

    def test_timing_preserves_negative_slack(self):
        data = audit.metrics("-1.52 -3 7 22 0.2 0.0 0 22 1.1 0.0 0 13".split())
        self.assertEqual(data["setup"]["failing"], 7)
        self.assertEqual(data["setup"]["worst_ns"], -1.52)
        self.assertEqual(data["hold"]["failing"], 0)
        with self.assertRaises(ValueError):
            audit.metrics("-1.52 -3 0 22 0.2 0.0 0 22".split())

    def test_routing_requires_a_final_count(self):
        report = """# of routable nets..... : 18 :
# of fully routed nets..... : 18 :
# of nets with routing errors..... : 0 :"""
        initial = """Number of Failed Nets = 18
Number of Unrouted Nets = 18
Number of Partially Routed Nets = 0
Number of Node Overlaps = 0
"""
        complete = initial + initial.replace("= 18", "= 0")
        self.assertEqual(audit.routing(complete, report)["fully_routed_nets"], 18)
        with self.assertRaises(ValueError):
            audit.routing(initial + "Number of Nodes with overlaps = 0", report)
        with self.assertRaises(ValueError):
            audit.routing(complete, report.replace("18", "14", 1))
