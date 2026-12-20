# SPDX-License-Identifier: MIT
"""One PGA chain per row, two protected contact pairs per FLEX."""


def audio(b, ic, ti, section, s, channels=12):
    r, c = s.r, s.c
    opa = ti("OPA1652AIDR", "opa1652", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
    gate = ti("SN74LVC125APWR", "sn74lvc125a", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm")

    def amplifier(ref, title, mid, inputs, outputs):
        dev = ic(
            ref,
            title,
            opa,
            "OA NA PA VM PB NB OB VP",
            [outputs[0], inputs[0], mid, "AVN5", mid, inputs[1], outputs[1], "AVP5"],
            layout={"route_max_mm": 230},
        )
        dev["pins"] = [
            dict(
                number=i,
                name=label,
                net=net,
                **(
                    dict(type="power_in", role="input", side="Left")
                    if label in ("VM", "VP")
                    else dict(type=t, side="Right")
                ),
            )
            for i, label, net, t in dev["pins"]
        ]
        for rail in ("AVP5", "AVN5"):
            c("100n", rail, owner=ref)

    def switches(ref, title, src1, src2, dst1, dst2, sel1, sel2, fault):
        ic(
            ref,
            title,
            ti("TMUX7412FRRPR", "tmux7412f"),
            "S1 VSS GND S4 D4 SEL4 SEL3 D3 S3 FF VDD S2 D2 SEL2 SEL1 D1 EP",
            [
                src1 + "_P",
                "AVN5",
                "GND",
                src2 + "_N",
                dst2 + "_N",
                sel2,
                sel2,
                dst2 + "_P",
                src2 + "_P",
                fault,
                "AVP5",
                src1 + "_N",
                dst1 + "_N",
                sel1,
                sel1,
                dst1 + "_P",
                "GND",
            ],
        )
        for rail in ("AVP5", "AVN5"):
            c("100n", rail, owner=ref)

    for i in range(1, channels + 1):
        f = f"F{i:02}_"
        a = "L" if i <= 6 else "R"
        row = "AFE_" + a + "_"
        fp = "Front_" + a
        mux, mode, gate_ref, pre, amp, drv = ["U" + str(100 + i * 10 + j) for j in range(6)]
        section(fp, mux, mode, gate_ref, pre, amp, drv)
        sel = [f + x for x in ("X", "T", "RX", "TX")]
        request = [n + "_REQ" for n in sel]
        faults = row + "FAULT_N"
        switches(mux, f[:3] + " contacts", f + "ISO", f + "LINE", f + "A", f + "A", sel[0], f + "LINE_T", faults)
        switches(mode, f[:3] + " direction", f + "A", f + "A", f + "MIC", f + "DRIVE", *sel[2:], faults)
        oe = "AFE_DISABLE"
        ic(
            gate_ref,
            f[:3] + " veto",
            gate,
            "OE1 A1 Y1 OE2 A2 Y2 GND Y3 A3 OE3 Y4 A4 OE4 VCC",
            [
                oe,
                request[0],
                sel[0],
                oe,
                request[1],
                sel[1],
                "GND",
                sel[2],
                request[2],
                oe,
                sel[3],
                request[3],
                oe,
                "3V3",
            ],
        )
        for n in sel:
            r("10K", n, "GND", gate_ref)
        c("100n", "3V3", owner=gate_ref)
        chainin = "AFE_MOSI" if i in (1, 7) else f"F{i - 1:02}_SDO"
        chainout = row + "MISO" if i in (6, 12) else f + "SDO"
        b.stock(
            pre,
            f[:3] + " gain",
            "PGA2500",
            request
            + [
                None,
                "GND",
                "GND",
                "GND",
                "3V3",
                chainin,
                row + "CS_N",
                "AFE_SCK",
                chainout,
                f + "VDN",
                "AVN5",
                f + "PRE_N",
                f + "PRE_P",
                "AVP5",
                "AVP5",
                "AVN5",
                f + "CS22",
                f + "CS21",
                f + "CS12",
                f + "CS11",
                "GND",
                f + "MIC_N",
                f + "MIC_P",
                "GND",
            ],
            {"Manufacturer": "Texas Instruments", "MPN": "PGA2500IDBR"},
        )
        for pair in ("1", "2"):
            c("1u", f + "CS" + pair + "1", f + "CS" + pair + "2", pre)
        r("10R", "AVN5", f + "VDN", pre)
        for rail in ("AVP5", "AVN5", f + "VDN"):
            c("100n", rail, owner=pre)
        for rail in ("AVP5", "AVN5"):
            c("4.7u", rail, owner=pre)
        bias = f"ADC{(i - 1) // 8}_MID{1 + ((i - 1) % 8) // 4}"
        amplifier(amp, f[:3] + " ADC filter", bias, [f + "FB_P", f + "FB_N"], [f + "BUF_P", f + "BUF_N"])
        for sign, inv in (("P", "N"), ("N", "P")):
            ac, fb, out, port = (
                f + "AC_" + sign,
                f + "FB_" + sign,
                f + "BUF_" + sign,
                "IN" + str(i) + "_" + sign,
            )
            s.coupling(ac, f + "PRE_" + inv, amp)
            r("1K2", ac, fb, amp)
            r("300R", fb, port, amp)
            c("680p", fb, out, amp)
            r("10R", out, port, amp)
        c("15n", "IN" + str(i) + "_P", "IN" + str(i) + "_N", amp)
        drive(drv, "OUT" + str(i), f + "DRIVE", f"DAC{(i - 1) // 8}_MID", amplifier, s)
    # Buffered monitor tap ahead of the independent line mute.
    for j, side in enumerate(("L", "R")):
        ref = "U" + str(240 + j)
        section("Headphones", ref)
        drive(ref, "MIX_" + side, "MON_" + side, "DAC1_MID", amplifier, s)
    section("Headphones", "U242", "U243")
    switches(
        "U242",
        "Main output mute",
        "MAIN_L",
        "MAIN_R",
        "MON_L",
        "MON_R",
        "HP_ENABLE",
        "HP_ENABLE",
        "LINE_FAULT_N",
    )
    r("1K", "LINE_FAULT_N", "3V3", "U242")
    hp = ic(
        "U243",
        "Stereo headphones",
        ti("OPA1622IDRCR", "opa1622", "Package_SON:Texas_DRC0010J"),
        "PA VP GND VM PB NB OB EN OA NA EP",
        "HP_L_P AVP5 GND AVN5 HP_R_P HP_R_N HP_R HP_ENABLE HP_L HP_L_N AVN5",
        layout={"route_max_mm": 180},
    )
    hp["pins"] = [
        dict(
            number=i,
            name=n,
            net=v,
            **(dict(type="power_in", role="input", side="Left") if v in ("AVP5", "AVN5") else dict(type=t)),
        )
        for i, n, v, t in hp["pins"]
    ]
    for side in "LR":
        port = "HP_" + side
        r("10K", "MON_" + side + "_P", port + "_P")
        r("10K", port + "_P", "GND")
        r("10K", "MON_" + side + "_N", port + "_N")
        r("10K", port + "_N", port, "U243")
    for v in ("AVP5", "AVN5"):
        c("100n", v, owner="U243")
    r("0R", "HP_RETURN", "GND", "J103")
    b.note(
        "U243",
        "Unity differential gain. Verify load, DC, mute, level and dissipation.",
        "OPA1622 pin functions",
        "design",
    )
    b.note(
        "U242",
        "Main and phones share hardware permission. Review independent output mute.",
        "Control plan",
        "design",
    )
    # The LEVEL return and reference remain separate conductors up to MAIN.
    r("0R", "LEVEL_LOW", "GND", "J104")
    r("0R", "3V3_A", "LEVEL_REF", "J104")
    r("1K", "LEVEL_WIPER", "LEVEL_ADC")
    c("100n", "LEVEL_ADC")


def drive(ref, src, dst, mid, amplifier, s):
    amplifier(ref, dst + " / line", mid, [src + "_N", src + "_P"], [dst + "_OP_P", dst + "_OP_N"])
    for sign, inv in (("P", "N"), ("N", "P")):
        op, fb, lp = dst + "_OP_" + sign, src + "_" + inv, dst + "_LP_" + sign
        s.r("1K2", fb, op, ref)
        s.c("620p", fb, op, ref)
        s.r("100R", op, lp, ref)
        s.coupling(lp, dst + "_" + sign, ref)
        s.r("100K", dst + "_" + sign, "GND", ref)
    s.c("47p", src + "_P", src + "_N", ref)
    s.c("1n", dst + "_LP_P", dst + "_LP_N", ref)
