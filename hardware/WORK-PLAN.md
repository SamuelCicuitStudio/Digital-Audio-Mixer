# BETTY redesign and verification order

**22 December 2026** · [Existing C1 reference projects](studio/index.html) · [CORE contacts](controller/README.md) · [Enclosure](../mechanical/board-fit.html) · [Electrical holds](REVIEW.md)

**Scope** · Finish one editable project at a time. Samuel owns component density, placement and routing optimization. Preserve the saved projects in a verified local backup before replacement. Publish one design per board, with one matching set of sources, drawings, exports and checks. Retire the single-port and unsplit designs together. A connector change reopens both ends of its cable. Run FPGA and microcontroller pin checks whenever a pin, bank, reset or clock changes.

1. **Product scope** · Align the [requirements](../docs/REQUIREMENTS.md), [features](../docs/FEATURES.md), README and handbook. Both connectors face forward. Only the STM32 port can power the mixer or supply peripherals. The PCIe audio port requires AC.
2. **Controller** · Verify [CORE](controller/README.md) against the unsplit MAIN export. Reconcile every MCU and FPGA ball, boundary net, bypass owner and unused position. Check the array drawings, pin-one orientation, supply and return budget, layer options, mechanical support and cost.
3. **Physical verification** · [Plug clearance](../mechanical/board-fit.html#access) now checks two 18 × 12 mm housings and a 24 mm grip. The [board schedule](../mechanical/BOARD-FIT.md) sets both audio rows at 26.5 mm pitch, raises NET beside the antenna and LED, and places two sockets on USB at 21.5 mm pitch. Transfer RV1 and W04 to HP alongside the pin-down jack. Verify the underside W08 tail at both ends. The [C1 projects](studio/index.html) still use the prior mechanics. Hold tooling for the connector seats and a real plugged-in trial.
4. **Code before schematics** · Synchronize FPGA permissions, CubeMX, STM32, ESP32, the compact protocol, control surfaces and audio drivers. Test AC loss with PD present, mutually exclusive streams, independent USB management, boot and update conditions. Verify package constraints and builds. Keep real operation inhibited until qualification.
5. **Schematic projects** · CORE → MAIN → USB → NET → TOP → BOT → HP → RPS. Preserve the C1 references before the split. Review one project at a time in TraceForge. Each needs an editable schematic, readable PDF, netlist, component and footprint evidence, stackup, board outline, mounting locations and primary placement. Check both ends of every harness and array. Run ERC, pin checks and handbook tests on the delivered projects.

The new scope has seven custom PCBs plus a purchased power assembly. [CORE](studio/CORE/README.md) has an editable C2 project with 11 circuit sheets and one overview. Compare the [contact map](controller/contacts.csv) to both revised netlists before releasing the pair. The following section records the seven existing C1 projects before CORE extraction. The counts describe the reference export.

## Published schematic changes

**Ethernet startup** · On [MAIN pages 44–46](studio/MAIN/handoff/BETTY-MAIN.pdf#page=44), Y2–Y4 now supply 25 MHz from 1V8. C366–C368 follow the new rail. R603–R614 select automatic negotiation and address zero on separate buses. R249, R252 and R255 are 2.2 kΩ. Check the [clock limits and startup margins](REVIEW.md#ethernet-startup) before releasing reset. This revision leaves U1, U2, U3, the harness and saved PCB positions unchanged.

All seven editable projects have refreshed TraceForge outputs. The Ethernet revision changes the drawings on MAIN sheets 44 through 46. Fifteen more sheet files differ only in generated power symbol identifiers. The supervisor and FPGA startup corrections affect [U2 power on sheet 35](studio/MAIN/handoff/BETTY-MAIN.pdf#page=35) and [FPGA startup on sheet 48](studio/MAIN/handoff/BETTY-MAIN.pdf#page=48). Three existing pads change supply, three capacitors are added, DVDD is typed as a power input and R233 is 910 Ω. Signal assignments, cable contacts, project settings and placed coordinates remain unchanged. See the [supervisor supply review](MAIN-POWER-REVIEW.md#stm32-supervisor-supply).

**I²C address correction** · [U83 on MAIN sheet 3](studio/MAIN/handoff/BETTY-MAIN.pdf#page=3) now has pin 2 on 3V3. AUX 01–06 uses 0x23, AUX 07–12 stays at 0x22, P48 stays at 0x20 and U5 retains SafeMode 0x21. Only U83.2 changes nets in this correction. No STM32 or FPGA pins move. The [bus check](MAIN-POWER-REVIEW.md#i2c1-addresses-and-usb-startup) also explains why the single GPIO cannot qualify an exact sink contract.

**USB power review** · On [MAIN sheet 36](studio/MAIN/handoff/BETTY-MAIN.pdf#page=36), U5 owns the CC shunts and local PP5V and PPHV capacitors. On [sheet 53](studio/MAIN/handoff/BETTY-MAIN.pdf#page=53) U91 still isolates the downstream bus at startup. The [calculation](MAIN-POWER-REVIEW.md#usb-controller-capacitance) covers initial tolerances only. Confirm the entire CC path, the protected load, the U85 image and the separate native PD design before release.

| Project | Native sheets | Where to look |
| --- | ---: | --- |
| [MAIN](studio/MAIN/handoff/BETTY-MAIN.pdf) | 62 | Start at the root and the two audio maps. FLEX 01–12 identify U82 P00–P07 and P10–P13. AUX 01–06 use U83 and 07–12 use U84. Follow PD on 36 to the shared DC path on 53 and P48 on 55. PCIe occupies 49–51. [J108 on 49](studio/MAIN/handoff/BETTY-MAIN.pdf#page=49) mirrors USB J2. Pin 8 is CHASSIS. |
| [RPS](studio/RPS/handoff/BETTY-RPS.pdf) | 1 | W09 maps J2.2 to J109.1 and J2.3 to J109.2. Only the harness leaves cavities 1 and 4 empty. |
| [USB](studio/USB/handoff/BETTY-USB.pdf) | 1 | W04 carries LEVEL, W08 carries signals and W13 carries VBUS. Follow the 18 GND contacts and SH down to the common return on J2. Identify the open Port A contacts and the reset hold on W08.19. |
| [TOP](studio/TOP/handoff/BETTY-TOP.pdf) | 4 | Read each socket's XLR and TRS destinations on MAIN J101. W01 numbering reverses. Check Main L on contacts 4 and 3. |
| [BOT](studio/BOT/handoff/BETTY-BOT.pdf) | 4 | Follow the lower row to J102 in direct order. Check Main R on contacts 37 and 38. |
| [HP](studio/HP/handoff/BETTY-HP.pdf) | 1 | Trace the stereo cue from MAIN U243 through J103 and W03. Follow the return via R226. |
| [NET](studio/NET/handoff/BETTY-NET.pdf) | 1 | Trace pairs A–D to J105 and U20 on the same page. The ninth conductor carries G. |

The [channel reference](studio/MAIN/review/channel-reference.pdf) combines RPS with a shortened reading copy of MAIN. Its bookmarks show the native sheet numbers. Use the full project for editing.

**Review result** · Studio inspected all 74 native sheets with zero wire crossings and zero printed conflicts. All 130 contacts matched with no stale or unmapped projects. MAIN and USB retain engineering review items. The RPS drawing passed, with the module and harness parts excluded from fabricated footprint work. See the [review register](REVIEW.md) before authorizing layout or assembly.

## Current drawings and placement context

The six custom PCBs and one purchased power assembly have 74 sheets, 1,650 components and 7,212 terminal assignments. Fresh KiCad 10 exports matched every saved component value, footprint, order code, terminal net and pin type. All seven ERC runs had zero errors. The three warnings on MAIN are listed below. An independent count of the footprints actually present is essential because placement DRC alone does not identify every missing component.

| Order and project | Sheets | Parts on drawing | Electrical footprints present | Unrouted groups | Schematic priority |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 · [MAIN](studio/MAIN/BETTY-MAIN.kicad_pro) | 62 | 1,618 | 147 | 499 | Cross-check power, host clock and reset pages. Identify each phantom request and dual-mono path. |
| 2 · [RPS](studio/RPS/BETTY-RPS.kicad_pro) | 1 | 3 | Purchased assembly | — | Identify the purchased module and trace both W09 contacts to J109. |
| 3 · [USB](studio/USB/BETTY-USB.kicad_pro) | 1 | 9 | 8 | 50 | Separate W08 signals, W13 power and W04 level. Identify each held native connection. |
| 4 · [TOP](studio/TOP/BETTY-TOP.kicad_pro) | 4 | 8 | 8 | 65 | Trace six XLR and TRS groups, W01 reversal and MAIN L. |
| 5 · [BOT](studio/BOT/BETTY-BOT.kicad_pro) | 4 | 8 | 8 | 65 | Check channels 07–12, W02 direct order and MAIN R. |
| 6 · [HP](studio/HP/BETTY-HP.kicad_pro) | 1 | 2 | 2 | 4 | Review the stereo jack, W03 and return path. |
| 7 · [NET](studio/NET/BETTY-NET.kicad_pro) | 1 | 2 | 2 | 9 | Resolve G and confirm the complete W05 path to U20. |

These counts describe the current placement studies. All six KiCad boards had zero error-level placement violations. There are **692 unrouted groups**. No board is released for manufacture. The [unplaced register](studio/3dmodels/unplaced.csv) includes USB U1 and MAIN's outstanding parts. Do not populate DNP parts to improve a count.

## 1 · MAIN and FPGA together

- **Fixed points** · Compare rear LINK openings, four fixing holes, J101–J114, service access, fan space and the panel STATUS lead with the [mechanical schedule](../mechanical/board-connectors.csv). The [MAIN positions](studio/MAIN/locations.csv) distinguish fixed parts from studies.
- **Power** · Trace [W09, W13, source selection, the P48 rail and all twelve feeds](MAIN-POWER-REVIEW.md). Resolve the protection and DC conversion holds before approving full USB operation. Validate the independent inhibits for PHONES and Main. A current estimate cannot authorize powered operation.
- **Analog** · Trace a complete input, line output and dual-mono AUX from [the channel reference](studio/MAIN/review/channel-reference.pdf). Review the default mute, discharge, switch truth table and local capacitors. Check the repeated instances against the reference before propagating a change.
- **Digital** · Cross-probe U1 on [sheet 47](studio/MAIN/handoff/BETTY-MAIN.pdf#page=47), the host pages 49–51, U2, U3 and U6 against the [pin contract](pin_contract.py). Keep PCIe in reset while reference clock, rails, reset source and router remain under review. U1 A13 is the reset input. W08 contact 19 is the separate host reset boundary.
- **Placement** · Review the [STEP results](studio/3dmodels/placements.csv). C555 has a closer ground pad than supply pad at K5 and fails the orientation check. Its placement is unchanged. The OSC Y5 model has a body-only contact-plane result. Check its terminals against the selected package. Across all boards 21 models are simplified envelopes. Physical lead or mating fit cannot be inferred from their shapes.
- **Evidence** · The [routed FPGA study](../fpga/reports/audit/host-c1.json) has 131,803 routed nets, zero routing errors and positive setup and hold margins. 96 LVCMOS18 pins and six dedicated GTP pins agree with MAIN. Review clock crossings, resets and external timing constraints. The live LINK, NETWORK and memory physical interfaces still need work. A successful Vivado route covers the FPGA study only.

## 2 · RPS and panel power

The [RPS interface](studio/RPS/handoff/BETTY-RPS.pdf) ends at the purchased supply and its harness mates. The enclosure uses one switched C14. W09 brings isolated DC to J109. The schematic assigns RPS J2.2 to J109.1 and J2.3 to J109.2. Review the [W09 design assumptions](README.md#power-entry-and-w09) and the installed module's mechanical clearances. Mains protection, bonding, isolation and thermal qualification require a qualified reviewer. Keep the assembly unpowered.

## 3 · USB and level

Read [the one-page drawing](studio/USB/handoff/BETTY-USB.pdf) with the [front-end review](USB-REVIEW.md). W04 uses three contacts for low, wiper and reference. W08 has 30 numbered conductors and a shield. W13 is the separate VBUS and return connection. Keep the stepped bracket, mounting holes, RV1 tabs and plug clearance in the fit review. Check the 0.15 mm nominal clearance at the level connector and the 0.45 mm gap from W08 to P2. C1 still has a held JHL8440 study. For the next drawing, use the [ASM2464PDX review](USB-REVIEW.md) and change the clock source on both boards together. Ten intentionally open receptacle signals must be resolved before routing. Do not bridge the drawing gap by matching names.

## 4–5 · TOP and BOT

Both carriers measure 195 × 32 mm. Each six-contact FLEX group carries XLR +/−, chassis, TRS +/− and audio return. Pins 37–40 carry the corresponding Main pair, chassis and audio return. Keep the chassis and audio return distinct.

| Carrier | Channels | Main | Ribbon rule | Contacts to probe first |
| --- | --- | --- | --- | --- |
| [TOP](studio/TOP/index.html) | 01–06 | L | W01 maps J8 pin n to J101 pin 41−n | J8.1 → J101.40 and J8.37 → J101.4 |
| [BOT](studio/BOT/index.html) | 07–12 | R | W02 maps J8 pin n to J102 pin n | J8.1 → J102.1 and J8.37 → J102.37 |

**J7 hold on both boards** · The [manufacturer drawing](https://www.neutrik.com/media/8308/download/nc3mah-2.pdf?v=1) and KiCad footprint specify 1.20 mm at pin 3. The [registered model](studio/3dmodels/README.md#findings-from-the-saved-boards) measured 1.60 mm across all five tested depths. Confirm the terminal shape, revision and finished-hole tolerance with the supplier. Keep the specified drill pending review.

Check both assemblies in the enclosure. The [panel study](../mechanical/BOARD-FIT.md) found nominal intersections at the combo and Main sockets. Check the seating planes, 1.80 mm opposing Main pin gap, latch access and solder projection before changing the cutouts. The [harness schedule](studio/harness.csv) is the point-by-point reference.

## 6 · HP

The [HP sheet](studio/HP/handoff/BETTY-HP.pdf) connects J1 tip, sleeve and ring to J2 pins 1, 2 and 3 respectively. W03 goes straight to MAIN J103. The switched contacts and mounting pad remain unconnected. Verify ring-nut access, jack rotation and J2 cable departure on the opposite face. Keep the volume control on USB via W04. The revised TraceForge drawing carries the tip path around the jack body, preserving the physical pin order with zero crossings.

## 7 · NET and the two rear LINK ports

The [front drawing](https://www.neutrik.com/media/16786/download/20003659_-_NE8FBH-M-GB.pdf?v=2) and [rear drawing](https://www.neutrik.com/media/16785/download/20003790_-_NE8FDH-M-GB.pdf?v=1) label the component-side contacts in the order **5, 4, 8, 7, 6, 3, 2, 1, G** from left to right. Each project footprint uses SH for G. The panel datums differ. W05 preserves pairs 1–2, 3–6, 4–5 and 7–8. Contact 9 carries NET_G.

**Panel access** · The [front assembly sheet](https://www.neutrik.com/media/16820/download/BDA%20648%20V1%20-%20etherCON%20Magnetics%20A%20%26%20B-Serie.pdf?v=2) specifies A-SCREW-1-8 pan heads. The [rear assembly sheet](https://www.neutrik.com/media/16821/download/BDA%20633%20V1%20-%20etherCON%20Magnetics%20D-Serie%20housing.pdf?v=1) specifies E-SCREW1-12NI countersunk heads and requires access to remove and refit the lever and flange. Both list a 0.40 N·m maximum and exclude PoE. Check the [panel fit](../mechanical/BOARD-FIT.md) before freezing either connector. The [reference index](../third_party/ethercon/README.md) records the exact drawings.

**Open** · NET_G, LA_G and LB_G terminate at isolated labels on MAIN. Neither the pad alias nor the mechanical drawing establishes a validated board-side connection for G. Verify the internal circuit and chassis bond before choosing a connection. Do not silence the three ERC warnings with a speculative tie. Review PHY bias, strap levels, cable impedance and the physical link before release.

## Recheck after editing

Export each saved schematic using KiCad 10 to a fresh directory named for the project code. Run the following for each board, selecting its own root schematic. Skip PCB DRC for RPS. Use the TraceForge environment with the sibling schematic-authoring checkout available.

```powershell
$board = 'HP'
$path = "hardware/studio/$board/BETTY-$board"
$out = "fpga/build/recheck/$board"
New-Item -ItemType Directory -Force -Path $out
kicad-cli sch erc --format json -o "$out/erc.json" "$path.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o "$out/netlist.xml" "$path.kicad_sch"
if ($board -ne 'RPS') {
    kicad-cli pcb drc --schematic-parity --severity-error --format json -o "$out/pcb.json" "$path.kicad_pcb"
}
```

Once all seven exports exist, run `python -B hardware/audit.py --exports fpga/build/recheck`. The [audit](audit.py) checks for changed pin groups, label names, part data, conductor order and unexpected ERC findings. It also checks all three PHY pair assignments, the twelve XLR/TRS socket mappings and stereo return. Keep unplaced references and unrouted groups visible separately.

## Exit criteria and next work

The numbered scope above defines the order. These checks apply again after board changes. Recount cable contacts from the revised netlists and include CORE. Treat the seven-project C1 totals as comparison data.

1. **Hardware** · Resolve the electrical holds, review the component data and freeze connector geometry. Run TraceForge on each changed board and inspect its native sheets. Re-export ERC and XML and compare pin by pin. Rerun cable checks, placement DRC, model fit and the enclosure review. Verify every revised cable contact, W08 shield and both mating faces of each array. Publish a schematic handoff with unresolved circuit decisions. Keep layout optimization separate.
2. **FPGA** · Repeat affected simulations, constraints, implementation and timing once the physical interfaces are fixed. Resolve every held pin, CDC and reset disposition before approving a bitstream. Reopen hardware if the required pin map changes.
3. **Firmware** · Rebuild STM32 Boot and Appli and the ESP32-C5 application with both SPIFFS images. Verify the update policy, pin assignments, paired rollback, connection authority and [binary protocol](../protocol/README.md). Refresh the combined audit after checking changed firmware inputs.
4. **BETTY Control** · Check the complete Windows package and Android APK against the SPIFFS bytes. Verify phone and tablet use, file exchange, pairing, reconnection, and wired recovery. Use the [responsibility map](../docs/architecture/RESPONSIBILITIES.md) for boundaries.
5. **BETTY Audio** · Resume the independent Windows recording and playback project. Verify the USB, PCIe and NETWORK paths and failure handling with Control closed. Hardware interoperability, ASIO, driver installation and signing need their own evidence.
