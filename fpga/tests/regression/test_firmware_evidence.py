# SPDX-License-Identifier: MIT
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "audit"))
from live_c1 import firmware_suite


class FirmwareEvidence(unittest.TestCase):
    log = """1: PASS sink snapshot
1/2 Test #1: pd_monitor .......... Passed  0.01 sec
2/2 Test #2: supervisor .......... Passed  0.01 sec
100% tests passed, 0 tests failed out of 2
"""

    def parse(self, log):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "suite.log"
            path.write_text(log, encoding="utf8")
            return firmware_suite(path, ["pd_monitor", "supervisor"],
                                  {"pd_monitor": ["sink snapshot"]})

    def test_silent_test_needs_ctest_success(self):
        self.assertEqual(self.parse(self.log)["supervisor"], ["Passed"])

    def test_incomplete_or_misattributed_run(self):
        for bad in (self.log.replace("1: PASS", "2: PASS"),
                    self.log.replace("supervisor", "pd_monitor"),
                    self.log.replace("Passed", "Failed", 1),
                    self.log.replace("100%", "50%"),
                    self.log.replace("#2:", "#1:"),
                    self.log + self.log):
            with self.subTest(log=bad), self.assertRaises(ValueError):
                self.parse(bad)
