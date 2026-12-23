# BETTY CORE

**C3 schematic, matching the C3 MAIN schematic. The PCB placement predates C3.** [Open the KiCad project](BETTY-CORE.kicad_pro) or [browse the schematic](index.html). CORE carries the FPGA, STM32, their memories, clocks and local supplies. MAIN carries the external interfaces and analogue circuitry. Open the [assembly with CORE selected](../../../mechanical/board-fit.html#CORE) to see where it mounts.

| What to inspect | Open |
| --- | --- |
| All 11 sheets | [KiCad root](BETTY-CORE.kicad_sch) · [Printable PDF](handoff/BETTY-CORE.pdf) · [Detail views](review/detail-views.pdf) |
| Sheet connections | [Signal map](interfaces.svg) · [KiCad XML](netlist.xml) · [Contact list](handoff/terminals.csv) |
| Editable circuit input | [Authoring input](../../source/BETTY-CORE.json) · [TraceForge snapshot](source.json) |
| Part selection and placement | [BOM](handoff/bom.csv) · [Notes](handoff/notes.md) · [Bypass assignments](handoff/placement.json) |
| PCB study | [KiCad board](BETTY-CORE.kicad_pcb) · [Footprint origins](locations.csv) · [STEP sources and digests](../3dmodels/index.json) |
| Processor pins | [All 709 package balls](../../controller/balls.csv) |
| Connection to MAIN | [600 contact assignments](../../controller/contacts.csv) and [mating orientation](../../controller/README.md#contact-orientation) |
| Paired views of every row | [MAIN and CORE contact guide](../../controller/contact-guide.pdf) |
| Parts moving from MAIN | [Component assignments and bypass owners](../../controller/ownership.csv) |
| Board outline and supports | [Board sizes](../../../mechanical/tables/board-sizes.csv) and [mounting centres](../../../mechanical/tables/board-mounts.csv) |

The module measures 72 × 54 mm. J401 and J402 face down and mate with MAIN J301 and J302. Each carries 300 contacts. Check the A1 corners before aligning the boards. The nominal gap between facing laminates is 8 mm.

## C3 signal paths

The KiCad export has 140 components, 1,839 terminals and 474 connected nets. The [ERC report](handoff/erc.json) lists eight warnings and zero errors. All 116 FPGA I/O assignments match the current USB-only synthesis pin report (run 03). This checks the pad map only. Clock timing and physical integration require separate validation.

* **HOST** runs from the right USB-C socket through W08. J108.2 and J108.3 feed MAIN J301.A48 and A49. These mate with J401.A48 and A49 to reach STM32 U2.B9 and A9 respectively. CC and power stay on the carrier and front panel.
* **COMPUTER** uses the proposed FX3 on MAIN. The 16-bit GPIF II bus crosses J302 to J402 along with the clock and four control lines. Follow [each FX3 ball to its FPGA pad](../../../fpga/contracts/fx3.csv). U1.K4 receives the 50.4 MHz clock at J402.E5.
* **NETWORK** carries mixer control and audio. Follow the PHY on MAIN to the FPGA through the [contact list](../../controller/contacts.csv). The front PHY has separate management signals. The rear links remain in reset in the current FPGA build.

The C3 source assigns 108 ordinary signals including the two proposed FX3 supervisor lines, 21 GPIF signals, 32 supply contacts and 158 returns. Keep the 163 FPGA and 90 MCU spare GPIO positions open on MAIN. The remaining 28 sites are reserved on both boards. The [comparison against MAIN](../../controller/contact-guide.pdf) shows all 600 contacts matching.

## Placement study

The 72 × 54 mm board uses four 2.7 mm mounting holes. The coordinate origin in [locations.csv](locations.csv) is the rear left corner viewed from above. X increases to the right and Y towards the front panel. J401 and J402 sit on the underside at (36, 31.75) and (36, 11.75) mm. Their registration holes are asymmetric. Both board footprints use a back-side flip and 180° rotation. The front row A1 contact is at (67.115, 34.925) mm.

The [archived JLC10161H-2116 drawing](https://github.com/electrodyssey/NASR-M/blob/main/stackup/JLC10161H-2116/stack-JLC10161H-2116.jpg) is the basis for the ten-layer candidate. The board uses 35 µm outer and 15.2 µm inner copper. Dielectric thicknesses from front to back in mm are 0.1194, 0.2000, 0.1118, 0.2000, 0.1118, 0.2000, 0.1118, 0.2000 and 0.1194. The copper and dielectric total 1.5658 mm against the nominal 1.6 mm mechanical target. Reconfirm the process, return planes, impedance and via geometry with the [fabricator](https://jlcpcb.com/pcb-impedance-calculator) before routing.

This study places 78 of 161 electrical parts plus the four holes. All 78 have local STEP links. The connector envelopes divide the 8 mm gap for display. They omit the internal mating details. The FPGA, STM32, HyperRAM, flash, service headers and both arrays are positioned. U62, U88, Y1 and 80 other parts still need placement. The saved board has zero geometric DRC violations and 499 unconnected items. There are no tracks or pours. Check the final bypass distance to each named ball after escape planning.

## Review status

The [source checker](../../../scripts/hardware/controller/netlist.py) covers 140 parts, 1,839 terminals and all 600 array assignments. Confirm a new export with the [CORE audit](../../controller/README.md) before using it.

The [Winbond W25Q512JV drawing](https://atta.szlcsc.com/upload/public/pdf/source/20220120/47E6721C383E27B87B7B8E57C5CB9673.pdf#page=89) gives U88 a nominal 3.4 × 4.3 mm exposed pad. The local footprint connects it to ground. Keep exposed vias clear of that pad. The proposed 1.0 × 0.50 mm peripheral lands and four 1.25 × 1.60 mm paste windows need assembly review.

The [STM32 measurements](../3dmodels/stm32.csv) cover 30 capacitors, including three shared VCAP parts. In each case pad 1 is closer to its assigned ball than the return pad. Recheck the actual loop length and escape geometry during routing.

**Hold fabrication.** The [MAIN carrier](../MAIN/README.md) schematic matches all 600 CORE contacts, but both PCB files predate C3. Geometric alignment does not establish electrical continuity.
