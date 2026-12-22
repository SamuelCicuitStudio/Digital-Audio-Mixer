# BETTY CORE

**C2 · [Open the KiCad project](BETTY-CORE.kicad_pro)** or [browse the schematic](index.html). CORE carries the FPGA, STM32, their memories, clocks and local supplies. MAIN carries the external interfaces and analogue circuitry. Open the [assembly with CORE selected](../../../mechanical/board-fit.html#CORE) to see where it mounts.

| What to inspect | Open |
| --- | --- |
| All 12 sheets | [KiCad root](BETTY-CORE.kicad_sch) · [Printable PDF](handoff/BETTY-CORE.pdf) · [Detail views](review/detail-views.pdf) |
| Sheet connections | [Signal map](interfaces.svg) · [KiCad XML](netlist.xml) · [Contact list](handoff/terminals.csv) |
| Editable circuit input | [Authoring input](../../source/BETTY-CORE.json) · [TraceForge snapshot](source.json) |
| Part selection and placement | [BOM](handoff/bom.csv) · [Notes](handoff/notes.md) · [Bypass assignments](handoff/placement.json) |
| PCB study | [KiCad board](BETTY-CORE.kicad_pcb) · [Footprint origins](locations.csv) · [STEP sources and digests](../3dmodels/index.json) |
| Processor pins | [All 709 package balls](../../controller/balls.csv) |
| Connection to MAIN | [600 contact assignments](../../controller/contacts.csv) and [mating orientation](../../controller/README.md#contact-orientation) |
| Paired views of every row | [MAIN and CORE contact guide](../../controller/contact-guide.pdf) |
| Parts moving from MAIN | [Component assignments and bypass owners](../../controller/ownership.csv) |
| Board outline and supports | [Board sizes](../../../mechanical/board-sizes.csv) and [mounting centres](../../../mechanical/board-mounts.csv) |

The module measures 72 × 54 mm. J401 and J402 face down and mate with MAIN J301 and J302. Each carries 300 contacts. Check the A1 corners before aligning the boards. The nominal gap between facing laminates is 8 mm.

For the USB data pair, follow U2.A9 through J401.A49 to J301.A49 and MAIN J108.3. The other leg runs from U2.B9 through J401.A48 to J301.A48 and MAIN J108.2. USB power and CC stay off these contacts.

## Reading the circuit

Page 1 connects the 11 circuit sheets. Start with the [FPGA and HyperRAM](handoff/BETTY-CORE.pdf#page=2) or the [STM32 and watchdog](handoff/BETTY-CORE.pdf#page=3). The 484-ball diagram uses A1 to keep the RAM bus, PCIe pairs and local bypass groups together. The [front](handoff/BETTY-CORE.pdf#page=4) and [rear](handoff/BETTY-CORE.pdf#page=5) connectors each have six columns in physical A–F order. Numbering runs from 1 to 50 within each column. Leave all 275 spare GPIO undriven on MAIN.

[Page 11](handoff/BETTY-CORE.pdf#page=11) shows the local supply paths. J401 represents incoming power and return in ERC at A1, B14, C2, C14 and D14. All parallel contacts remain connected. U62 feeds MGTAVCC through R602. The flag on the load side assumes R602 is fitted. U1.F8 is the resistor reference terminal through R601. Keep U95 unpopulated until the PCIe reference clock design is qualified.

At each connector, follow D11–D13 to the end of the ground group on J401 or D13 on J402. The D14–D18 supply trunk starts 6.35 mm further right on both sheets. This keeps the 3V3 arrow and its value clear of the GND triangle and text. The same rule separates B13/B14, C1/C2 and C13/C14. Check icon and value clearances after moving any group.

## Placement study

The 72 × 54 mm board uses four 2.7 mm mounting holes. The coordinate origin in [locations.csv](locations.csv) is the rear left corner viewed from above. X increases to the right and Y towards the front panel. J401 and J402 sit on the underside at (36, 31.75) and (36, 11.75) mm. Their registration holes are asymmetric. Both board footprints use a back-side flip and 180° rotation. The front row A1 contact is at (67.115, 34.925) mm.

The [archived JLC10161H-2116 drawing](https://github.com/electrodyssey/NASR-M/blob/main/stackup/JLC10161H-2116/stack-JLC10161H-2116.jpg) is the basis for the ten-layer candidate. The board uses 35 µm outer and 15.2 µm inner copper. Dielectric thicknesses from front to back in mm are 0.1194, 0.2000, 0.1118, 0.2000, 0.1118, 0.2000, 0.1118, 0.2000 and 0.1194. The copper and dielectric total 1.5658 mm against the nominal 1.6 mm mechanical target. Reconfirm the process, return planes, impedance and via geometry with the [fabricator](https://jlcpcb.com/pcb-impedance-calculator) before routing.

This study places 78 of 161 electrical parts plus the four holes. All 78 have local STEP links. The connector envelopes divide the 8 mm gap for display. They omit the internal mating details. The FPGA, STM32, HyperRAM, flash, service headers and both arrays are positioned. U62, U88, Y1 and 80 other parts still need placement. The saved board has zero geometric DRC violations and 499 unconnected items. There are no tracks or pours. Check the final bypass distance to each named ball after escape planning.

## Review status

The [native comparison](../../controller/netlist.py) matched 161 parts, 1,898 terminals and 505 connected nets. The [ERC run](handoff/erc.json) has zero errors, warnings and exclusions. The [drawing report](summary.json) found 104 wired bypass assignments, zero wire crossings and zero printed conflicts. Review the seven local label connections, especially DIV_CLK and LOCK_3V3 between the clock generator and divider on [page 10](handoff/BETTY-CORE.pdf#page=10). A label repeats across two wire groups on each of these nets. The native export confirms continuity.

The [Winbond W25Q512JV drawing](https://atta.szlcsc.com/upload/public/pdf/source/20220120/47E6721C383E27B87B7B8E57C5CB9673.pdf#page=89) gives U88 a nominal 3.4 × 4.3 mm exposed pad. The local footprint connects it to ground. Keep exposed vias clear of that pad. The proposed 1.0 × 0.50 mm peripheral lands and four 1.25 × 1.60 mm paste windows need assembly review.

R601.1 is 0.775 mm from U1.F8 in projection. The six adjacent coupling and bypass capacitors are within 2.19 mm of their assigned pads. The [STM32 measurements](../3dmodels/stm32.csv) cover 30 capacitors, including three shared VCAP parts. In each case pad 1 is closer to its assigned ball than the return pad. Recheck the actual loop length and escape geometry during routing.

**Hold fabrication.** The [MAIN carrier](../MAIN/README.md) and CORE share 600 verified mating sites. The bridge, clock direction, native power, reset and cable still require qualification. ERC cannot establish board fit, power margins or signal integrity.
