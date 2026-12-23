# BETTY enclosure and board fit

**Tablet recovery** · Select [Rear](../board-fit.html#rear) then WIFI SETUP. The switch and insulating plunger line up at X 29.0, down 51.9 mm in the outside rear view. SW1 is soldered to MAIN. Release at 5 seconds for hotspot access or 15 seconds for network defaults only. [Panel travel and tolerances](PACKAGING.md#panel-seating).

**[Open the interactive 3D assembly](../board-fit.html)** · [Download the mechanical STEP](../board-fit.step) · [Board dimensions](../tables/board-sizes.csv) · [Connector coordinates](../tables/board-connectors.csv) · [Mounting points](../tables/board-mounts.csv) · [Cable paths](../tables/board-cables.csv)

The new design proposes **seven custom boards** in the existing 238 × 140 × 80 mm enclosure. Both rear LINK sockets move onto MAIN. The headphone jack and level control share HP under the two USB-C ports. The front antenna fastens to the case. The [power bay](../board-fit.html#bay) takes a purchased MEAN WELL RPS-65-24 on an open carrier. Its board is part of the module. Open [Rear AC](../board-fit.html#ac) for the single switched C14. Allow additional depth for a C13 cord, LINK plugs and bends beyond D 142.25.

**One assembly covers the exterior and interior.** Choose [Enclosure](../board-fit.html#angle) to inspect the panel graphics, [Lid](../board-fit.html#lid) for the formed mark or [Inside](../board-fit.html) for all six boards. Panel cutting, board fabrication and cable orders remain on hold.

## Read the assembly

Select **CORE** and then **U1**, **U2** or **U6** to find the FPGA, supervisor or 8 MiB RAM. **Below** shows the underside. The [CORE board study](../../hardware/studio/CORE/README.md) supplies the positions of 76 packages, two arrays and four supports. Five relocated carrier components still use proposed positions. MAIN retains its pre-split reference drawing.

The [CORE coordinates](../../hardware/studio/CORE/locations.csv) start at the rear left. Convert to case millimetres with X = 111.5 + board x and D = 110 − board y. Seating heights are Y = 37.05 on top and 35.45 underneath. U6 now sits at X = 120, D = 82.5 and Y = 37.05. The [MAIN reference](../../hardware/studio/MAIN/locations.csv) uses X = 86 + board x and D = 132 − board y, with Y = 27.45 on top and 25.85 underneath. Package sizes and offsets come from the [measured models](../../hardware/studio/3dmodels/placements.csv). Header tails, solder, manufacturing tolerances and unplaced components remain outside this check.

1. Start with **Exploded** to see the two long jack boards, the CORE mezzanine, rear sockets on MAIN and the three small boards at the right. Exploded spacing is illustrative. **Inside** restores the fitted positions.
2. Choose **Front cluster** and then **Side**. The network jack sits beside the antenna and LED. Both USB-C ports share the middle shelf. The jack and level control share the bottom board.
3. Select a board and use **Show board dimensions**. Select a connector to highlight its location, read the mechanical reference point and see which way it faces. **Fixings** highlights the proposed mounting centres.
4. Return to **All boards**, select a cable, then choose **Below** or **Rear**. W03, W04, W08, W13 and W15 approach MAIN from below. **Case** shows the lower shell and handles. **Panels** fits the two loose plates. Drag to orbit, use the wheel to zoom and Shift-drag to pan.

[![Inside the revised mixer with cable paths and the seven board locations](../assets/board-view.png)](../board-fit.html)

## Plug clearance

[![Front plug gauges with the knob sweep in gold and both USB plugs in teal](../assets/access-view.png)](../board-fit.html#access)

Choose **Plug clearance** in the [interactive model](../board-fit.html#access). Teal rectangles show straight 18 × 12 mm housings. Gold outlines a 24 mm grip around the 12 mm cap. Blue circles represent Ø24 XLR barrels, Ø26 Ethernet, a Ø12 antenna base and a Ø16 headphone plug. These are trial dimensions. Test real plugs, fingers, latch travel, antenna motion and cable bends together on a physical mock-up.

The new 26.5 mm row pitch recovers 9.7 mm at the right edge of Main. Both computer ports are 46.82 mm below the top edge. The 21.5 mm centre spacing leaves 3.5 mm between housings. The right plug clears the grip by 2.18 mm and the headphone plug clears it by 1.5 mm. The nearest edge of the Ethernet reserve is 1.32 mm above the USB gauges.

| Straight housing per port | Between plugs | USB to grip | Assessment |
| --- | --- | --- | --- |
| 16 × 10 | 5.50 | 3.18 | Nominal fit |
| 18 × 12 | 3.50 | 2.18 | Review size |
| 20 × 14 | 1.50 | 1.18 | Under 1 mm elsewhere. Check tolerances. |
| 22 × 14 | −0.50 | 1.18 | Pair interferes |

[The regression test](../../scripts/mechanical/access.py) uses the same exported axes for every cable size. Two 22 mm wide plugs interfere with each other. An 18 mm tall plug at HOST intrudes 0.82 mm into the LEVEL grip allowance.

## Board schedule

All coordinates below are in **millimetres**. Looking at the front, X increases to the right, D increases toward the rear, and Y increases up from the exterior base. The STEP axes are X, Y and Z = −D. The 1.5 mm panel inner faces sit at D 4.75 and 135.25. For the outside rear view subtract X from 238. For a height measured down from either top edge subtract Y from 80.

| Board | Blank | X range | D range | Y range | What fixes its position |
| --- | --- | --- | --- | --- | --- |
| MAIN | 142 × 92 | 86–228 | 40–132 | 25.85–27.45 | Both rear LINK flanges and four supports |
| CORE | 72 × 54 | 111.5–183.5 | 56–110 | 35.45–37.05 | Two 300-contact arrays and four removable supports |
| TOP | 185.25 × 32 | 7.5–192.75 | 6–38 | 42.85–44.45 | F01–06 and Main L on top |
| BOT | 185.25 × 32 | 7.5–192.75 | 6–38 | 35.55–37.15 | F07–12 and Main R underneath |
| NET | 27.5 × 32.25 | 193.75–221.25 | 4.75–37 | 43.35–44.95 | Front NETWORK flange, latch up; front PCB edge at panel datum |
| USB | 38 × 26 | 193.5–231.5 | 6–32 | 30–31.6 | Side bracket supports both sockets |
| HP | 38 × 30 | 193.5–231.5 | 6–36 | 4.9–6.5 | Headphone ring and support behind the knob |

Every blank is 1.60 mm thick. Local u, v, normal start at the minimum corner. All seven boards use X, D, Y. The [coordinate register](../tables/board-connectors.csv) gives both frames. Panel axes and cable exit midpoints can lie outside a blank. They are mechanical references. For the proposed KiCad footprint origins, faces and drills, see the [placement guide](../../hardware/docs/PCB.md).

## Board partition

**Rear sockets on MAIN.** The rear centres are 40 mm above the base. Subtracting 12.55 mm to the seating face places the top of MAIN at 27.45. Extending MAIN 2 mm toward the rear replaces a 62 × 33 carrier and two plug-to-plug assemblies. The trade is a taller support set and a tighter service sequence. A rear jack replacement now requires access to MAIN.

**Keep the two long rows separate.** The inward faces have 5.70 mm between them. Main L and R tail tips leave only 1.80 mm. Their jacks are horizontal and the lower row is inverted. Both blanks can use the same perimeter fixture. Rotating a populated row also moves the fixed output to the opposite end. Keep TOP and BOT distinguishable. The right edge moves left 1 mm so it stops short of the front cluster.

**Pair the headphone controls.** Orient NRJ6HF with its pins down. Seat RV1 on the same board using the same nominal 6.5 mm shaft height. W03 carries audio and W04 carries the level reference, wiper and return to MAIN. Check pot alignment, solder projection and load on the jack ring. The USB shelf can move independently.

**Keep NET and USB independent.** Their upper faces are 13.35 mm apart. Allow a 10.7 mm square behind the left port for the bridge study. The C1 electrical export still needs the new port, board changes, verified high-speed controller and connector design.

**Cost comparison** · [CORE](../../hardware/controller/README.md) concentrates the BGA escape and memories on 3,888 mm². The seven blanks total 31,772 mm². Price the extra assembly, contacts and retention against the saving on MAIN layer count. Verify the 8 mm separation and both connector registrations before quoting a production stack.

## Panel and retention

| Position | X from front left | Y above base | Facing and restraint |
| --- | --- | --- | --- |
| F01–06 and F07–12 | 20.5 + 26.5 × column, columns 0–5 | 57 and 23 | [NCJ6FA-H](https://www.neutrik.com/en/product/ncj6fa-h) toward front. Bottom row turns 180°. Two diagonal screws each. |
| Main L and R | 179.5 | 57 and 23 | [NC3MAH](https://www.neutrik.com/en/product/nc3mah) follows the same orientation as its row. |
| RF | 226.5 | 69 | Bulkhead with panel nut. Provide anti-rotation and strain relief. No RF carrier. |
| NETWORK | 207.25 | 57.5 | [NE8FBH-M-Gb](https://www.neutrik.com/en/product/ne8fbh-m-gb) upright with two flange screws. |
| COMPUTER | 202 | 33.18 | Left USB-C. USB 3.0 DAW audio and PD input. Trial opening 10.2 × 4.7. |
| HOST | 223.5 | 33.18 | Right USB-C. STM32 accessories and AC-powered charging. Same trial opening. |
| LEVEL | 223.5 | 13 | Shaft forward. Support behind RV1 at X 223.5, D 20. |
| PHONES | 202 | 13 | Pins down. Secure with [NRJ-NUT-MK](https://www.neutrik.com/en/product/nrj-nut-mk). |
| LINK A and B | 132 and 100 | 40 | [NE8FDH-M-Gb](https://www.neutrik.com/en/product/ne8fdh-m-gb) toward rear. From outside rear left A is 106, B is 138. Flanges leave a 6 mm gap. |
| IEC and local rocker | 48 | 40 | Rear exterior (190,40). SCHURTER KEB2 4302.2002 snap-in study. |

**MAIN supports.** Trial Ø3.3 holes on Ø5 posts at (X,D) = (91,45), (225.3,52), (91,98) and (223,125). H2 at PCB (139.3, 80) leaves 1.05 mm of laminate to the right edge. Check the 0.45 mm nominal gap between the W08 tail and P2 against cable width, post tolerance and assembly travel. Verify head overhang, support strength and screw retention before fixing the diameter. From the 2.5 mm floor to the underside, the posts are 23.35 mm tall. The right front position clears the USB lead. The left rear post moves forward of LINK B. The 5.6 mm deep rear recesses occupy X 86–94.5 and X 119–126.5 under the low flange screws. The rear jack drawing dimensions start behind the 2 mm flange. Its locating pins are at D 130.19 and 121.295. Check actual hardware length and post tolerances before fixing the outline.

**USB-C mounting.** Both ports face forward. Axes lie 8.5 and 30 mm from the left edge of the USB board and 1.58 mm above its top. Check the shell anchors and complete insertion through the recessed front. Neither the trial openings nor the bridge envelope define a production footprint.

**USB saddle.** A 1 mm side bracket supports both sockets. Trial Ø2.3 holes are centred at (196.5,20) and (228.5,26.5) in X,D. The arms clear the W08 header underneath. Check side fasteners, insertion loads and removal order.

## STATUS and W14

The [front view](../assets/front-view.png) shows the captive 5 mm RGB lens at X 226.5, 29 down, 18 mm below the Wi-Fi fitting. The trial opening is Ø5.2. W14 connects directly to MAIN J114 without a separate board.

The [nominal gaps](../tables/board-gaps.csv) in the portable model are 9.994 mm to the antenna hardware and 3.25 mm to NETWORK. W14 stays at least 9.53 mm from W05 and 14.38 mm from W10 in the guide paths.

## Routes through the case

[![The three-board front cluster with three horizontal shelves and the shared headphone board](../assets/cluster-view.png)](../board-fit.html)

The route lengths below follow the illustrated guide paths between exits. They exclude insertion depth, bend allowance, assembly slack and strain relief. Use the [cable coordinate file](../tables/board-cables.csv) to reproduce the paths. The wire bundles and housings are approximate envelopes. W06 and W07 retire with the LINK carrier.

| Lead | Starting end | MAIN end | Guide | Assembly detail |
| --- | --- | --- | --- | --- |
| W01 | TOP rear edge | Top face at X 119 | 34.7 | 20.5 mm wide flex drops 17 mm. TOP pin 1 reaches MAIN pin 40. Pre-fit before the lid. |
| W02 | BOT rear edge | Top face at X 157 | 29.2 | Same width, drops 6.1 mm. BOT pin 1 reaches MAIN pin 1. Fit the lower latch before the row goes in. |
| W03 | HP rear-facing, X 202 | Underside at X 192 | 32.8 | Fit the side-entry plug before closing the shelf. |
| W04 | HP top at X 223.5 | Underside at X 217.5 | 69.7 | Fit before USB. Pass outside P2 and below W13. |
| W05 | NET top at X 207.25 | Top face at X 212 | 75.5 | Lift above the service space. |
| W08 | USB underside at D 31.05 | MAIN underside at D 59.6 | 29.7 | X 213.25. Recheck contact faces, pin order and flex bend. |
| W13 | USB J4 input pair, X 224.6 | Underside J113 at X 198.5 | 91.6 | Clamp the pair, then turn around the right edge of MAIN. |
| W15 | USB J6 HOST pair, X 201.5 | Underside J115 at X 178.5 | 69.6 | Proposed path under the front edge of MAIN. Check the wire bend under the housing. |
| W14 | Front STATUS at X 226.5 | MAIN J114 at X 223 | 66.9 | Insulate and strain-relieve the pixel leads. |
| W09 | RPS-65-24 CN2 | J109, top face at X 98 | 50.4 | Isolated 24 V. Trial 4-position VH to 2-position VH. Verify the termination, cable bend and service length. |
| W10 | Panel bulkhead | Top access near X 187 | 112.7 | Direct coax lead above NET. Allow for the actual bulkhead tail, clip and module socket. |
| W11 | 5 V exhaust | J110, top face at X 93.81 | 125.3 | Four wires. Keep clear of blades and retain in the low voltage space. |
| W12 | Insulated inlet probe | J111, top face at X 107 | 72.1 | Passive NTC. Check the clip against the real air stream. |

**W13 and W15 power pairs.** W13 brings power in from COMPUTER. W15 provides HOST power only when AC is available and the controller grants it. The [W15 connector proposal](../../hardware/docs/USB-REVIEW.md) reserves a three-position housing with an empty third cavity. Its centre is at X 178.5, depth 68.0 mm. Leave both feeds disconnected pending verification. Verify polarity against the electrical design and the new USB board origin. Check the clamp, insulation, connector derating and temperature rise. W08 carries signals only.

**Mechanical candidates.** The [FH12-40S-0.5SH(92) manufacturer page](https://www.hirose.com/en/product/p/CL0586-0527-7-92) lists its replacement. The model reserves 24.1 × 6.5 × 2 mm for the [FH12-40S-0.5SH(55)](https://www.hirose.com/en/product/p/CL0586-0527-7-55). The depth is a planning allowance. Confirm the open actuator sweep. W04, W05 and W14 use [JST ZH](https://www.jst-mfg.com/product/pdf/eng/eZH.pdf) family envelopes. Check mated plugs, wire exits and vendor drawings. The proposed W09 [VH](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf) location and W10 module seat are provisional. This is a mechanical comparison only.

## Trial assembly sequence

1. Test the two LINK sockets in a loose rear plate. Trial-fit MAIN on all four posts with the plate still adjustable. Check the two bottom flange fixings against the edge recesses. Align the flanges before tightening.
2. Bench-fit the upper and lower jack rows to the loose front panel. Test opposing pin projection and the release tabs. Attach the two flat tails while both row latches are reachable.
3. Prepare the front cluster outside the shell. Seat PHONES with its retaining ring loose. Fit the level knob last. Check the side bracket against PHONES, then fit NET above the shelf. Confirm the wire paths with the real mating housings.
4. With the panels still free, connect W03, W04, W08, W13 and W15 from below before lowering MAIN. Check both sides of P2, then bring the front and rear plates into their grooves together. A fixture may be necessary. Test whether this motion works with production-length cables.
5. Secure the side bracket and panel hardware, then attach the top-accessible tails, NET lead and antenna lead. Recheck latch access and knob travel. Check the supply carrier, fan access and W09 with an inert fit model. Leave all mains wiring out.

## Clearances and outstanding decisions

The portable [STEP](../board-fit.step) and viewer use project-created bodies and grouped terminal windows. The [gap report](../tables/board-gaps.csv) gives shortest 3D distances between the named objects. The [panel report](../tables/board-seats.csv) measures sample seats on those simplified shapes. The private supplier comparison uses the local manufacturer solids for the Neutrik connectors and retains the same control, USB, bracket and cable approximations.

| Constraint | Nominal gap | Check before accepting the arrangement |
| --- | --- | --- |
| W04 to P2 | 1.246 mm | Include loom diameter and wall retention. |
| W08 to P2 | 1.20 mm | Test cable jacket, strain relief and post fastener. |
| TOP to NET | 1.00 mm | Check edge tolerances, flange seating and assembly order. |
| W08 to MAIN | 1.00 mm | Check flex bend and clearance at the leading edge. |
| W15 to USB blank | 0.881 | Check the HOST bend and assembly tolerance. |
| W13 to USB blank | 1.14 | Check the captive pair and its bend. |
| Opposing Main L/R pin tips | 1.80 mm | Include solder, projection differences and board tolerances. |
| Right wall and carriers | 1 mm from USB and HP to X 232.5 planning limit | Check side plates and bracket fastening. |

**Panel seats remain open.** There were no unexpected solid overlaps in the interior checks. The separate seating test found the following local intersections in the supplier models. The public viewer uses simplified bodies that omit these features.

| Sample | Depth into trial plate | Contact volume |
| --- | --- | --- |
| [NCJ6FA-H](../README.md#connector-checks), both orientations | 0.245 mm | about 0.013 mm³ per jack |
| [NC3MAH](../README.md#connector-checks), both orientations | 0.507 mm | about 0.065 mm³ per jack |
| [NETWORK](PACKAGING.md#panel-seating), NE8FBH-M-Gb | 0.611 mm | 0.292 mm³ |
| LINK A, NE8FDH-M-Gb and PHONES, NRJ6HF | No measurable intersection | 0 mm³ |

The closest NETWORK to USB shell spacing measures 8.5 mm in the supplier study. The upper and lower combo jack tips have 1.884 mm between them. Main L and R set the smaller 1.80 mm limit. Include solder and terminal variation.

The fit test checks occupied volumes in the assembled position. It treats mating endpoints, details of a single part and original enclosure or bay joints separately. It does not simulate assembly travel, insertion force, thread clearance, wire fatigue, connector ratings, component population or temperature. The pressed lid locally reduces interior height to 76.9 mm over the central area. The power envelope remains unapproved.

## Reproduce the study

Use the mechanical Python environment with CadQuery and Node. Run one command at a time from the repository root.

- `python -B scripts/mechanical/board_fit.py` rebuilds the portable STEP, viewer and schedules from the same mechanical data. It also updates the panel artwork, DXF and board plan. The browser reads its meshes from the HTML offline.
- `python -B scripts/mechanical/board_fit.py --vendor --check` repeats the tests with the local [supplier files](../README.md). Reports go to the ignored vendor directory. Omit `--check` to also write a private supplier STEP.
- `python -B scripts/mechanical/access.py` checks simultaneous plug access, including oversize housings.
- `python -B scripts/mechanical/check_board_view.py` exercises all viewer modes offline and refreshes the guide images. Rebuild the [handbook](../../scripts/handbook/README.md) after changing the model.
