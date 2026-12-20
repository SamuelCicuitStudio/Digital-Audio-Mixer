# SPDX-License-Identifier: MIT
"""Design review only. P48 injection is upstream of the XLR selectors."""


def populate_phantom(b, ic, ti, facts, section, s):
    def custom(kind, val, a, z, owner, fields):
        prefix = kind[0]
        s.count[prefix] += 1
        s.line(prefix + str(s.count[prefix]), kind, val, a, z, owner, fields.copy())

    def note(ref, text):
        b.note(ref, text, "P48 review", "design")

    section("Phantom", "U80", "U81", "U82")
    ic("U80", "Isolated conversion", facts(
        "TRACO Power", "THN 15-2425WI",
        "https://www.tracopower.com/sites/default/files/products/datasheets/thn15wi_datasheet.pdf",
        "BETTY:THN15WI", Package="1 x 1 inch", Voltage="9-36 V to +/-24 V",
        Current="315 mA series", Assembly="Study / phantom disabled"),
        "VIN RTN PLUS COM MINUS REM", "24V_IN GND PH_RAW - CHASSIS -")
    note("U80", "Series output. Leave midpoint and remote open. XLR pin 1 returns via CHASSIS.")
    s.c("10u50", "24V_IN", owner="U80")
    ic("U81", "P48 trim", facts(
        "Analog Devices", "LT3012EFE#PBF",
        "https://www.analog.com/media/en/technical-documentation/data-sheets/lt3012.pdf",
        "Package_SO:TSSOP-16-1EP_4.4x5mm_P0.65mm", Package="FE-16"),
        "GND NC OUT OUT ADJ GND NC GND GND NC SHDN NC IN IN NC GND EP",
        "CHASSIS - PH_REG PH_REG PH_FB CHASSIS - CHASSIS CHASSIS - PH_RAW - PH_RAW PH_RAW - CHASSIS CHASSIS")
    note("U81", "45.88 V target. Verify dropout, faults and peaks below 50 V before release.")
    for rail in ("PH_RAW","PH_REG"):
        custom("CP","10u",rail,"CHASSIS","U81",facts(
            "Panasonic","EEU-FC2A100","https://industrial.panasonic.com/ww/products/pt/aluminum-cap-lead/series/119477",
            "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", Tolerance="20%", Voltage="100V",
            Dielectric="Aluminium electrolytic"))
    for value, start, end in (("36K","PH_REG","PH_FB"),("1K","PH_FB","CHASSIS")):
        custom("R",value,start,end,"U81",facts(
            "Yageo","RT0805BRD07"+value+"L","https://www.yageogroup.com/content/datasheet/yu/RT.pdf",
            "Resistor_SMD:R_0805_2012Metric",Tolerance="0.1%", Power="0.125W",Voltage="150V"))
    ic("U82","Requests / I2C 20h",ti("TCA9535PWR","tca9535","Package_SO:TSSOP-24_4.4x7.8mm_P0.65mm"),
       "INT_N A1 A2 P00 P01 P02 P03 P04 P05 P06 P07 GND P10 P11 P12 P13 P14 P15 P16 P17 A0 SCL SDA VCC",
       ["-", "GND", "GND"] + [f"P48_REQ{i:02}" for i in range(1,9)] + ["GND"] +
       [f"P48_REQ{i:02}" for i in range(9,13)] + ["AC_SENSE","LINE_REQ","HP_REQ","PH_SP3"] +
       ["GND","PD_SCL","PD_SDA","3V3"])
    s.c("100n","3V3",owner="U82")
    for net in ("AC_SENSE","LINE_REQ","HP_REQ","PH_SP3"):
        s.r("10K",net,"GND","U82")
    note("U82","P14 input only. Clear requests before enabling ports. Re-arm only for a confirmed mic.")

    feed = facts("Yageo","MFP50SBBE52-6K81","https://www.digikey.com/en/products/detail/yageo/MFP50SBBE52-6K81/9127652",
                 "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal",
                 Tolerance="0.1%", Power="0.5W", Voltage="350V")
    bleed = facts("Yageo","RC1206FR-0722KL","https://www.yageogroup.com/content/datasheet/yu/RC_L.pdf",
                  "Resistor_SMD:R_1206_3216Metric",Tolerance="1%",Power="0.25W",Voltage="200V")
    block = facts("Nichicon","UVP1J470MPD","https://www.nichicon.co.jp/english/products/pdfs/e-uvp.pdf",
                  "Capacitor_THT:C_Radial_D10.0mm_H16.0mm_P5.00mm",
                  Voltage="63V", Tolerance="20%", Dielectric="Bipolar Al")
    for i in range(1,13):
        f = f"F{i:02}_"
        decoder, relay = (f"U{100+10*i+j}" for j in (6,7))
        section(f"Feed{i:02}", decoder, relay)
        request = f"P48_REQ{i:02}"
        ic(decoder, f"F{i:02} / receive permit",
           ti("SN74LVC138APWR","sn74lvc138a","Package_SO:TSSOP-16_4.4x5mm_P0.65mm"),
           "A0 A1 A2 G0_N G1_N G2 Y7 GND Y6 Y5 Y4 Y3 Y2 Y1 Y0 VCC",
           [f+"X",f+"RX","AFE_DISABLE",f+"T",f+"TX",request,"-","GND",
            "-","-","-",f+"P48_N","-","-","-","3V3"])
        s.c("100n","3V3",owner=decoder)
        s.r("10K",request,"GND",decoder)
        note(decoder, "Y3 sinks only for XLR RX with request, TRS and TX low, veto clear.")
        ic(relay, f"F{i:02} / XLR only",facts(
            "Panasonic", "AQY210S", "https://industry.panasonic.com/global/en/products/control/relay/photomos/number/aqy210s",
            "BETTY:AQY210S", Package="SOP-4", Voltage="350V"),
            "A K OUT OUT", [f+"P48_LED",f+"P48_N",f+"P48_FEED","P48"])
        note(relay, "Match both feed legs. Mute and verify discharge before changing direction.")
        s.r("300R","3V3",f+"P48_LED",relay)
        custom("R","22K",f+"P48_FEED","CHASSIS",relay,bleed)
        for leg in "PN":
            raw, low = f+"XLR_"+leg, f+"ISO_"+leg
            custom("R","6K81",f+"P48_FEED",raw,relay,feed)
            custom("C","47u",raw,low,relay,block)
            s.r("10K",low,"GND",relay)
