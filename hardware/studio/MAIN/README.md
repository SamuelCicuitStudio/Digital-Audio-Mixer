# BETTY MAIN carrier

**C2 engineering review** · [Open the KiCad project](BETTY-MAIN.kicad_pro) · [Schematic PDF](handoff/BETTY-MAIN.pdf) · [Drawing gallery](index.html) · [Assembly](../../../mechanical/board-fit.html#MAIN)

MAIN carries the analogue channels, converters, radio, Ethernet PHYs, USB power policy and mixer supply distribution. The FPGA, STM32, memories, local clocks and their support circuits are on [CORE](../CORE/README.md). A numeric reference identifies one physical part across this pair.

**Do not mate the saved MAIN drawing to USB or CORE.** The [C3 authoring input](../../source/BETTY-MAIN.json) updates the arrays, W08, W15, FX3 U96 and SPI flash U97. The saved KiCad drawing and PDF still show the earlier circuit. [Open the integration holds](../../docs/USB-REVIEW.md) and [compare the two KiCad exports](../../controller/contact-guide.pdf).

## Find a circuit

| PDF pages | What to trace |
| --- | --- |
| [1](handoff/BETTY-MAIN.pdf#page=1) | System index and seven circuit groups |
| [2–16](handoff/BETTY-MAIN.pdf#page=2) and [17–33](handoff/BETTY-MAIN.pdf#page=17) | W01 and W02, six FLEX channels per row, paired AUX pages and converter banks. The lower group also carries house outputs and private cue. |
| [34–38](handoff/BETTY-MAIN.pdf#page=34) | U5/U85, LEVEL from HP J3 via W04, rear setup SW1, radio and STATUS |
| [39–43](handoff/BETTY-MAIN.pdf#page=39) | Front NET, rear Link A and B, W08 data and configuration contacts |
| [44–48](handoff/BETTY-MAIN.pdf#page=44) | W09 local DC, W13 USB VBUS, local rails, phantom supply and cooling |
| [49–52](handoff/BETTY-MAIN.pdf#page=49) | Rail checks, mute, watchdog from CORE and logic defaults |
| [53–55](handoff/BETTY-MAIN.pdf#page=53) | J301 and J302, six rows each. Use the [contact table](../../controller/contacts.csv) for both boards. |

Follow the paired MIC_P and MIC_N labels from the direction switch in the upper row to the gain stage below. For FLEX 01 the endpoints are U111.16 → U113.27 and U111.13 → U113.26. Each sheet lists its own endpoints. The AUX drive network on each matching sheet has a repeated support-group review flag. Inspect the two branches in context before layout. The [detail views](review/detail-views.pdf) keep components intact. The [publication report](review/publication-report.json) flags 113 small-print cases and one incomplete enlargement. Use the [paired contact guide](../../controller/contact-guide.pdf) for J301 and J302. The [route review](summary.json) and [full report](report.json) retain the findings.

## What remains open

- **Native computer port.** The left socket is for local AC operation only. W08 carries the proposed PCIe pairs, reference and reset via J108 and J301. TX capacitors are on CORE. CORE U95 is DNP and the reference path is open. D2–D5 on each array are unconnected reservations. Confirm a supported bridge, firmware, direction of the reference clock, separate protected supply, return and power sequencing before enabling this path.
- **USB / PD.** The right socket has D− and D+ on W08 contacts 2 and 3 to CORE U2. CC1 and CC2 go to MAIN U5. Only this port uses W13 for VBUS. D14 and U86 remain DNP. USB-only full-load operation, source operation and phantom availability need power qualification. Read the [assembly notes](handoff/notes.md) before fitting parts.
- **Ethernet.** The [ERC report](handoff/erc.json) has zero errors and three warnings. J105.9 (NET_G), J106.SH (LA_G) and J107.SH (LB_G) end at isolated labels. Resolve each shield or auxiliary contact against the actual connector and chassis strategy. Leave the warnings visible.

## Placement study

The carrier is 142 × 92 mm with two rear flange reliefs. Coordinates in [locations.csv](locations.csv) start at the rear left, viewed from above. H1–H4 are chassis mounts. H5–H8 align with H1–H4 on CORE. Seat the W01 and W02 tails before lowering CORE. J301 and J302 are on the top face, with A1 at the lower right. Confirm the [array alignment](../../controller/README.md#contact-orientation) and 8 mm gap on samples.

The six-layer [JLC06161H-3313 candidate](https://jlcpcb.com/impedance) uses 35 µm copper on the outside and 15.2 µm inside. From top to bottom the dielectric thicknesses in mm are 0.0994, 0.55, 0.1088, 0.55 and 0.0994. These sum with copper to 1.5384 mm before coatings, against the nominal 1.6 mm mechanical blank. Reconfirm the fabrication build, impedance and escape geometry before routing.

This is an unrouted placement study. It contains 73 of 1,461 electrical footprints, eight mounting holes and 1,684 assigned pads. The other 1,388 parts remain schematic-only. KiCad found no placement errors and 499 unrouted groups among the placed parts. The STEP shapes of the two arrays show the mated clearance envelope. Check the supplier contacts, cable bend radii, board clearances, thermal performance and power limits separately. **Hold fabrication.**

