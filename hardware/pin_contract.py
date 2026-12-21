# SPDX-License-Identifier: MIT
"""Physical connector and staging assignments for schematic verification."""

PADS = {
    "F14":"STORE_CS_N", "J14":"STORE_CLK", "H15":"STORE_IO0",
    "G13":"STORE_IO1", "K14":"STORE_IO2", "K15":"STORE_IO3",
    "B11":"LOAD_TCK", "E10":"LOAD_TMS", "C6":"LOAD_TDI",
    "P7":"LOAD_TDO", "R7":"LOAD_OE_N",
}

# W08 is a point-to-point shielded tail. Keep D-/D+, CC and shell on the
# original numbers. Contacts 20..30 are returns, never a parallel VBUS path.
W08 = ("GND USB_DM USB_DP GND CC1 CC2 GND CHASSIS GND "
       "HOST_TX_P HOST_TX_N GND PCIE_RX_P PCIE_RX_N GND "
       "HOST_REF_P HOST_REF_N GND HOST_RESET_N").split() + ["GND"]*11

# Desired interface roles. Hold ten contacts open until a qualified
# front end implements protection, coupling and oriented sideband switching.
CONTACT = {"A2":"TX1_P","A3":"TX1_N","A10":"RX2_N","A11":"RX2_P","A8":"SBU1",
           "B2":"TX2_P","B3":"TX2_N","B10":"RX1_N","B11":"RX1_P","B8":"SBU2"}
# Interface roles only. EIO303 U17D and Griffin Creek B0 sheet 5 agree
# on these ball IDs. Do not infer B1 electrical connectivity.
SIGNALS = {
    "A11":"TX1_P", "B11":"TX1_N", "B9":"TX2_P", "A9":"TX2_N",
    "A13":"RX1_P", "B13":"RX1_N", "B7":"RX2_P", "A7":"RX2_N",
    "G1":"SBU1", "G2":"SBU2",
    "H23":"HOST_TX_P", "H22":"HOST_TX_N", "K23":"ROUTER_TX_P", "K22":"ROUTER_TX_N",
    "F22":"HOST_REF_P","F23":"HOST_REF_N",
}

# J1 and U1 alignment on the drawing is a review aid, never a direct link.
OPEN_INTERFACE = {
    contact: next(ball for ball, role in SIGNALS.items() if role == function)
    for contact, function in CONTACT.items()
}
