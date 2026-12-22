# BETTY · STEP models and placement review

Open a board from its KiCad project, then use **View → 3D Viewer**. Keep the project directories together with this shared `3dmodels` directory. Each placed electrical footprint links one STEP through `${KIPRJMOD}/../3dmodels/`. Local project copies keep the models available offline.

[C2 CORE](../CORE/README.md) has [78 electrical placements and four holes](../CORE/locations.csv). J401 and J402 use keyed mated envelopes. The matching sockets use the remaining 5 mm of the nominal gap on MAIN. Treat these simplified solids as space reservations. The U62 and U88 envelopes are available for placement. The [source drawings](../../../third_party/board_reference/README.md) and [model manifest](index.json) distinguish package dimensions from supplier solids. The following C1 register still describes the unsplit MAIN, so its component count includes the parts moving to CORE.

[Placement register](placements.csv) · [STM32 pad distances](stm32.csv) · [HyperRAM pad distances](hyperram.csv) · [Schematic parts awaiting placement](unplaced.csv) · [Model names, sources and SHA-256](index.json) · [Board guide](../../docs/PCB.md)

## C1 reference placements

| PCB | Electrical parts with models | Mechanical holes | Inspection focus |
| --- | ---: | ---: | --- |
| MAIN | 147 of 1,618 | 4 | SW1 plunger, rear flanges, service area, radio socket, underside power components |
| TOP | 8 of 8 | 0 | Six combination jacks, left main output and FFC on the front |
| BOT | 8 of 8 | 0 | Opposing jack row and FFC on the back |
| HP | 2 of 2 | 0 | Horizontal jack on the back, PH cable on the front |
| USB | 8 of 9 | 2 | USB-C opening, underside shaft, cables and stud clearances |
| NET | 2 of 2 | 0 | Panel connector, locator posts and nine-contact harness |

The placement study covers 175 placements and 44 distinct STEP files. Six mounting holes are empty laminate features. The counts describe the preserved PCB files only. Reconcile the [C3 board split and USB parts](../../controller/README.md) before using these models for clearance checks. External leads, plugs, nuts and fasteners are outside these component models.

## Findings from the saved boards

The [interactive board review](../models.html) includes eight KiCad renders, underside maps for U1, U2 and U6 and a searchable register. All 175 instances resolved to visible STEP models. They comprise 18 transformed vendor parts, 136 KiCad package models and 21 simplified envelopes. The geometric check covered 2,483 numbered lands, including duplicated pad numbers. It found no component pair on an individual PCB with more than 0.001 mm³ of intersecting material. This result only covers the solids currently placed.

**Keep J7 on TOP and BOT open for fit review.** The [model check](../../../scripts/hardware/check_models.py) verifies all six hole positions from both mounting faces. At depths of 0.05, 0.30, 0.75, 1.20 and 1.57 mm below the mounting face the NC3MAH STEP terminal at pin 3 spans 1.60 mm. The [Neutrik drill drawing](../../../mechanical/vendor/NC3MAH.pdf) calls for 1.2 mm on the centre contact, as does the KiCad pattern. The other two XLR signal contacts use 1.6 mm holes. Both boards retain the recommended drill. Check the actual tail profile, insertion compliance, finished hole tolerance and supplier revision before fabrication. The model is registered to the panel and other contacts. Moving the connector cannot resolve a diameter discrepancy.

At J108 on MAIN and J2 on USB the FH41 envelope includes the 30 signal contacts, six shield tails and two side tabs. The cable enters from positive local Y in KiCad. The [four transceiver capacitor sites](gtp.csv) are projected onto U1 on MAIN. The [board check](../../../scripts/hardware/check_boards.py) also compares the unpopulated USB router outline with the surrounding pads and solids. See the [measured gaps](../../docs/PCB.md) before designing the escape. For Y5 the package model has a continuous body at the contact plane. The separate [board check](../../../scripts/hardware/check_boards.py) compares all four copper pads against the [ASV drawing, page 4](https://abracon.com/Oscillators/ASV.pdf#page=4). Pad centres span 5.08 × 4.00 mm. The 1.80 × 2.00 mm lands are mirrored for the underside and checked for pin order and net assignment. The STEP cannot independently confirm the four tails.

Under U6, the [four supply checks](hyperram.csv) pair C589–C592 with B4, D1, E4 and B4. C592 shares B4 as local bulk capacitance. Check actual copper loops separately.

Under U2, all 30 supply pads point towards their proposed balls. The projected distances run from 0.410 to 5.528 mm with a mean of 2.584 mm. Review C548 and C553 first. These larger capacitors occupy outer sites. The group references sit on B.Fab to keep the silkscreen clear. Manufacturer, MPN and datasheet remain in the selectable footprint properties.


## How to read the evidence

* **Neutrik** uses the five original STEP files under `mechanical/vendor`. The project copies contain their solids, rigidly transformed into each footprint frame. The flange or jack axis uses the enclosure datum. KiCad applies the instance rotation and board side once. Drafting curves outside the solids are omitted. Check the [panel datums](../../../mechanical/tables/board-connectors.csv).
* **KiCad** uses unmodified KiCad 10 STEP files. Retain the original headers, authorship and license notices in each file. The generic 484-ball model matches the 23 mm square, 22 × 22 grid at 1 mm pitch of the FPGA footprint. U243 uses a 3 × 3 mm VSON package with a 1.65 × 2.4 mm exposed pad. U246 uses the VSSOP package on the project’s TI DCU0008A lands. These package representations do not establish exact order-code heights.
* **Envelope** marks a simplified model built from package dimensions and pad coordinates. These models show terminal positions, major dimensions and mating direction. They omit details such as molded keys, latches, internal structure and exact manufacturing tolerances. Replace with supplier CAD before relying on these surfaces for interference, panel cutouts or enclosure release.

| Simplified models | Reference for final verification |
| --- | --- |
| BTY-W13-20AWG and 436500215 | Captive wire ends and Micro-Fit header envelopes. Check actual insulation shape, strain relief, underside latch and mating space. |
| B3B-ZR, B9B-ZR, S3B-PH-SM4-TB and B2P-VH | JST [ZH](https://www.jst-mfg.com/product/pdf/eng/eZH.pdf), [PH](https://www.jst-mfg.com/product/pdf/eng/ePH.pdf) and [VH](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf). Review header variant, plug insertion and latch travel. |
| S27KS0642GABHI020 | [Infineon 64 Mbit HyperRAM](https://www.infineon.com/part/S27KS0642GABHI020). Confirm the 24-ball pattern, orientation and height with supplier CAD. |
| STM32H7S3L8H6 | [ST DS14359, TFBGA225](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf). The model has 225 ball sites and an A1 marking. |
| ESP32-C5-MINI-1U-N4 | [Espressif figures 10-2 and 11-2](https://documentation.espressif.com/esp32-c5-mini-1_mini-1u_datasheet_en.pdf#page=53). Envelope only. Verify the MHF IV cable and vertical clearance. |
| LMK03328RHSR and TMUX7412FRRPR | TI [LMK03328](https://www.ti.com/lit/ds/symlink/lmk03328.pdf) and [TMUX7412F](https://www.ti.com/lit/ds/symlink/tmux7412f.pdf). Keep their exposed lands distinct. |
| CS5308P-DN and CS4308P-DN | Cirrus [ADC](https://statics.cirrus.com/pubs/proDatasheet/CS5308P_Datasheet.pdf) and [DAC](https://statics.cirrus.com/pubs/proDatasheet/CS4308P_DS1317A3.pdf). Both use 0.4 mm pitch. Their exposed pads differ. |
| PTV09A-7020F-B103 | [Bourns side mount, page 3](../../../mechanical/vendor/ptv09.pdf). Check shaft option, stop rotation and clip slots against a sample. |

## What the geometry checks mean

The last placement export carries four footprint-relative extents in millimetres. The left, right, top and bottom values already include the side and rotation. The [case viewer](../../../mechanical/board-fit.html) places those envelopes on MAIN using the board origin and face. It shows connector mating volumes separately. The [native renders](../models.html) show more detail on each PCB.

The [model checker](../../../scripts/hardware/check_models.py) opens each native PCB, matches the reference, face, STEP path and digest, then imports the solids. It compares numbered pads to nearby model sections at 0.04 mm above the seating plane for SMT (0.01 mm for the thin 0603, RGZ and DRC contacts) and 0.75 mm below it for through-hole contacts. The offset column compares the pad centre to the nearest section bounding-box centre. SMT feet may legitimately be shorter than their lands. Contact numbers, plating, annular rings and solder coverage require independent review. Potential overlaps of component bounding boxes on the same PCB trigger solid intersections, including opposite faces. The checker does not test the enclosure, inserted plugs, board-to-board collisions or assembly tolerances.

The [STM32 table](stm32.csv) measures straight-line XY distance from pad 1 to a proposed U2 ball. Of the 30 U2 bypass assignments in the [bypass schedule](../../source/bypass.csv), 27 have locations. C772 and C773 at U2.L8 and C774 at U2.C1 still need placement. Three additional VCAP references use representative balls on the shared rail. All 30 capacitors sit on B.Cu and are movable. **C555 needs orientation review.** Its 1 µF target is VREF+ at K5. The ground pad is 2.179 mm from K5 and the supply pad is 2.460 mm away. The strict geometry check reports this after writing the tables. The [model viewer](../models.html) marks this part in amber. Distance excludes via depth and copper path. Review fan-out, return paths and the device supply configuration before routing.

## Repeating the checks

Use the saved boards and [published checks](../../README.md#local-authoring-and-published-checks). The PCB check verifies one visible model per placed component and checks its digest. For the geometric checks use a separate Python environment with CadQuery and sexpdata. From the repository root, write a separate comparison report.

```powershell
python -B scripts/hardware/check_models.py hardware/studio fpga/build/step-check
```

Compare the report against the published tables before changing models. STEP timestamps can change the file digest. Review changed geometry before promoting a replacement.
