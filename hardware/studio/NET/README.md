# BETTY NET · C2

[Single A4 circuit](handoff/BETTY-NET.pdf) · [Coordinates](locations.csv) · [Neutrik drawing 20003659](../../../mechanical/vendor/NE8FBH-M-GB.pdf)

J1 is the front NETWORK port for the PC or control LAN. LINK A and B stay on MAIN. The [NE8FBH-M-Gb](https://www.neutrik.com/en/product/ne8fbh-m-gb) contains the Ethernet magnetics. **Do not use PoE.** W05 carries the four pairs to MAIN J105 and U20. Keep each pair together in the harness, including the split contact numbers for pair B.

| Pair | J1 | J2 and MAIN J105 |
| --- | --- | --- |
| A | 1 / 2 | 1 / 2 |
| B | 3 / 6 | 3 / 6 |
| C | 4 / 5 | 4 / 5 |
| D | 7 / 8 | 7 / 8 |
| Panel contact G | SH | 9 |

The shield pin represents physical contact G. NET_G ends at the isolated label on MAIN J105.9. Confirm panel continuity, shield termination, PHY bias and the complete link before release.

The 27.5 × 32.25 mm board uses the JLC04161H-7628 four-layer study. Origin at rear left, with the front edge at the panel datum. J1 is turned 180° at (13.5, 32.25) mm for case X 207.25 and Y 57.5. Both Ø1.55 mm locating holes are fully supported with 3.0 mm minimum edge-to-hole clearance. The diagonal flange screws fasten to the panel. J2.1 is at (7.5, 4.05) mm and W05 pulls up. Verify service access before closing the case.

TraceForge checked 18 terminals. The drawing has nine direct wires, no crossings and no printed conflicts. KiCad reports zero placement and schematic parity violations. Nine unrouted items remain.
