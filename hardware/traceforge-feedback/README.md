# BETTY schematic review for the TraceForge Router maintainer

**Request from the designer**

Please improve schematic authoring so an engineer can open a board, trace a real circuit and see which components belong together without hunting across pages. Start with MAIN. Work through one project at a time and inspect the complete drawing after each change. Apply the same quality bar to repeated channels and small boards.

This is a consolidated account of the designer's feedback on the first attempts and subsequent reviews. Repeated requests are grouped by subject. The proposed tests and measurements below are engineering follow-up. They are separate from the designer's observations. No changes to the TraceForge checkout or the circuit are required to read this packet.

**Use [the original C1 examples](examples.pdf) alongside this file.** They are searchable vector pages from the saved KiCad exports just before the latest revision. The earliest two complaints refer to older screenshots. The corresponding PDF pages show the subsequent C1 revision. [The baseline data](baseline.json) identifies the exact sheets, nets, part references, rating fields and source hashes. The new drawings may differ.

**[Compare five drawings side by side](comparisons.pdf)** for an example of the intended placement. The revised sheets were produced by the BETTY adapters using TraceForge. The tool maintainer can use them as visual targets when testing automatic layouts on other designs. The designer has yet to review these revisions.

## What the designer asked for

1. **Choose hierarchy from the circuit.** Decide separately for each board whether one drawing or several helps an engineer. A tiny connector board should open directly on its circuit. Use meaningful functional children on a large board. Keep the parent useful for following interfaces. Avoid chains of pages that add navigation without explaining anything.
2. **Use the smallest readable paper.** Several sheets waste most of the printable area. Some drawings are far too tall. Shorten the drawing by rearranging the circuit, pin groups, notes and blocks. Keep ordinary text readable at the intended review size. Check the title block, borders and print output. Do a second placement pass after assembling the sheet.
3. **Draw the circuit.** Stop connecting everything with labels. Place related endpoints facing each other. Prefer short direct wires for nearby connections, including feedback paths and connector pairs. Avoid crossings, huge loops, surplus bends and wires that run around unrelated boxes. Keep purposeful labels for remote links, shared rails and sheet interfaces. Give the reader an unambiguous way to follow those links.
4. **Keep support parts with the exact device and function.** Show the decoupling at the supply pin or functional unit it serves. A separate bank at the edge of the page can still leave ownership unclear. Show pin, rail and return. Keep bias, filter, feedback, reference, regulator and oscillator parts at their own pins. An engineer should be able to use the drawing to plan physical placement. Schematic proximity alone cannot verify a PCB return path.
5. **Show consistent component information.** A rating visible in one section should remain legible on the equivalent component elsewhere. Keep reference, value and applicable ratings together and close to their symbol. Check horizontal, vertical, mirrored and repeated components. Preserve the actual manufacturer, orderable MPN, package, footprint, datasheet and source properties. Identify unknowns explicitly. A BOM lookup should be unnecessary to read a capacitor's working voltage.
6. **Use appropriate symbols.** A connector should look like a connector. Select or construct a symbol that matches the physical contacts, row order, pin 1, shields, keying and mounting contacts. Check the exact part and footprint. Show orientation and destination on cable interfaces. Use recognizable analog symbols and coherent IC units. Preserve all pad numbers, polarity and unconnected pins.
7. **Explain each section.** Write short, legible headings and nearby engineering comments. Name the function, signal direction, channel range, relevant supply, placement constraint and any unresolved decision where they matter. A reference or automatic signal index alone cannot explain design intent. Keep the note beside the circuit and clear of wires. Distinguish confirmed facts from proposals.
8. **Review one complete board at a time.** Follow TraceForge's authoring and verification steps. Review hierarchy, sections, local layout, assembled layout and exported pages. Correct related defects wherever the same pattern appears. Avoid hand edits that disappear on regeneration. Make repeated runs possible on a normal workstation with one generation job at a time and no orphaned workers.

## Example index and acceptance tests

The page numbers in column one refer to the attached PDF. The original sheet identifiers are stable search keys. The proposed acceptance tests describe the reader's task.

| PDF | Original drawing | Complaint or evidence | What a reviewer should be able to do |
| --- | --- | --- | --- |
| 1 | MAIN 16, Capture0, U30 | LDO capacitors sit below the circuit. MID and FP sections are spread across the top. A long FP wire surrounds empty space. A3 is underused. | Trace both LDO pins, both reference branches and each MID connection directly to its parts. Locate the AV1, AV2 and VIO capacitors by pad. Try A4 at the original text size. Repeat on Capture1, U31. |
| 2 | MAIN 17, Playback0, U32 | A tall DAC, three tiny top boxes and a bypass panel leave much of the sheet empty. A shared signal listing competes with the circuit. | Read the channel pairs together. Follow LDOA, LDOD/VDD, MID and the local supplies without searching for detached labels. Repack as a whole and try A4. Repeat on Playback1, U33. |
| 3 | MAIN 44, Network_Detail, U20 | The PHY, Y2 clock, J105/W05 and supply bank are separate islands. NET_LINE_AN goes around the page. R247, R248 and R249 have their own remote boxes. | Follow each of four differential pairs to its numbered connector contacts, including both legs of A. Find the 25 MHz clock at XI, R247 at RBIAS, R248 at MDIO and R249 at INT_N. Trace all 18 bypass capacitors to U20. Repeat on U21 and U22 with their actual contact order. |
| 4 | MAIN 47, Fabric_Detail, U1 | A1 includes many similar functional units, 30 bypass parts in a side panel and a dense signal list. The designer questioned placement, information and comments here too. | Identify a bank's purpose, I/O voltage and related supplies from its location. Match each local capacitor to its rail and target ball. Keep the 484 physical terminals under one U1. Compare meaningful functional pages with a repacked single page. Explain any remaining large format. |
| 5 | MAIN 9, Filter03, U134 and U135 | The early screenshot highlighted separated passive chains, huge gaps and unexplained CONTROL sections. This later example already has feedback loops, but suppresses ratings. | Trace each differential leg, feedback, coupling and return visually. Read the ratings at each component including both supply capacitors. Test all twelve Filter sheets and Headphones_1. |
| 6 | MAIN 36, Map_Supervisor | The earlier screenshot showed a narrow, very tall column with a mostly empty sheet. | Identify the function and destination of each child at a glance. Arrange related children side by side, align corresponding ports and reserve clear lanes for bundles. Check the root and audio maps as well. |
| 7 | MAIN 1, root | Earlier reports of excessive crossings on the main drawing. | Follow audio, supervisor, clock, supply and fabric links across a readable map. Inspect the rendered wiring and the child interfaces. |
| 8 | NET 1, J1 and J2 | The designer questioned the original multi-sheet treatment for two connectors. This revised example is a useful positive control. | Open one A4 circuit with nine visible contact-to-contact paths, zero label substitutions and no crossings. Keep the separate MAIN Ethernet electronics distinct from this carrier. |

## Tool behavior to test

**Suggested order for the maintainer**

1. Reproduce Capture0 and Playback0 with their real parent ports and index enabled. A standalone preview can fit on smaller paper and still fail when its hierarchical pins are added. Evaluate the published page.
2. Use Network_Detail to test contact ordering, nearby pull-ups and long detours. Test Fabric_Detail with all 484 balls and its real power groups. Keep the seven VCCO groups identifiable even when their nominal voltage is the same.
3. Run the same rules on the mirrored op-amps and inspect equivalent fields across all forms of the part. Confirm that attached support remains visible after the whole-page layout pass.
4. Compare the parent map and tiny NET carrier. Check that the same planner handles the two extremes without a board-name or reference-specific exception. Include visual evidence alongside before and after measurements.

The ZIP edition also includes a `supervisor/` folder with the current MAIN inputs, the four-sheet adapter, the saved radio layout, the model registers and the latest Studio report. Use [the STM32 and supervisor comparisons](supervisor-comparisons.pdf) for this follow-up.

The ZIP edition includes a `before/` folder with the original MAIN and NET intents, explicit MAIN block input, bypass register, BETTY drawing adapters and Studio reports. Use it as a test fixture in a separate working directory. The `after/` folder contains the revised MAIN inputs, drawing adapters and report for comparison. The sibling TraceForge installation, its libraries and the full BETTY build environment are external dependencies.

**Field placement and provenance.** Use `schematic-authoring/SCHEMATIC-STYLE.md` in the TraceForge repository as the style reference. Measure the entire visible text group before placing a part. Start beside vertical passives and above horizontal ones. Move the complete group if obstructed. Keep text horizontal and unambiguous after rotation. Measure distance to the intended symbol as well as intersections with adjacent symbols, wires and notes. Keep native fields separate even when a compact display joins them.

| Component | Reader should see when supplied and applicable |
| --- | --- |
| Capacitor | Reference, capacitance, voltage and dielectric. Preserve polarity and relevant tolerance, ESR and ripple data. |
| Resistor | Reference, resistance and tolerance. Show power where relevant. Treat a zero-ohm jumper according to its current specification. |
| Inductor or ferrite | Inductance or impedance at the specified frequency, rated current, distinct saturation current where applicable and DCR when supplied. |
| IC or connector | Reference and identifiable part, named and numbered pins, function and applicable unit, bank, mating or cable context. |

**Check the same facts at every stage.** During revision, the schematic check and the parts handoff disagreed on three zero-ohm links. Test R226–R228 at J103 and J104 with the [Yageo catalogue fields](https://yageogroup.com/component-documentation/download/specsheet/RC0603JR-070RL) and the [series jumper criteria](https://s3.amazonaws.com/snapeda/datasheet/RC0603FR-07270RL_Yageo.pdf#page=5). Preserve both sets of data. When current and resistance limits add two lines, repeat the contact spacing pass. Check for a collision between the ground caption of one contact and the adjacent wire or name.

**Diagnostics.** Distinguish missing source data, an explicit visibility choice, a misplaced field and a collision. Report the sheet, reference, field, responsible setting and suggested action separately. Preserve hidden metadata. Flag a local support part that is far from its target even if both sit inside the same sheet. Compare direct routes with the distance between endpoints. Review outliers and signal pairs where only one leg is wired. Record why a label or larger paper was chosen. Avoid improving a count by hiding text, shrinking fonts, omitting connections or converting wires to labels.

**Reproducible review.** Compare the single-page and hierarchical options, and the smaller paper candidates, before selecting a result. Inspect the native drawing, a whole-page PDF and a readable detail view. Check actual pin groups and component identities against the original intent and verify inter-board mappings. Recheck electrical rules, missing footprints, printed conflicts, wires, junctions and repeated channels after layout. Keep engineering issues visible. A clean geometry report alone cannot sign off readability.

## What the baseline measurements mean

* The captured MAIN export has 58 sheets, 1,003 components and 4,642 physical pins. Studio reports zero wire crossings, printed conflicts and detached supports. Yet the Ethernet example has an obvious detour and the FPGA supply panel is remote. The 135 registered bypass capacitors share a page with their target. That check says nothing about the distance to the pin.
* There are 352 `passive_rating_not_visible` entries across 12 filter sheets and Headphones_1. They cover 196 capacitors and 156 resistors. At capture time the BETTY adapter in `hardware/analog_view.py` explicitly restricted the amplifier passives to Reference and Value. Studio reported the omission. Test the tool's warning and repair path as well as the adapter.
* There are 100 `missing_source_ratings` records covering 286 resistors lacking Voltage. The original BETTY source supplied tolerance and power. Distinguish source completeness from sheet visibility. Some references appear in both groups. Do not add the counts together as unique parts or infer a rating from package size.
* There are 56 label-only nets and 52 split paths in the whole MAIN report. These checks overlap. On Network_Detail the two direct links are NET_25M and NET_LINE_AN. Ten links use labels. One direct path can still be worse than a well-placed pair of endpoints. See the attached data for exact links.
* These observations cover a BETTY-specific adapter plus a working TraceForge checkout based on `8cacc34` with local changes. They do not establish that every behavior originates in the stock tool. Test both paths before changing global defaults.

## What changed in the BETTY example

Both versions use the same MAIN pin assignments and orderable parts. Seven A3 sheets moved to A4 and the FPGA moved from A1 to A2. All seven smaller A4 pages retain their parent interfaces. The filter example uses A3 portrait to make room for the previously hidden ratings. This is a useful counterexample to applying one paper format to every block.

| MAIN metric | Earlier export | Revised export |
| --- | ---: | ---: |
| Hidden passive rating findings | 352 | 0 |
| Blocks with missing source ratings | 100 | 0 |
| Nets connected by labels alone | 56 | 28 |
| Split signal paths | 52 | 45 |
| No clear facing route findings | 148 | 102 |
| Printed conflicts and wire crossings | 0 | 0 |
| Registered capacitors wired directly into converter, PHY and FPGA units | 0 | 108 |

The original and revised network pages both have zero crossings. On Network_Detail the total drawn wire length fell from 2,148 to 1,403 schematic mm and eight label-only nets became direct connections. By contrast, Playback0 grew from 646 to 866 schematic mm as wiring replaced isolated labels. Evaluate related endpoints, field legibility and the resulting drawing together. A shorter total wire length by itself would select the earlier DAC drawing.

At that stage the other 27 registered capacitors used labeled groups on their owners' sheets. That revision warranted a human review of the 28 label-only nets, the 45 split paths and the 17 children on the lower audio map. These results cover drawing readability. The designer deferred hardware validation.

## Follow-up from the designer on MAIN

**Start with the STM32.** The main complaint across these four sheets is the placement of decoupling capacitors. The designer also pointed out that oversized sheets and poor use of space make the circuitry hard to follow. The [four additional vector comparisons](supervisor-comparisons.pdf) show the specific examples. The earlier C1 measurements above describe the first comparison only.

| MAIN page | Problem to reproduce | What a reviewer should be able to do |
| --- | --- | --- |
| 37 · Control_1 | The STM32 supply units, remote bypass panel and isolated VCAP block compete with a large unused area on A2. | Read an actual ball number, follow the rail to its local capacitors, and distinguish repeated ball assignments from missing ones. Keep VCAP separate from the 27 bypass entries. Check all 225 balls, including unused I/O. |
| 38 · Control_2 | USB-C policy has small boxes for individual LDO capacitors, straps and pull-ups. A long wire loops around a nearly empty frame. | Trace each CC contact, both LDO returns, local VBUS, option straps and the I²C pull-ups at U5. Keep the cable pin order visible. |
| 54 · Inhibit_1 | Tall generic rectangles and stretches of empty space obscure the permission chain. | Trace the actual AND and inverter functions, the fault inputs, reset and the mute polarity. Find each bypass beside its named supply unit. Preserve every unused gate. |
| 33 · Headphones_2 | Inputs and feedback are split across several boxes around the headphone amplifier. | Follow either channel from the mute switch through its input and feedback network to J103. Find both amplifier rails and distinguish the zero-ohm jack return from the feedback resistors. |

The updated Studio output fits Control_1 on A3 and Control_2 on A4. Both other drawings use A3 portrait. All 135 scheduled bypass entries now belong to their IC drawing. These are proposed electrical associations. Never infer a verified loop inductance, package escape or ground return from proximity on the schematic.

**PCB models across every project** were also part of this review. Count physical footprint instances separately from schematic parts and holes. Resolve the STEP path from each project after relocation. Check the correct package and side, terminal registration, seating height, mating direction, mounting features and collisions. Show model provenance and distinguish approximate geometry from vendor CAD. Give a reason for any excluded part. Let reviewers open the board and select a capacitor by reference to find the same item on the schematic.

**Regression cases for EasyEDA imports** include the 34 numbered pads returned for the 40-contact U5 and the through-hole attribute on an all-SMD regulator. Keep the original MPN, LCSC ID, pad set and package description. An exact catalogue hit can still contain the wrong asset. Stage imports separately. Preserve existing author placement and flag incompatible parts before linking. A failed download, a missing asset and a failed dimension check should produce distinct results.


## W08 ground symbols on both ends of the cable

The designer found sideways ground symbols on [USB J2](../studio/USB/handoff/BETTY-USB.pdf). The mirrored [MAIN J108](../studio/MAIN/handoff/BETTY-MAIN.pdf#page=49) had the same problem. TraceForge’s schematic style rule 3 requires upright supplies and downward returns. Apply it after rotation, mirroring and final placement.

For this single-row connector, keep all contact numbers in order. Face the GND pins toward the free side and draw one vertical wire with junction dots down to SH and one downward GND symbol. Contact 8 is CHASSIS and needs its own downward symbol. Mirroring the body changes the side of the wire. It must preserve both the direction of each return and the cable pin numbers. On other circuits, prefer a short local return when a common wire would cut through signals.

Check both PDFs and the native wire graph. Removing a branch and substituting a net label can leave the same netlist while making the drawing harder to follow. [The project audit](../audit.py) checks the visible connections independently.

## Related project requirements

The designer also asked for a cost-conscious partition based on the enclosure and actual connector mechanics. Keep one project per independent board. For BETTY C1 these are MAIN, TOP, BOT, NET, HP and USB. Document their roles, dimensions, common coordinates, insertion faces, fastening, mounting holes, board-to-board cables and pin reversals. Keep the RF path as a cable to a secured bulkhead. Avoid adding a PCB solely for that cable. Keep the mechanical 3D views, board outline, main components, JLCPCB stackup information and fabrication comments consistent with each project. The PILOT main and joystick drawings were cited as examples of useful PCB notes.

These are related handoff requirements. Schematic authoring cannot by itself validate mechanical fit, exact footprints, stackup availability, routing or powered hardware. Keep those decisions open until separately verified.
