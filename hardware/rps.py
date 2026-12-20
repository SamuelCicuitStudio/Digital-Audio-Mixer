# SPDX-License-Identifier: MIT
"""Purchased power assembly. No custom mains board, PCB lands or transfer circuit."""


def populate(board, facts):
    # The numbers on the contact symbols are cavity numbers, not PCB pads.
    # Two unpopulated DC cavities do not remove the live contacts on CN2.
    board.policy.update(sheets="single", maxPaper="A4")
    vh = "https://www.jst-mfg.com/product/pdf/eng/eVH.pdf"
    doc = "https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-spec.pdf"
    board.stock("J1", "CN1 mate / AC boundary", "Conn_01x03",
                ["ENTRY_N", None, "ENTRY_L"],
                facts("JST", "VHR-3N", vh, Assembly="Harness study / hold"))
    board.part("A1", "Purchased AC to DC module",
               facts("MEAN WELL", "RPS-65-24", doc, Voltage="24 V", Current="2.71 A",
                     Power="65 W", Assembly="Purchased module / no carrier PCB"),
               [dict(number=n, name=label, net=net, type=kind, side=side)
                for n, label, net, kind, side in [
                    ("IN1", "CN1.1 N", "ENTRY_N", "passive", "left"),
                    ("IN3", "CN1.3 L", "ENTRY_L", "passive", "left"),
                    ("OUT1", "CN2.1 +V", "AC_24V", "passive", "right"),
                    ("OUT2", "CN2.2 +V", "AC_24V", "power_out", "right"),
                    ("OUT3", "CN2.3 -V", "GND", "power_out", "right"),
                    ("OUT4", "CN2.4 -V", "GND", "passive", "right")]])
    board.stock("J2", "W09 / CN2 mate", "Conn_01x04",
                [None, "AC_24V", "GND", None],
                facts("JST", "VHR-4N", vh, Assembly="Harness study / hold"))
    for ref, line in [
        ("J1", "IEC C14 + rocker / KEB2 4302.2002"),
        ("J1", "One AC cord. CN1.2 absent."),
        ("A1", "24 V DC / 2.71 A / 65 W nominal."),
        ("A1", "Do not energize. Verify PE and protection."),
        ("J2", "To MAIN J109. Leave 1 and 4 empty."),
        ("J2", "Verify crimp rating and polarity."),
    ]:
        board.note(ref, line, "C1 / entry study" if ref == "J1" else "RPS-65 p4 / C1 W09 study", "design")
    return dict(id="W09", **{"from": "RPS.J2", "to": "MAIN.J109"},
                pins=[[2, 1, "AC_24V"], [3, 2, "GND"]])

