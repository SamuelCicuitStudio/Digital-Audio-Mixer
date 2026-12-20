# SPDX-License-Identifier: MIT
"""C2 mono AUX study. Keep power and state requests local to each row."""


def populate(b, ic, ti, facts, section, s):
    def note(ref, text):
        b.note(ref, text, "AUX control plan", "design")

    # P0 disconnects the balanced path before P1 can arm the two ear drivers.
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
        gate, buf, amp, sw = [f"U{300+10*i+k}" for k in range(4)]
        section(f"Aux{i:02}",gate,buf,amp,sw)
        ic(gate,f"F{i:02} / TRS transmit",
           ti("SN74LVC138APWR","sn74lvc138a","Package_SO:TSSOP-16_4.4x5mm_P0.65mm"),
           "A0 A1 A2 G0_N G1_N G2 Y7 GND Y6 Y5 Y4 Y3 Y2 Y1 Y0 VCC",
           [f+"TX",f+"T",f+"X",f+"RX",f"P48_REQ{i:02}",f+"HP_SEL","-","GND",
            "-","-","-",f+"HP_N","-","-","-","3V3"])
        note(gate,"Y3 asserts on TRS transmit only. Veto removes TX and T. Check decoder skew before release.")
        ic(buf,f"F{i:02} / route veto",
           ti("SN74LVC2G125DCUR","sn74lvc2g125","BETTY:DCU0008A"),
           "OE1_N A1 Y2 GND A2 Y1 OE2_N VCC",
           [f+"HP_SEL",f+"T",f+"HP_EN","GND",f+"HP_ARM",f+"LINE_T",f+"HP_N","3V3"])
        note(buf,"SEL blocks the line switch. ARM enables the driver only with a valid route.")
        ic(amp,f"F{i:02} / mono to both ears",
           ti("OPA1622IDRCR","opa1622","Package_SON:Texas_DRC0010J"),
           "PA VP GND VM PB NB OB EN OA NA EP",
           [f+"EAR_AP","AVP5","GND","AVN5",f+"EAR_BP",f+"EAR_BN",f+"EAR_B",f+"HP_EN",
            f+"EAR_A",f+"EAR_AN","AVN5"])
        note(amp,"Thermal pad to AVN5. Keep the two outputs separate. Check DC, load, faults and heat.")
        # MAX14778 Tables 1 and 2. Do not load channel 0 or 3. A is tip, B ring.
        ic(sw, f"F{i:02} / TRS selector", facts(
            "Analog Devices","MAX14778ETP+",
            "https://www.analog.com/media/en/technical-documentation/data-sheets/MAX14778.pdf#page=10",
            "Package_DFN_QFN:TQFN-20-1EP_5x5mm_P0.65mm_EP3.1x3.1mm",
            Package="T2055+4", Voltage="3.0 to 5.5V", Rating="+/-25V signal"),
            "BCOM VP GND VN ACOM A0 A1 A2 A3 ENA SA0 SA1 VDD SB1 SB0 ENB B3 B2 B1 B0 EP",
            [f+"TRS_N",f+"VP","GND",f+"VN",f+"TRS_P","-",f+"LINE_P",f+"TIP","-",
             f+"T",f+"LINE_T",f+"HP_EN","3V3",f+"HP_EN",f+"LINE_T",f+"T","-",
             f+"RING",f+"LINE_N","-",f+"VN"])
        note(sw,"Pin 4 and pad 21 to VN. Keep pump loops local. Check off-state transients at TRS.")
        for dev,pin,rail in ((gate,16,"3V3"),(buf,8,"3V3"),(amp,2,"AVP5"),(amp,4,"AVN5")):
            s.c("100n",rail,owner=dev)
            b.passives[-1]["fields"]["Placement pin"] = f"{dev}.{pin}"
        for name,rail,owner in (("HP_SEL","GND",gate),("HP_ARM","GND",buf),("HP_N","3V3",buf),
                                ("LINE_T","GND",buf),("HP_EN","GND",amp)):
            s.r("10K",f+name,rail,owner)
        for side,tip in (("A","TIP"),("B","RING")):
            ear=f+"EAR_"+side
            for from_net,to_net in ((f+"DRIVE_P",ear+"P"),(ear+"P","GND"),
                                    (f+"DRIVE_N",ear+"N"),(ear+"N",ear)):
                s.r("10K",from_net,to_net,amp)
            s.r("2R2",ear,f+tip,amp)


def bypass(b, s):
    """Append selector capacitors without renumbering the driver and cue circuits."""
    for i in range(1,13):
        f, sw = f"F{i:02}_", f"U{303+10*i}"
        for pin,rail,value in ((2,f+"VP","100n"),(4,f+"VN","100n"),(13,"3V3","1u")):
            s.c(value,rail,owner=sw)
            b.passives[-1]["fields"]["Placement pin"] = f"{sw}.{pin}"
