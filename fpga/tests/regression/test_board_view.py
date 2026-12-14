# SPDX-License-Identifier: MIT
"""Fail closed on changes to the versioned interface or board budget."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import board_view as viewer


class BoardReview(unittest.TestCase):
    def setUp(self):
        self.spec = viewer.read(viewer.CONTRACT)

    def test_live_view(self):
        self.assertEqual(viewer.OUT.read_bytes(), viewer.render().encode("utf8"))

    def test_port_changes(self):
        top = viewer.TOP.read_text()
        self.assertEqual(viewer.check_ports(top, self.spec), (36, 187))
        for old, new in (
            ("adc_fs", "other_fs"),
            ("[31:0] status", "[30:0] status"),
            ("input wire wr", "output wire wr"),
            ("network_up,host_session", "network_up"),
            ("usb_clk,usb_fs", "usb_clk,usb_clk,usb_fs"),
        ):
            with self.subTest(change=new), self.assertRaises(ValueError):
                viewer.check_ports(top.replace(old, new), self.spec)

    def test_budget_and_constraints(self):
        board = viewer.read(viewer.BASE / "reports/audit/board.json")
        board["banks"]["13"]["paired_clock_guards"] = 0
        with self.assertRaises(ValueError):
            viewer.check_banks(board, self.spec)
        ucf = (viewer.BASE / "constraints/ise/system.ucf").read_text()
        for bad in (
            ucf.replace("8 ns", "10 ns"),
            ucf + '\nNET "clk" LOC = "unspecified";',
        ):
            with self.assertRaises(ValueError):
                viewer.check_clocks(bad, self.spec)
