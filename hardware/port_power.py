# SPDX-License-Identifier: MIT
"""Design study only. Source and sink links remain on assembly hold."""


def populate(b, ic, ti, facts, section, s):
    section("Control", "U85")
    ic("U85","PD boot memory / 0x50",facts("Microchip","24LC512-I/SN",
       "https://www.microchip.com/en-us/product/24LC512","Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
       Package="SOIC-8",Capacity="512 kbit"),
       "A0 A1 A2 VSS SDA SCL WP VCC",
       "GND GND GND GND PD_BOOT_SDA PD_BOOT_SCL PD_LDO33 PD_LDO33")
    s.c("100n","PD_LDO33",owner="U85")  # C683
    for net in ("PD_BOOT_SDA","PD_BOOT_SCL"):
        s.r("2K2",net,"PD_LDO33","U85")   # R560 and R561
    b.note("U85","Program off board before fitting. WP high. Dedicated I2Cc only.","U5 boot","design")

    section("PortPower","U86","D13","D14")
    for ref,source in (("D13","AC_24V"),("D14","PD_SINK")):
        item=facts("Diodes Incorporated","B560C-13-F",
                   "https://www.diodes.com/part/view/B560C","Diode_SMD:D_SMC",
                   Package="SMC",Voltage="60V",Current="5A")
        if ref=="D14":
            item["Assembly"]="HOLD / do not fit"
        ic(ref,"DC steering / "+source,item,"K A",["24V_IN",source])
    b.note("D13","W09 supplies the mixer through D13. Test voltage and heat under load.","DC review","design")
    b.note("D14","Do not fit until UVLO, reverse leakage and the W08 harness are qualified.","DC review","design")
    ic("U86","Dedicated 5 V from W09",facts("TRACO Power","TSR 3-24150",
       "https://www.tracopower.com/products/tsr3.pdf","BETTY:TSR3_Upright",Package="SIP-5",Voltage="5V",Current="3A",
       Assembly="HOLD / do not fit"),"ON VIN GND VOUT TRIM","- AC_24V GND PD_5V -")
    b.note("U86","Do not fit. Check trim, temperature, PP5V limits and available AC power.","DC review","design")
    s.c("10u50","AC_24V",owner="U86") # C684
    for value in ("47u","47u","47u","1u"):
        s.c(value,"PD_5V",owner="U86")
    s.count["C"]+=1
    s.line("C"+str(s.count["C"]),"CP","68u","PD_SINK","GND","D14",facts(
        "Panasonic","EEU-FR1V680","https://industrial.panasonic.com/ww/products/pt/aluminum-cap-lead/series/132806",
        "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm",Tolerance="20%",Voltage="35V",Dielectric="Aluminium electrolytic"))
    s.c("10u50","PD_SINK",owner="D14")

    # U82 P14 is input only. R292 is the existing 10k pulldown.
    s.r("68K","AC_24V","AC_SENSE","U82")  # R562

    section("MicCutoff","U87")
    ic("U87","Isolated microphone bus / overvoltage cut-off",
       ti("TPS26601PWPR","tps2660","Package_SO:HTSSOP-16-1EP_4.4x5mm_P0.65mm_EP3.4x5mm"),
       "IN IN UVLO NC OVP MODE SHDN RTN GND IMON ILIM DVDT NC FLT OUT OUT EP",
       "PH_REG PH_REG PH_RTN - PH_OV - PH_ON PH_RTN CHASSIS - PH_LIMIT PH_SLEW - - P48 P48 PH_RTN")
    for value,a,z in (("392K","PH_REG","PH_OV"),("10K","PH_OV","PH_RTN"),
                      ("100K","PH_REG","PH_ON"),("10K","PH_ON","PH_RTN"),
                      ("60K4","PH_LIMIT","PH_RTN")):
        s.count["R"]+=1
        s.line("R"+str(s.count["R"]),"R",value,a,z,"U87",facts(
            "Yageo","RT0805BRD07"+value+"L","https://www.yageogroup.com/content/datasheet/yu/RT.pdf",
            "Resistor_SMD:R_0805_2012Metric",Tolerance="0.1%", Power="0.125W",Voltage="150V"))
    s.c("10n","PH_SLEW","PH_RTN","U87")
    s.count["C"]+=1
    s.line("C"+str(s.count["C"]),"C","100n","P48","CHASSIS","U87",facts(
        "Yageo","CC0805KRX7R0BB104","https://yageogroup.com/download/specsheet/CC0805KRX7R0BB104",
        "Capacitor_SMD:C_0805_2012Metric",Tolerance="10%",Voltage="100V",Dielectric="X7R"))
    b.note("U87","47.84 V nominal trip. Check worst-case surge at each jack. Keep RTN isolated from CHASSIS.",
           "TPS2660 family","design")
