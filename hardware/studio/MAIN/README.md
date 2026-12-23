# BETTY MAIN carrier

**C3 schematic. The board file is still the C2 placement study.** [Open the KiCad project](BETTY-MAIN.kicad_pro) · [Schematic PDF](handoff/BETTY-MAIN.pdf) · [Drawing gallery](index.html) · [Assembly](../../../mechanical/board-fit.html#MAIN)

MAIN carries the analogue channels, converters, phantom power, radio, Ethernet PHYs, both USB ports with the FX3 bridge, and the mixer supply distribution. The FPGA, STM32, memories, local clocks and their support circuits are on [CORE](../CORE/README.md). A numeric reference identifies one physical part across this pair.

| What to inspect | Open |
| --- | --- |
| All 62 sheets | [KiCad root](BETTY-MAIN.kicad_sch) · [Printable PDF](handoff/BETTY-MAIN.pdf) · [Detail views](review/detail-views.pdf) · [Channel reference](review/channel-reference.pdf) |
| Sheet connections | [Signal map](interfaces.svg) · [Block diagrams](handoff/block-diagrams.pdf) · [KiCad XML](netlist.xml) · [Contact list](handoff/terminals.csv) |
| Editable circuit input | [Authoring input](../../source/BETTY-MAIN.json) · [TraceForge snapshot](source.json) |
| Parts and assembly | [BOM](handoff/bom.csv) · [Notes](handoff/notes.md) · [Bypass assignments](handoff/placement.json) |
| Checks | [ERC report](handoff/erc.json) · [Build report](report.json) · [Publication review](review/publication-report.json) |
| Connection to CORE | [600 contact assignments](../../controller/contacts.csv), [contact review](../../controller/contact-guide.pdf) and [mating orientation](../../controller/README.md#contact-orientation) |

## Find a circuit

| PDF pages | What to trace |
| --- | --- |
| [1](handoff/BETTY-MAIN.pdf#page=1) | System index and seven circuit groups |
| [2–16](handoff/BETTY-MAIN.pdf#page=2) | Audio L. W01 at J101, FLEX and AUX 01–06 on paired pages, converter bank 0 |
| [17–33](handoff/BETTY-MAIN.pdf#page=17) | Audio R. W02 at J102, FLEX and AUX 07–12, converter bank 1, house outputs and private cue |
| [34–38](handoff/BETTY-MAIN.pdf#page=34) | Supervisor. COMPUTER PD U5 with U85, LEVEL from HP J3 via W04, rear setup SW1, radio U3 and STATUS |
| [39–46](handoff/BETTY-MAIN.pdf#page=39) | Fabric I/O. Front NET, rear Link A and B, W08 at J108, FX3 U96 with flash U97, W15 HOST output and HOST PD U103 |
| [47–55](handoff/BETTY-MAIN.pdf#page=47) | DC rails. AC and USB entry, local rails, phantom, cooling, FX3 supplies and attach, HOST regulator and output grant |
| [56–59](handoff/BETTY-MAIN.pdf#page=56) | Rail checks, mute, watchdog from CORE and logic defaults |
| [60–62](handoff/BETTY-MAIN.pdf#page=60) | J301 and J302, six rows each. Use the [contact table](../../controller/contacts.csv) for both boards. |

Follow the paired MIC_P and MIC_N labels from the direction switch in the upper row to the gain stage below. For FLEX 01 the endpoints are U111.16 → U113.27 and U111.13 → U113.26. Each sheet lists its own endpoints. The [channel reference](review/channel-reference.pdf) prints FLEX 01 and AUX 01 once. Its build confirms that the other eleven pairs have the same 88 parts and 320 local pad assignments. The [detail views](review/detail-views.pdf) keep components intact.

## C3 signal paths

The KiCad export has 1,585 components, 6,733 terminals and 1,126 connected nets on 62 sheets. The [ERC report](handoff/erc.json) lists zero errors and eight warnings at KiCad's default severities. The CORE and MAIN exports agree with all 600 [contact assignments](../../controller/contacts.csv). The [contact review](../../controller/contact-guide.pdf) compares both exports row by row. All 132 contacts on the nine cables in the [system harness](../harness.csv) match the board exports.

* **HOST** comes from the right USB-C socket through W08. J108.2 and J108.3 feed J301.A48 and A49, which mate with CORE J401 to reach STM32 U2. HOST CC1 and CC2 end at the source controller U103 on page 46. U103 drives HOST_5V to J115.1 for W15, which ends at USB J6. J6 is held unfitted. U86 on page 54 would make HOST_PP5 from AC_24V.
* **COMPUTER** uses FX3 U96. USB 2.0 D− and D+ run from J108.22 and 23 to U96.A10 and A9. U98 selects the active SuperSpeed lane pair from J108.10–20 according to SS_FLIP and SS_OE_N from U5. U98 then feeds FX_RX to U96.A4 and A3 and receives FX_TX through C832 and C833. CC1 and CC2 go to U5, which also takes W13 VBUS from J113.1. Twenty-four FX3 nets cross J302 to the FPGA on CORE.
* **DC entry.** AC_24V arrives at J109.1. It reaches the shared 24V_IN bus through D13 and also feeds U86. USB-C power from W13 leaves U5 as PD_SINK and passes eFuse U91 and D14 onto the same bus. U5 drives PD_ALLOW to U91.13.

## What remains open

- **Held parts.** D14 and U86 are marked do-not-fit. The assembly notes also hold FX3 U96 and the HOST output J115 until their checks pass. Check U91's current limit before fitting D14. The HOST output and USB-only operation need power qualification. Read the [assembly notes](handoff/notes.md) before fitting parts.
- **PD controllers.** Confirm the PP5V arrangement of U5 and U103 with TI before release.
- **ERC warnings.** The FX3 JTAG labels FX_TCK, FX_TMS, FX_TDI, FX_TDO and FX_TRST_N end at isolated labels. Decide between test pads and explicit no-connects. J105.9 (NET_G), J106.SH (LA_G) and J107.SH (LB_G) also end at isolated labels. Resolve each shield or auxiliary contact against the actual connector and chassis strategy. Leave the warnings visible.
- **Drawing review.** Four wire crossings remain: the U98 SuperSpeed pairs and the HOST_CC2 hop. Computer_FX3 has clustered PWR_FLAG symbols, and U96 has one large unit. U86 has no pin-group brackets because KiCad draws its do-not-fit cross over the body. The Host_Service card on page 39 has no sheet pins because J115 connects only through the HOST_5V and GND power symbols. Several A2 sheets, such as page 35, fill about half the page. The automatic power-tree view could not be arranged, so [block-diagrams.pdf](handoff/block-diagrams.pdf) holds the per-net map. The [publication report](review/publication-report.json) lists the remaining small-print cases.

## Placement study

The carrier is 142 × 92 mm with two rear flange reliefs. Coordinates in [locations.csv](locations.csv) start at the rear left, viewed from above. H1–H4 are chassis mounts. H5–H8 align with H1–H4 on CORE. Seat the W01 and W02 tails before lowering CORE. J301 and J302 are on the top face, with A1 at the lower right. Confirm the [array alignment](../../controller/README.md#contact-orientation) and 8 mm gap on samples.

The six-layer [JLC06161H-3313 candidate](https://jlcpcb.com/impedance) uses 35 µm copper on the outside and 15.2 µm inside. From top to bottom the dielectric thicknesses in mm are 0.0994, 0.55, 0.1088, 0.55 and 0.0994. These sum with copper to 1.5384 mm before coatings, against the nominal 1.6 mm mechanical blank. Reconfirm the fabrication build, impedance and escape geometry before routing.

The board file is the C2 unrouted placement study and was left unchanged for the C3 schematic. It contains 73 of 1,461 C2 electrical footprints, eight mounting holes and 1,684 assigned pads. The other 1,388 C2 parts remain schematic-only. KiCad found no placement errors and 499 unrouted groups among the placed parts. Update the board from the C3 schematic before any placement work. The STEP shapes of the two arrays show the mated clearance envelope. Check the supplier contacts, cable bend radii, board clearances, thermal performance and power limits separately. **Hold fabrication.**
