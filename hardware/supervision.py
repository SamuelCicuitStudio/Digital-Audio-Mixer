# SPDX-License-Identifier: MIT
"""Boot, interlock, serial control and clock tree. Prototype logic only."""

tssop = "Package_SO:TSSOP-{}_4.4x5mm_P0.65mm"


def control(b, ic, ti, facts, section, s):
    r, c = s.r, s.c

    def bypass(ref, rail="3V3"):
        c("100n", rail, owner=ref)

    def logic(ref, title, device, names, nets, v="3V3"):
        ic(
            ref,
            title,
            ti("SN74" + device + "PWR", "sn74" + device.lower(), tssop.format(len(names.split()))),
            names,
            nets,
        )
        bypass(ref, v)

    def adder(ref, title, nets):
        logic(ref, title, "LVC08A", "A1 B1 Y1 A2 B2 Y2 GND Y3 A3 B3 Y4 A4 B4 VCC", nets, "1V8")

    # Fixed-direction channels, with A facing the 3.3 V domain.
    def axc(ref, title, left, right, d="AAAA"):
        dirs = ["3V3" if k == "A" else "GND" for k in d]
        logic(
            ref,
            title,
            "AXC4T774",
            "DIR1 DIR2 A1 A2 A3 A4 DIR3 DIR4 OE_N GND B4 B3 B2 B1 VCCB VCCA",
            dirs[:2] + left.split() + dirs[2:] + ["GND", "GND"] + right.split()[::-1] + ["1V8", "3V3"],
        )
        bypass(ref, "1V8")

    def service(ref, title, nets):
        count = len(nets.split())
        code = f"TSW-1{count:02}-07-G-S"
        b.stock(
            ref,
            title,
            f"Conn_01x{count:02}",
            nets.split(),
            facts(
                "Samtec",
                code,
                "https://suddendocs.samtec.com/prints/tsw-1xx-xx-x-x-xx-xxx-xx-xxx-mkt.pdf",
                f"Connector_PinHeader_2.54mm:PinHeader_1x{count:02}_P2.54mm_Vertical",
            ),
        )

    section("Boot", "U4", "J201", "J202")
    service("J201", "JTAG", "1V8 CFG_TCK GND CFG_TMS CFG_TDI CFG_TDO CFG_PROGRAM_B CFG_DONE")
    service("J202", "SWD", "3V3 SWDIO GND SWCLK MCU_NRST GND")
    ic(
        "U4",
        "FPGA configuration",
        facts(
            "Winbond",
            "W25Q128JWSIQ",
            "https://s3.amazonaws.com/snapeda/datasheet/W25Q128JWSIQ_Winbond.pdf",
            "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm",
        ),
        "CS_N IO1 IO2 GND IO0 SCK IO3 VCC",
        "CFG_CS_N CFG_DQ1 CFG_DQ2 GND CFG_DQ0 CFG_CCLK CFG_DQ3 1V8",
    )
    for n in ("CFG_CS_N", "CFG_DQ2", "CFG_DQ3"):
        r("4K7", n, "1V8", "U4")
    bypass("U4", "1V8")
    for n in ("PUDC_B", "CFG_INIT_B", "CFG_PROGRAM_B", "CFG_DONE"):
        r("1K" if n in ("PUDC_B", "CFG_DONE") else "4K7", n, "1V8")
    b.note("U4", "Master SPI x1 at start. PUDC_B pulled to VCCO_14 by 1K.", "AMD UG475 p22 / UG470", "design")
    # The row readback buffers are separately enabled, never assert both selects.
    section("Inhibit", "U70", "U71", "U72", "U73", "U74", "U75", "U76", "J203")
    service(
        "J203",
        "Monitor and thermal input",
        "1V8 THERM_TRIP_N GND SYNC_IN CORE_ALIVE DIAG_FAULT DIAG_OWNER DIAG_READY DIAG_DEADLINE LINE_FAULT_N",
    )
    adder(
        "U70",
        "Rail checks",
        "OK_1V0 OK_1V8 RAIL_A OK_3V3 OK_3V3_A RAIL_B GND RAIL_C OK_1V0_PHY OK_2V5 RAIL_D RAIL_A RAIL_B 1V8",
    )
    adder(
        "U71",
        "Permission chain",
        "RAIL_C RAIL_D POWER_GOOD POWER_GOOD WATCHDOG_OK BROWNOUT_N GND AFE_FAULT_N FAULT_L_N FAULT_R_N FRONT_OK THERM_TRIP_N AFE_FAULT_N 1V8",
    )
    adder(
        "U72",
        "Permit and reset",
        "BROWNOUT_N CLOCK_LOCK SYSTEM_OK SYSTEM_OK FRONT_OK PATH_OK GND AUDIO_PERMIT PATH_OK CTRL_READY CODEC_RST_N SYSTEM_OK SYSTEM_OK 1V8",
    )
    logic(
        "U73",
        "Mute polarities",
        "LVC04A",
        "A1 Y1 A2 Y2 A3 Y3 GND Y4 A4 Y5 A5 Y6 A6 VCC",
        "SYSTEM_OK RESET AUDIO_PERMIT HW_MUTE GND - GND - GND - GND - GND 1V8",
        "1V8",
    )
    axc(
        "U74",
        "Hardware veto",
        "AFE_L_FAULT_N AFE_R_FAULT_N WATCHDOG_3V3 AFE_DISABLE",
        "FAULT_L_N FAULT_R_N WATCHDOG_OK HW_MUTE",
        "AAAB",
    )
    ic(
        "U75",
        "Host watchdog",
        ti("TPS3823-33DBVR", "tps3823", "Package_TO_SOT_SMD:SOT-23-5"),
        "RESET_N GND MR_N WDI VDD",
        "WATCHDOG_3V3 GND MCU_NRST MCU_WDI 3V3",
    )
    bypass("U75")
    r("10K", "MCU_WDI", "GND", "U75")
    r("10K", "MCU_NRST", "3V3")
    c("100n", "MCU_NRST")
    logic(
        "U76",
        "PGA readback",
        "LVC125A",
        "OE1 A1 Y1 OE2 A2 Y2 GND Y3 A3 OE3 Y4 A4 OE4 VCC",
        "AFE_L_CS_N AFE_L_MISO AFE_MISO AFE_R_CS_N AFE_R_MISO AFE_MISO GND - GND 3V3 - GND 3V3 3V3",
    )
    for n in ("AFE_L_CS_N", "AFE_R_CS_N", "AFE_DISABLE"):
        r("10K", n, "3V3")
    for n in ("AFE_L_FAULT_N", "AFE_R_FAULT_N"):
        r("1K", n, "3V3", "U74")
    for n in ("THERM_TRIP_N", "SYNC_IN", "CTRL_READY"):
        r("10K", n, "GND")
    b.note(
        "U72",
        "No bypass. Check startup, watchdog latch, analog power and mute timing.",
        "Control plan",
        "design",
    )
    b.note("J203", "A disconnected thermal contact must hold the front end off.", "Control plan", "design")
    # Reference and programmable frequency plan. Divider is synchronous.
    section("Timing", "U40", "U41", "U42", "U43", "Y1")

    def oscillator(ref, label, output):
        ic(
            ref,
            label,
            facts(
                "Abracon",
                "ASV-25.000MHZ-EJ-T",
                "https://abracon.com/Oscillators/ASV.pdf",
                "Oscillator:Oscillator_SMD_Abracon_ASV-4Pin_7.0x5.1mm",
            ),
            "OE GND OUT VDD",
            ["3V3", "GND", output, "3V3"],
        )
        bypass(ref)

    oscillator("Y1", "25 MHz reference", "CLK_REF")
    ic(
        "U40",
        "Audio and system clocks",
        ti("LMK03328RHSR", "lmk03328"),
        "STATUS0 STATUS1 CAP_DIG VDD_DIG VDD_IN PRI_P PRI_N REFSEL HW_SW SEC_P SEC_N GPIO0 PDN_N O0P O0N O1N O1P V01 V23 O2P O2N O3N O3P GPIO1 SDA SCL VPLL2 CAP2 LF2 GPIO2 GPIO3 GPIO4 GPIO5 LF1 CAP1 VPLL1 V4 O4N O4P V5 O5N O5P V6 O6N O6P V7 O7N O7P EP",
        "LOCK_3V3 - CAP_DIG 3V3 3V3 CLK_REF - GND GND - - GND 3V3 ADC_BCLK - - USB_BCLK 1V8 1V8 MCLK - - - GND PD_SDA PD_SCL 3V3 PLL2_CAP PLL2_LF GND GND GND GND PLL1_LF PLL1_CAP 3V3 1V8 - CORE_CLK 3V3 - DIV_CLK 3V3 - - 3V3 - - GND",
    )
    for net in ("CAP_DIG", "PLL1_CAP", "PLL2_CAP"):
        c("10u", net, "GND", "U40")
    # Fractional audio PLL and integer system PLL. Confirm alongside programming.
    c("33n", "PLL1_LF", owner="U40")
    c("3.3n", "PLL2_LF", owner="U40")
    b.note(
        "U40",
        "Check loop filters, EEPROM and phase. DIV_CLK must track 256 fs.",
        "LMK03328 section 5",
        "design",
    )
    for ref, carry, output in (("U41", "3V3", "CARRY4"), ("U42", "CARRY4", "FRAME_3V3")):
        logic(
            ref,
            "Frame divider " + ref,
            "LV163A",
            "CLR_N CLK A B C D ENP GND LOAD_N ENT QD QC QB QA RCO VCC",
            [
                "LOCK_3V3",
                "DIV_CLK",
                "GND",
                "GND",
                "GND",
                "GND",
                "3V3",
                "GND",
                "3V3",
                carry,
                "-",
                "-",
                "-",
                "-",
                output,
                "3V3",
            ],
        )
    axc(
        "U43",
        "Frame distribution",
        "FRAME_3V3 FRAME_3V3 LOCK_3V3 OUT_PERMIT",
        "ADC_FS USB_FS CLOCK_LOCK AUDIO_PERMIT",
        "AAAB",
    )
    for j, (name, domain) in enumerate(zip(("NET", "LA", "LB"), ("Network", "Link_A", "Link_B")), 2):
        ref = f"Y{j}"
        section(domain, ref)
        oscillator(ref, name + " XI 25 MHz", name + "_25M")
        r("11K", name + "_BIAS", "GND")
        r("2K2", name + "_MDIO", "1V8")
        r("4K7", name + "_INT_N", "1V8")
    for i in range(10, 16):
        for v in ("1V8", "3V3"):
            bypass("U" + str(i), v)
    # Control is powered locally. Do not assume permission to connect two supplies.
    section("Control", "U5")
    ic(
        "U5",
        "USB-C policy",
        ti("TPS25751DREFR", "tps25751", "BETTY:REF0038A"),
        "LDO33 ADC1 ADC2 LDO15 GPIO0 GPIO1 GPIO2 SDA SCL IRQ GND GND GPIO11 GND DRAIN SDA_C SCL_C IRQ_C GPIO3 PPHV PPHV PPHV VBUS_IN VBUS_IN VBUS_IN GPIO4 GPIO5 CC1 CC2 DRAIN GND VBUS VBUS PP5V PP5V GPIO7 GPIO6 VIN33 EP_GND EP_DRAIN",
        "PD_LDO33 PD_OPT1 PD_OPT2 PD_LDO15 GND GND GND PD_SDA PD_SCL GND GND GND GND GND PD_DRAIN PD_BOOT_SDA PD_BOOT_SCL PD_IRQ_C GND PD_SINK PD_SINK PD_SINK VBUS VBUS VBUS GND GND CC1 CC2 PD_DRAIN GND VBUS VBUS PD_5V PD_5V GND GND 3V3 GND PD_DRAIN",
        layout={"power_entry": False},
    )
    for n in ("PD_IRQ_C", "PD_SDA", "PD_SCL"):
        r("4K7", n, "PD_LDO33" if n=="PD_IRQ_C" else "3V3")
    for n in ("CC1", "CC2"):
        c("1n", n, owner="U5")
    c("10u","3V3",owner="U5")
    b.note(
        "U5",
        "U85 patch required. Verify SafeMode straps, boot and VBUS protection.",
        "TPS25751D table 8-6",
        "design",
    )
    for n in ("SD_CMD", "SD_D0", "SD_D1", "SD_D2", "SD_D3"):
        r("10K", n, "3V3", "U3")
    r("10K", "RADIO_EN", "3V3")
    c("1u", "RADIO_EN")
    bypass("U3")
    c("10u", "3V3", owner="U3")
