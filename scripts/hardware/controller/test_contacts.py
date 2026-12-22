# SPDX-License-Identifier: MIT
"""Regression checks for the CORE connector boundary. No board generation."""
import json
import unittest

from carrier import FX3_REF, cable_targets, mate, carrier, check_fx3_bypass, check_boot, check_mux
from carrier import check_fx3_power, check_attach, check_host, usb_wiring, check_usb_harness
from netlist import HERE, core_contacts, expected, rows


class ContactTest(unittest.TestCase):
    def test_pd_boot_isolation(self):
        from carrier import check_pd_boot
        parts, pins = carrier(HERE.parent / "source/BETTY-MAIN.json")
        pc, host = [json.loads((HERE.parent / "power" / name).read_bytes())
                    for name in ("u85-policy.json", "u104-policy.json")]
        for node, net in (("U85.5","HPD_BOOT_SDA"), ("U104.6","PD_BOOT_SCL"),
                          ("U85.7","GND"), ("U104.1","HPD_LDO33"), ("R560.2","3V3"),
                          ("R643.2","PD_LDO33"), ("R285.2","3V3"), ("U103.2","GND"),
                          ("J301.E39","PD_BOOT_SCL")):
            with self.subTest(node=node), self.assertRaises(ValueError):
                check_pd_boot(parts, pins | {tuple(node.split(".")):net}, pc, host)
        with self.assertRaises(ValueError):
            check_pd_boot(parts, pins, host, pc)
        with self.assertRaises(ValueError):
            check_pd_boot(parts, pins, pc, host | {"power_role_swap":True})
        pc["main_load_contracts_in_priority_order"][1]["operator_confirmation"] = False
        with self.assertRaises(ValueError):
            check_pd_boot(parts, pins, pc, host)

    def test_filtered_supply_ownership(self):
        from carrier import check_filtered_supplies
        path = HERE.parent / "source/BETTY-MAIN.json"
        parts, pins = carrier(path)
        intent = json.loads(path.read_bytes())["intent"]
        for rail in intent["powerFlags"]:
            flags = intent["powerFlags"].copy()
            del flags[rail]
            with self.subTest(rail=rail), self.assertRaises(ValueError):
                check_filtered_supplies(dict(intent, powerFlags=flags), parts, pins)
        for key in (("U96", "A7"), ("U96", "A2"), ("U96", "B5"), ("Y5", "4"), ("U113", "14")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_filtered_supplies(intent, parts, pins | {key: "GND"})
        for ref in ("R5", "C10"):
            components = [dict(c, dnp=True) if c["ref"] == ref else c for c in intent["components"]]
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                check_filtered_supplies(dict(intent, components=components), parts, pins)

    def test_supervisor_bus(self):
        from carrier import check_supervisor_bus
        parts,pins=carrier(HERE.parent / "source/BETTY-MAIN.json")
        for key in [("U96","D9"),("J302","F9"),("U404","5"),("R701","2"),("C901","1")]:
            with self.assertRaises(ValueError):
                check_supervisor_bus(parts,dict(pins)|{key:"PD_SCL"})

    def test_preamp_control_chains(self):
        parts, pins = carrier(HERE.parent / "source/BETTY-MAIN.json")
        contacts = {r["signal"]: r for r in rows("contacts.csv") if r["signal"].startswith("AFE_")}
        for signal, site, owner in (("SCK", "A16", "N15"), ("MOSI", "A19", "M14"),
                                    ("MISO", "A21", "M13"), ("L_CS_N", "A23", "B5"),
                                    ("R_CS_N", "A18", "C5")):
            contact = contacts["AFE_" + signal]
            self.assertEqual((contact["CORE"], contact["site"], contact["core_endpoint"]),
                             ("J401", site, "U2." + owner))
        for row, bank in enumerate(("L", "R")):
            select, last = f"AFE_{bank}_CS_N", f"AFE_{bank}_MISO"
            data = "AFE_MOSI"
            for index in range(6):
                channel = row * 6 + index + 1
                ref = f"U{103 + channel * 10}"
                self.assertEqual(parts[ref][0], "PGA2500IDBR")
                output = last if index == 5 else f"F{channel:02}_SDO"
                self.assertEqual([pins[ref, str(p)] for p in range(10, 14)],
                                 [data, select, "AFE_SCK", output], ref)
                data = output
            self.assertEqual([pins["U76", str(row * 3 + p)] for p in (1, 2, 3)],
                             [select, last, "AFE_MISO"])

    def test_usb_wiring(self):
        wires = usb_wiring()
        self.assertEqual(len(wires), 35)
        check_usb_harness(wires)
        for bad in (wires[:-1], wires + wires[:1],
                    wires + [dict(wires[-1], **{"from":"USB.J6.3","to":"MAIN.J115.3"})],
                    [dict(wires[0], to="MAIN.J108.30")] + wires[1:],
                    wires[:-1] + [dict(wires[-1], toNet="VBUS")]):
            with self.assertRaises(ValueError):
                check_usb_harness(bad)

    def test_host_restart_netlist(self):
        # Ideal digital model after propagation and supervisor release delays.
        # Bind signals by package terminal so bypasses affect the result.
        _, pins = carrier(HERE.parent / "source/BETTY-MAIN.json")
        def net(ref, pad):
            return pins[ref, str(pad)]
        for cause in ("WATCHDOG_3V3", "AC_SENSE"):
            level = {"GND":False, "3V3":True, "WATCHDOG_3V3":True, "AC_SENSE":True}
            old = q = False
            for request, valid, expected in [
                (0,0,0), (1,0,0), (1,1,0), (0,1,0), (1,1,1),
                (1,0,0), (1,1,0), (1,1,0), (0,1,0), (1,1,1), (0,1,0)
            ]:
                level[cause] = valid
                level[net("U82",20)] = request
                level[net("U107",1)] = level[net("U107",3)] and level[net("U107",5)]
                clk = level[net("U108",3)]
                if not level[net("U108",1)]:
                    q = False
                elif clk and not old:
                    q = level[net("U108",2)]
                old = clk
                level[net("U108",5)] = q
                level[net("U109",4)] = level[net("U109",1)] and level[net("U109",2)]
                self.assertEqual(level[net("U86",14)], expected, cause)

    def test_two_independent_pd_policies(self):
        pc, host = [json.loads((HERE.parent / name).read_bytes())
                    for name in ("power/u85-policy.json", "power/u104-policy.json")]
        self.assertEqual(pc["i2ct"]["address_7bit"], 0x21)
        self.assertEqual(host["i2ct"]["address_7bit"], 0x20)
        self.assertEqual(host["enable"]["expander_7bit"], 0x24)
        self.assertEqual(host["straps"], {"ADC1":7,"ADC2":0,"startup":"SafeMode"})
        self.assertEqual(host["eeprom"]["address_7bit"], 0x50)
        self.assertNotEqual(host["eeprom"]["bus"], pc["eeprom"]["bus"])
        self.assertEqual(host["minimum_reserve_mw"], pc["separate_host_budget"]["dc_reserve_mw"])
        self.assertEqual(host["source_pdos"], [{"type":"fixed","millivolts":5000,"milliamps":3000}])
        self.assertEqual((host["power_role"],host["data_role"]), ("source","DFP"))
        self.assertFalse(host["sink_pdos"] or host["sink_path"] or host["power_role_swap"]
                         or host["data_role_swap"] or host["enable"]["default"])
        self.assertTrue(host["enable"]["requires_ac"] and host["enable"]["requires_full_output_budget"])
        self.assertFalse(host["release_approved"])

    def test_host_isolation(self):
        parts, pins = carrier(HERE.parent / "source/BETTY-MAIN.json")
        for node, net in [
            ("U86.1","24V_IN"), ("U86.14","3V3"), ("U103.34","5V"),
            ("U103.3","HPD_LDO33"), ("U82.3","GND"), ("U104.5","PD_BOOT_SDA"),
            ("J115.1","HOST_PP5"), ("U5.34","HOST_PP5"), ("U106.8","3V3"),
            ("U103.28","CC1"), ("U105.3","HOST_PP5"), ("U103.21","PD_SINK"),
            ("U86.14","HOST_REQ"), ("U107.3","3V3"), ("U108.5",None),
            ("U108.1","3V3"), ("U109.2","HOST_ARMED"), ("U107.5","3V3"),
        ]:
            with self.subTest(node=node), self.assertRaises(ValueError):
                check_host(parts, pins | {tuple(node.split(".")):net})

    def test_computer_sense_corners(self):
        # TPS3808G01 section 6.5. Initial resistor tolerance only.
        for sign in (-1, 1):
            top = 90900 * (1 + sign * .001)
            bottom = 10000 * (1 - sign * .001)
            trip = .405 * (1 + sign * .02) * (1 + top / bottom)
            falling = trip + sign * 25e-9 * top
            rising = 1.03 * trip + sign * 25e-9 * top
            self.assertGreater(falling, 3.99)
            self.assertLess(rising, 4.31)
        # R632 through R634. Bound DC states with local 5 V +/-5%.
        self.assertLess(5.25 / 9900 + 100e-9, .001)
        low = .4 * 10100 / 20000 + 100e-9 * 10100
        high = (4.75 - 300e-9 * 10100) * 9900 / 30100 - 100e-9 * 9900
        self.assertLess(low, .35)
        self.assertGreater(high, 1.)

    def setUp(self):
        self.contacts = rows("contacts.csv")
        _, self.pins = expected(HERE.parent / "source/BETTY-CORE.json")

    def test_swapped_gpif_endpoints(self):
        data = [r for r in self.contacts if r["signal"] in ("FX_DQ[0]", "FX_DQ[1]")]
        a, b = data
        a["core_endpoint"], b["core_endpoint"] = b["core_endpoint"], a["core_endpoint"]
        with self.assertRaises(ValueError):
            core_contacts(self.contacts, self.pins)

    def test_live_main_and_bypass(self):
        source = HERE.parent / "source/BETTY-MAIN.json"
        _, pins = carrier(source)
        mate(pins, self.pins)
        components = json.loads(source.read_text(encoding="utf8"))["intent"]["components"]
        assignments = rows("../source/bypass.csv")
        next(r for r in assignments if r["capacitor"] == "C800")["proposed_pin"] = "U96.H1"
        with self.assertRaisesRegex(ValueError, "allocation"):
            check_fx3_bypass(components, pins, assignments)

    def test_mux_orientations(self):
        parts, pins = carrier(HERE.parent / "source/BETTY-MAIN.json")
        for pad in (2,3,4,7,8,9,12,13,14,15,16,17,18,19):
            with self.subTest(pad=pad), self.assertRaises(ValueError):
                check_mux(parts, {**pins, ("U98",str(pad)): "GND"})

    def test_computer_cc_and_fallback(self):
        parts, pins = carrier(HERE.parent / "source/BETTY-MAIN.json")
        for ref, pad in [("U5","28"),("U5","29"),("U96","A9"),("U96","A10")]:
            with self.subTest(ref=ref,pad=pad), self.assertRaises(ValueError):
                check_mux(parts, {**pins, (ref,pad): "GND"})

    def test_detach_requires_local_power_and_discharge(self):
        parts, pins = carrier(HERE.parent / "source/BETTY-MAIN.json")
        for pad, value in [(("U102","5"),None), (("U102","1"),"VBUS"),
                           (("U96","E11"),"HOST_5V"), (("U102","3"),"5V"),
                           (("R630","1"),"5V"), (("J115","1"),"FX_VBUS_SENSE")]:
            with self.subTest(pad=pad), self.assertRaises(ValueError):
                check_attach(parts, {**pins, pad:value})

    def test_clock_and_supply_faults(self):
        parts, pins = carrier(HERE.parent / "source/BETTY-MAIN.json")
        for pad, value in [(("U96","E6"),"GND"), (("U96","C6"),"FX_CLK19"),
                           (("U100","3"),"5V"), (("U100","4"),"GND"),
                           (("FB2","2"),"FX_1V2_TX"), (("R628","2"),"5V")]:
            with self.subTest(pad=pad), self.assertRaises(ValueError):
                check_fx3_power(parts, {**pins, pad:value})
        with self.assertRaises(ValueError):
            check_fx3_power({**parts, "R626":parts["R269"]}, pins)

    def test_boot_bias(self):
        parts, pins = carrier(HERE.parent / "source/BETTY-MAIN.json")
        for key, net in [(("R620","2"),"1V8"), (("U96","H4"),"GND"),
                         (("U97","5"),"FX_SPI_MISO"), (("R999","1"),"FX_SPI_MOSI")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_boot(parts, {**pins, key: net})

    def test_extra_branch(self):
        self.pins["R9999", "1"] = "HOST_DP"
        with self.assertRaises(ValueError):
            core_contacts(self.contacts, self.pins)

    def test_wrong_mate(self):
        self.contacts[0]["MAIN"] = "J302"
        with self.assertRaises(ValueError):
            core_contacts(self.contacts, self.pins)

    def test_reserved_contact_grounded(self):
        next(p for p in self.contacts if p["role"] == "reserve")["signal"] = "GND"
        with self.assertRaises(ValueError):
            core_contacts(self.contacts, self.pins)

    def test_missing_site(self):
        self.contacts[-1] = self.contacts[-2].copy()
        with self.assertRaises(ValueError):
            core_contacts(self.contacts, self.pins)

    def test_carrier_contract(self):
        # Derive only the carrier boundary from the contracts. This fixture
        # cannot be used as evidence of a completed MAIN schematic.
        main = cable_targets()
        for row in self.contacts:
            name, role = row["signal"], row["role"]
            main[row["MAIN"],row["site"]] = name if role in (
                "active","FX3","rail","return") else None
            if role == "active":
                for endpoint in row["main_endpoint"].split():
                    main.setdefault(tuple(endpoint.split(".")),name)
            if role == "rail":
                main["supply",name] = name
        for row in rows("fx3-package.csv"):
            main[FX3_REF,row["ball"]] = row["net"] or None
        main["R600","1"]="FX_ONLINE"
        main["R600","2"]="GND"
        mate(main,self.pins)
        for key,signal in [((FX3_REF,"F10"),"FX_DQ[1]"), (("J108","2"),"HOST_DP"),
                           (("J301","A39"),"GND"), (("J302","E5"),None),
                           (("R600","2"),"1V8"), (("R600","1"),None)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                mate(main | {key:signal},self.pins)


if __name__ == "__main__":
    unittest.main()
