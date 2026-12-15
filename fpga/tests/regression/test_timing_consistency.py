# SPDX-License-Identifier: MIT
"""Small synthetic report fragments for the ISE reader. No implementation data."""

import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "audit"))
from timing import read

CLEAN = {
    "design.syr": "Target Device : xc7a200t-2-fbg484\nTop Module Name : betty_strip\n",
    "mapped.mrp": """Xilinx Mapping Report File for Design 'betty_strip'
Target Device : xc7a200t
Target Package : fbg484
Target Speed : -2
""",
    "routed.par": """"betty_strip" is an NCD, version 3.2, device xc7a200t, package fbg484, speed -2
 TS_core_clk = PERIOD TIMEGRP "core_clk" 8 | SETUP | 0.001ns| 7.999ns| 0| 0
 ns HIGH 50%                               | HOLD  | 0.010ns|        | 0| 0
All signals are completely routed.
Number of error messages: 0
""",
    "timing.twr": """Device,package,speed: xc7a200t,fbg484,C,-2
Timing constraint: TS_core_clk = PERIOD TIMEGRP "core_clk" 8 ns HIGH 50%;
 5 paths analyzed, 4 endpoints analyzed, 0 failing endpoints
 0 timing errors detected. (0 setup errors, 0 hold errors, 0 component switching limit errors)
 Minimum period is 7.999ns.
Timing constraint: Unconstrained path analysis

 3 paths analyzed, 3 endpoints analyzed, 0 failing endpoints
 0 timing errors detected.
All constraints were met.
Timing errors: 0  Score: 0  (Setup/Max: 0, Hold: 0)
Analysis completed
""",
}


class ReportConsistency(unittest.TestCase):
    def parse(self, edits=()):
        text = CLEAN.copy()
        for filename, old, replacement in edits:
            self.assertIn(old, text[filename])
            text[filename] = text[filename].replace(old, replacement, 1)
        with TemporaryDirectory() as temp:
            root = Path(temp)
            for name, body in text.items():
                (root / name).write_text(body, encoding="ascii")
            return read(root)

    def test_internal_closure_is_not_external(self):
        result = self.parse()
        self.assertTrue(result["internal_periods_met"])
        self.assertFalse(result["external_timing_closed"])
        self.assertEqual(result["tns_ns"], 0)

    def test_unconstrained_failure_is_counted_separately(self):
        result = self.parse(
            (
                ("timing.twr", "3 endpoints analyzed, 0", "3 endpoints analyzed, 1"),
                (
                    "timing.twr",
                    "0 timing errors detected.\nAll constraints were met.",
                    "1 timing errors detected. (0 setup errors, 1 hold errors)",
                ),
                (
                    "timing.twr",
                    "Timing errors: 0  Score: 0  (Setup/Max: 0, Hold: 0)",
                    "Timing errors: 1  Score: 10  (Setup/Max: 0, Hold: 10)",
                ),
            )
        )
        self.assertTrue(result["internal_periods_met"])
        self.assertFalse(result["external_timing_closed"])
        self.assertEqual(result["trce_errors"], 1)
        self.assertIsNone(result["tns_ns"])

    def test_reject_corrupt_reports(self):
        for filename, old, replacement in (
            ("mapped.mrp", "betty_strip", "betty_system"),
            ("mapped.mrp", "fbg484", "fbg676"),
            ("routed.par", "speed -2", "speed -1"),
            ("routed.par", "error messages: 0", "error messages: 1"),
            ("routed.par", "0.001ns", "-0.001ns"),
            ("routed.par", "0.010ns", "-0.010ns"),
            ("routed.par", "| SETUP", "| OTHER"),
            ("routed.par", "| HOLD", "| OTHER"),
            ("routed.par", 'core_clk" 8', 'core_clk" 10'),
            ("timing.twr", "C,-2", "C,-3"),
            ("timing.twr", "0 timing errors detected", "1 timing errors detected"),
            ("timing.twr", "0 failing endpoints", "1 failing endpoints"),
            ("timing.twr", "0 timing errors detected", "timing errors unknown"),
            ("timing.twr", "Score: 0", "Score: 10"),
            (
                "timing.twr",
                "Analysis completed",
                "Timing errors: 0\nAnalysis completed",
            ),
            (
                "timing.twr",
                "Timing constraint: Unconstrained",
                (
                    'Timing constraint: TS_core_clk = PERIOD TIMEGRP "core_clk" 8 ns HIGH 50%;\n'
                    " 5 paths analyzed, 4 endpoints analyzed, 0 failing endpoints\n"
                    " 0 timing errors detected.\nTiming constraint: Unconstrained"
                ),
            ),
        ):
            with self.subTest(file=filename, old=old), self.assertRaises(ValueError):
                self.parse(((filename, old, replacement),))
