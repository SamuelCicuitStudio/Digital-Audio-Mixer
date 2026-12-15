# SPDX-License-Identifier: MIT
"""Exercise the baseline checks without a Vivado installation."""

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "audit"))
import vivado_baseline as audit


class VivadoBaseline(unittest.TestCase):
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
