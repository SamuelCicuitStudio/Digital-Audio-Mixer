# SPDX-License-Identifier: MIT
"""Local staging for the three targets and a volatile FPGA load path."""
PADS = {
    "F14":"STORE_CS_N", "J14":"STORE_CLK", "H15":"STORE_IO0",
    "G13":"STORE_IO1", "K14":"STORE_IO2", "K15":"STORE_IO3",
    "B11":"LOAD_TCK", "E10":"LOAD_TMS", "C6":"LOAD_TDI",
    "P7":"LOAD_TDO", "R7":"LOAD_OE_N",
}


def populate(b,ic,ti,facts,section,s):
    section("Updates","U88","U89")
    ic("U88","Local staging / 64 MiB",facts(
        "Winbond","W25Q512JVEIQ",
        "https://www.mouser.com/datasheet/2/949/Winbond_W25Q512JV_Datasheet-3240039.pdf",
        "Package_DFN_QFN:WDFN-8-1EP_8x6mm_P1.27mm_EP6x4.8mm",
        Package="WSON8",Capacity="512 Mbit",Voltage="3.3V"),
        "CS_N IO1 IO2 GND IO0 CLK IO3 VCC EP",
        "STORE_CS_N STORE_IO1 STORE_IO2 GND STORE_IO0 STORE_CLK STORE_IO3 3V3 GND")
    b.note("U88","XSPI2. Use four-byte addresses. Protect running slot and recovery metadata.",
           "Offline update contract","design")
    # A endpoints face U2 at 3.3 V. B endpoints face the 1.8 V TAP.
    ic("U89","FPGA load / disabled at reset",ti("SN74AXC4T774PWR","sn74axc4t774",
        "Package_SO:TSSOP-16_4.4x5mm_P0.65mm"),
        "DIR1 DIR2 A1 A2 A3 A4 DIR3 DIR4 OE_N GND B4 B3 B2 B1 VCCB VCCA",
        "3V3 3V3 LOAD_TCK LOAD_TMS LOAD_TDI LOAD_TDO 3V3 GND LOAD_OE_N GND CFG_TDO CFG_TDI CFG_TMS CFG_TCK 1V8 3V3")
    b.note("U89","Never enable with an external J201 probe. Keep the U4 factory image unchanged.",
           "Offline update contract","design")
    s.c("100n","3V3",owner="U88")
    s.c("1u","3V3",owner="U88")
    s.c("100n","3V3",owner="U89")
    s.c("100n","1V8",owner="U89")
    for ref,net in (("U88","STORE_CS_N"),("U88","STORE_IO2"),("U88","STORE_IO3"),("U89","LOAD_OE_N")):
        s.r("10K",net,"3V3",ref)
