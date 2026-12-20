# SPDX-License-Identifier: MIT
"""C2 mono AUX study. Keep power and state requests local to each row."""


def populate(b, ic, ti, facts, section, s):
    def note(ref, text):
        b.note(ref, text, "AUX control plan", "design")

    # Two ports per row, P0 selects the relay and P1 enables the amplifier.
    # These independent controls allow time for relay operation and release.
    for row in range(2):
        ref = "U" + str(83 + row)
        section("AuxRow" + "LR"[row], ref)
        names = [f"F{row*6+i:02}_" for i in range(1,7)]
        ic(ref, f"AUX commands / I2C {33+row:02X}h",
           ti("TCA9535PWR","tca9535","Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm"),
           "INT_N A1 A2 P00 P01 P02 P03 P04 P05 P06 P07 GND P10 P11 P12 P13 P14 P15 P16 P17 A0 SCL SDA VCC",
           ["-", "3V3" if row else "GND", "GND"] +
           [n+"HP_SEL" for n in names] + ["-","-","GND"] +
           [n+"HP_ARM" for n in names] + ["-","-","GND" if row else "3V3","PD_SCL","PD_SDA","3V3"])
        s.c("100n","3V3",owner=ref)
        note(ref, "Write both latches low first. Ports 06, 07, 16 and 17 are spare outputs. Never recall ARM.")

    for i in range(1,13):
        f = f"F{i:02}_"
        gate, buf, amp = [f"U{300+10*i+k}" for k in range(3)]
        relay, fet, diode = f"K{i}", f"Q{i}", f"D{i}"
        section(f"Aux{i:02}",gate,buf,amp,relay,fet,diode)
        ic(gate,f"F{i:02} / TRS transmit",
           ti("SN74LVC138APWR","sn74lvc138a","Package_SO:TSSOP-16_4.4x5mm_P0.65mm"),
           "A0 A1 A2 G0_N G1_N G2 Y7 GND Y6 Y5 Y4 Y3 Y2 Y1 Y0 VCC",
           [f+"TX",f+"T",f+"X",f+"RX",f"P48_REQ{i:02}",f+"HP_SEL","-","GND",
            "-","-","-",f+"HP_N","-","-","-","3V3"])
        note(gate,"Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.")
        ic(buf,f"F{i:02} / route veto",
           ti("SN74LVC2G125DCUR","sn74lvc2g125","Package_SO:VSSOP-8_2.3x2mm_P0.5mm"),
           "OE1_N A1 Y2 GND A2 Y1 OE2_N VCC",
           [f+"HP_SEL",f+"T",f+"HP_EN","GND",f+"HP_ARM",f+"LINE_T",f+"HP_N","3V3"])
        note(buf,"SEL blocks the line switch. ARM enables the driver only with a valid route.")
        ic(amp,f"F{i:02} / mono to both ears",
           ti("OPA1622IDRCR","opa1622","Package_SON:Texas_DRC0010J"),
           "PA VP GND VM PB NB OB EN OA NA EP",
           [f+"EAR_AP","AVP5","GND","AVN5",f+"EAR_BP",f+"EAR_BN",f+"EAR_B",f+"HP_EN",
            f+"EAR_A",f+"EAR_AN","AVN5"])
        note(amp,"Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.")
        contact=ic(relay,"TRS / de-energized line",facts(
            "Omron","G6K-2F-Y DC3","https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6k.pdf#page=6",
            "Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y",Voltage="3V",Package="SMD DPDT"),
            "COIL+ NC_A COM_A NO_A NO_B COM_B NC_B COIL-",
            [f+"COIL",f+"LINE_P",f+"TRS_P",f+"TIP",f+"RING",f+"TRS_N",f+"LINE_N","GND"])
        # KiCad uses IEC contact numbers. The footprint rotates Omron's
        # top view 90 degrees clockwise. Pad A1 is Omron pin 1 (+).
        for pad,number in zip(contact["pins"],"A1 12 11 14 24 21 22 A2".split(),strict=True):
            pad[0]=number
        note(relay,"A1 positive. Select muted, wait for contacts and confirm the load before ARM.")
        ic(fet,"Coil / high side",facts(
            "Diodes Incorporated","DMG2305UX-7","https://www.diodes.com/part/view/DMG2305UX",
            "Package_TO_SOT_SMD:SOT-23",Voltage="-20V",Package="SOT-23"),
            "G S D",[f+"HP_N","3V3",f+"COIL"])
        ic(diode,"Flyback clamp",facts(
            "onsemi","1N4148WS","https://www.onsemi.com/pdf/datasheet/1n4148ws-d.pdf",
            "Diode_SMD:D_SOD-323",Voltage="75V",Package="SOD-323"),
            "K A",[f+"COIL","GND"])
        for dev in (gate,buf):
            s.c("100n","3V3",owner=dev)
        for rail in ("AVP5","AVN5"):
            s.c("100n",rail,owner=amp)
        for name,rail,owner in (("HP_SEL","GND",gate),("HP_ARM","GND",buf),("HP_N","3V3",fet),
                                ("LINE_T","GND",buf),("HP_EN","GND",amp)):
            s.r("10K",f+name,rail,owner)
        for side,tip in (("A","TIP"),("B","RING")):
            ear=f+"EAR_"+side
            for from_net,to_net in ((f+"DRIVE_P",ear+"P"),(ear+"P","GND"),
                                    (f+"DRIVE_N",ear+"N"),(ear+"N",ear)):
                s.r("10K",from_net,to_net,amp)
            s.r("2R2",ear,f+tip,amp)
