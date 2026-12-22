# BETTY USB front board · C2

[Open the circuit](handoff/BETTY-USB.pdf) · [Enlarged left and right views](port-details.pdf) · [Coordinates](locations.csv) · [Pin evidence](../../ASMEDIA-COMPARISON.md)

Viewed from the operator, J5 is on the left at case X 202 mm. J1 is on the right at X 223.5 mm. Both axes are 33.18 mm above the enclosure datum. The 38 × 26 mm board has two 2.3 mm bracket holes. The four-layer JLC04161H-7628 stack describes a placement study. Routing, impedance and the layer count for a populated bridge remain open.

| Connection | Contact assignment | What to verify |
| --- | --- | --- |
| J1 to J4 and W13 | J4.1 VBUS, J4.2 GND to MAIN J113 | Check source and sink protection, current, temperature and wire restraint. J5 has no link to W13. |
| J1 to J2 and W08 | J2.29 and .28 carry D− and D+. J2.26 and .25 carry CC1 and CC2. | Follow MAIN J108.2, .3 to CORE U2 and .5, .6 to MAIN U5. Verify protection and data integrity. |
| J2 to MAIN J108 | On a straight, same-face ribbon the contact numbers sum to 31. Both sockets sit underneath. J2.23 is CHASSIS. The SH pad and 18 returns use GND. | Verify the contact face, drain, impedance and bend with the actual FFC. The netlists and pad positions alone do not qualify a cable. |
| U1 lane 0 study | J2.21/.20 from FPGA TX, .18/.17 toward FPGA RX, .15/.14 proposed reference toward CORE and .12 reset | Keep CORE U95 out. R600 holds the reset request low. Confirm U93 levels, clock direction and the AC-only supply. |

**Assembly hold.** J5, C1, C2 and U1 are marked DNP. U1 shows only seven community-model contacts and has no lands. The box represents a 10 mm body with 0.35 mm margin per side. Space for the full circuit remains unverified. The four J5 VBUS pads form an isolated island. CC, data and sideband pins are open pending a documented bridge, boot image or strap plan, port protection and a reliable tunnel-ready report. Keep native audio disabled.

The Molex 105450-0101 STEP is a clearance envelope. The KiCad land pattern has 0.1955 mm between B1/B12 and the shell. [The local design rule](BETTY-USB.kicad_dru) specifies 0.19 mm only for these two internal gaps. Confirm fabrication clearance, panel recess and mating reach against the [supplier drawing](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/105/105450/1054500101_sd.pdf#page=2). The component rating alone cannot establish a working Thunderbolt port.

TraceForge verified 94 schematic terminals, zero wire crossings and zero printed conflicts. The automatic review warns about enlargement coverage. Use the two additional vector views linked above. KiCad checks find zero ERC errors or warnings and zero placement or schematic parity violations. The 55 unconnected items require routing.
