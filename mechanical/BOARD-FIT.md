# BETTY enclosure and board fit

**Tablet recovery** · Select [Rear](board-fit.html#rear) then WIFI SETUP. The switch and insulating plunger line up at X 29.0, down 51.9 mm in the outside rear view. SW1 is soldered to MAIN. Release at 5 seconds for hotspot access or 15 seconds for network defaults only. [Panel travel and tolerances](PACKAGING.md#panel-seating).

**[Open the interactive 3D assembly](board-fit.html)** · [Download the mechanical STEP](board-fit.step) · [Board dimensions](board-sizes.csv) · [Connector coordinates](board-connectors.csv) · [Mounting points](board-mounts.csv) · [Cable paths](board-cables.csv)

C1 proposes **six custom boards** in the existing 238 × 140 × 80 mm enclosure. Both rear LINK sockets move onto MAIN. The level knob shares the USB shelf. The front antenna fastens to the case. The [power bay](board-fit.html#bay) takes a purchased MEAN WELL RPS-65-24 on an open carrier. Its board is part of the module. Open [Rear AC](board-fit.html#ac) for the single switched C14. Allow additional depth for a C13 cord, LINK plugs and bends beyond D 142.25.

**One assembly covers the exterior and interior.** Choose [Enclosure](board-fit.html#angle) to inspect the panel graphics, [Lid](board-fit.html#lid) for the formed mark or [Inside](board-fit.html) for all six boards. Panel cutting, board fabrication and cable orders remain on hold.

## Read the assembly

Select **MAIN** and then **U1**, **U2** or **U6** to find the FPGA, supervisor or 8 MiB RAM. Click a package to see the part number, board face, height and footprint origin. **Below** shows the underside capacitors. The **MAIN parts** layer toggles the movable components. Open the [native board renders](../hardware/studio/models.html) for the corresponding package shapes and supply pad measurements.

The [MAIN coordinate file](../hardware/studio/MAIN/locations.csv) measures right and down from the rear left of the board. In the case, X = 86 + board x and D = 132 − board y. The front seating plane is Y = 27.45 mm and the back is Y = 25.85 mm. This puts the U6 origin at X = 141.8, D = 100 and Y = 27.45 mm. The assembly uses the rotated [package bounds](../hardware/studio/3dmodels/placements.csv) from each model. Header tails, solder, manufacturing tolerances and the 1,456 unplaced MAIN parts remain outside this check.

1. Start with **Exploded** to see the two long jack boards, the rear sockets on MAIN and the three small boards at the right. Exploded spacing is illustrative. **Inside** restores the fitted positions.
2. Choose **Front cluster** and then **Side**. The network jack sits on its own shelf. USB sits on the upper face of the next shelf with the level control below. The headphone jack pins turn toward the right wall.
3. Select a board and use **Show board dimensions**. Select a connector to highlight its location, read the mechanical reference point and see which way it faces. **Fixings** highlights the proposed mounting centres.
4. Return to **All boards**, select a cable, then choose **Below** or **Rear**. W03, W04, W08 and W13 approach MAIN from below. **Case** shows the lower shell and handles. **Panels** fits the two loose plates. Drag to orbit, use the wheel to zoom and Shift-drag to pan.

[![Inside the revised mixer with cable paths and the six board locations](board-view.png)](board-fit.html)

## Board schedule

All coordinates below are in **millimetres**. Looking at the front, X increases to the right, D increases toward the rear, and Y increases up from the exterior base. The STEP axes are X, Y and Z = −D. The 1.5 mm panel inner faces sit at D 4.75 and 135.25. For the outside rear view subtract X from 238. For a height measured down from either top edge subtract Y from 80.

| Board | Blank | X range | D range | Y range | What fixes its position |
| --- | --- | --- | --- | --- | --- |
| MAIN | 142 × 92 | 86–228 | 40–132 | 25.85–27.45 | Both rear LINK flanges and four supports |
| TOP | 195 × 32 | 7.5–202.5 | 6–38 | 42.85–44.45 | F01–06 and Main L on the upper face |
| BOT | 195 × 32 | 7.5–202.5 | 6–38 | 35.55–37.15 | F07–12 and Main R on the lower face |
| NET | 28 × 30.4 | 203.5–231.5 | 6.6–37 | 31.85–33.45 | Front NETWORK flange, latch up |
| USB | 28.85 × 32 | 203.5–232.35 | 6–38 | 22–23.60 | Side bracket supports USB and LEVEL |
| HP | 30 × 16.2 | 216.25–217.85 | 6–36 | 3.9–20.1 | PHONES panel ring, vertical board |

Every blank is 1.60 mm thick. Local u, v, normal start at the minimum corner. The HP axes are D, Y, X. All the others use X, D, Y. The [coordinate register](board-connectors.csv) gives both frames. Panel axes and cable exit midpoints can lie outside a blank. They are mechanical references. For the proposed KiCad footprint origins, faces and drills, see the [placement guide](../hardware/PCB.md).

## Why these six

**Rear sockets on MAIN.** The rear centres are 40 mm above the base. Subtracting 12.55 mm to the seating face places the top of MAIN at 27.45. Extending MAIN 2 mm toward the rear replaces a 62 × 33 carrier and two plug-to-plug assemblies. The trade is a taller support set and a tighter service sequence. A rear jack replacement now requires access to MAIN.

**Keep the two long rows separate.** The inward faces have 5.70 mm between them. Main L and R tail tips leave only 1.80 mm. Their jacks are horizontal and the lower row is inverted. Both blanks can use the same perimeter fixture. Rotating a populated row also moves the fixed output to the opposite end. Keep TOP and BOT distinguishable. The right edge moves left 1 mm so it stops short of the front cluster.

**Combine USB and LEVEL.** Keep the existing panel centres and bracket holes. A 10 mm extension toward MAIN accommodates the W08 exit and the JHL8440 volume. The [FH41 tail](https://www.hirose.com/en/product/p/CL0580-2218-5-05) moves PCIe across the gap. Retain USB4 pairs on the front board. Confirm connector travel, bracket and cable fit before routing. The [Bourns PTV09A-7 side-mount drawing](https://www.bourns.com/data/global/pdfs/ptv09.pdf#page=3) puts the shaft 6.5 mm off the board. Keeping the original shaft at Y 15.50 places the underside at 22.00. Add 1.60 mm for the board and 1.58 mm for the [Amphenol receptacle](https://www.amphenol-cs.com/product/12401610e42a.html) to get **Y 25.18**. The artwork and DXF centre are 54.82 mm below the rim. The USB plug allowance extends 0.68 mm into the NETWORK reserve. Test both plugs and latch travel together. Check the PTV09A-7020F-B103 option, sleeve, cap engagement and orderability before freezing this arrangement. This sleeve needs a supporting bracket.

**Keep NET and HP independent.** The network jack seating plane is 9.85 mm higher than the USB seating plane. Moving the socket to a shared flat shelf would move a panel opening or require a different jack. The [NRJ6HF](https://www.neutrik.com/en/product/nrj6hf) has horizontal board terminals rotated toward the side wall in this stack. Its vertical board fits underneath USB. A solder-lug jack could eliminate HP. Recheck the panel opening, retention and harness labour before changing parts.

**Cost comparison.** The eight comparable B2 signal boards used 29,221.4 mm² of rectangular blanks. These six use 27,804.4 mm², down 1,417.0 mm² or **4.8%**. Both totals exclude the supply bay and the retired RF blank. The LINK change removes four internal connector ends and two harnesses. Sharing USB and LEVEL removes one board identity while keeping the two leads separate. Ask for separate quotes for the larger MAIN, taller posts, shared row tooling, bracket, second-side assembly and harness labour. Bare area alone cannot predict unit cost.

## Panel and retention

| Position | X from front left | Y above base | Facing and restraint |
| --- | --- | --- | --- |
| F01–06 and F07–12 | 21.2 + 28 × column, columns 0–5 | 57 and 23 | [NCJ6FA-H](https://www.neutrik.com/en/product/ncj6fa-h) toward front. Bottom row turns 180°. Two diagonal screws each. |
| Main L and R | 189.2 | 57 and 23 | [NC3MAH](https://www.neutrik.com/en/product/nc3mah) follows the same orientation as its row. |
| RF | 210.5 | 69.5 | Bulkhead with panel nut. Provide anti-rotation and strain relief. No RF carrier. |
| NETWORK | 217.5 | 46 | [NE8FBH-M-Gb](https://www.neutrik.com/en/product/ne8fbh-m-gb) upright with two flange screws. |
| USB-C | 210.5 | 25.18 | Upper face. Check the plug collar through a trial 10.2 × 4.7 opening. Exterior centre is 54.82 down. |
| LEVEL | 225.5 | 15.5 | Shaft forward. Inverted control with 11.5 mm cap envelope. Check torque into the bracket. |
| PHONES | 209.75 | 10.75 | Turn jack 90° and secure with [NRJ-NUT-MK](https://www.neutrik.com/en/product/nrj-nut-mk). |
| LINK A and B | 132 and 100 | 40 | [NE8FDH-M-Gb](https://www.neutrik.com/en/product/ne8fdh-m-gb) toward rear. From outside rear left A is 106, B is 138. Flanges leave a 6 mm gap. |
| IEC and local rocker | 48 | 40 | Rear exterior (190,40). SCHURTER KEB2 4302.2002 snap-in study. |

**MAIN supports.** Trial Ø3.3 holes on Ø5 posts at (X,D) = (91,45), (225.3,52), (91,98) and (223,125). H2 at PCB (139.3, 80) leaves 1.05 mm of laminate to the right edge. Check the 0.45 mm nominal gap between the W08 tail and P2 against cable width, post tolerance and assembly travel. Verify head overhang, support strength and screw retention before fixing the diameter. From the 2.5 mm floor to the underside, the posts are 23.35 mm tall. The right front position clears the USB lead. The left rear post moves forward of LINK B. The 5.6 mm deep rear recesses occupy X 86–94.5 and X 119–126.5 under the low flange screws. The rear jack drawing dimensions start behind the 2 mm flange. Its locating pins are at D 130.19 and 121.295. Check actual hardware length and post tolerances before fixing the outline.

**USB-C mounting.** On the 28.85 × 32 mm board J1 is at (7, 27.61) mm with no rotation. The two pegs lie 8.75 mm from the front edge. The component-side copper keepout is 7.50 × 6.80 mm and runs to that edge. The PCB check compares the contact and shell positions with [Amphenol drawing 12401610 revision C, sheet 2](https://cdn.amphenol-cs.com/media/wysiwyg/files/drawing/c12401610_c.pdf#page=2). Confirm the plug collar, recess and retention on a sample.

**USB saddle.** The 1 mm bracket has two arms below the board. Stud centres are (206.25,19.25) and (228.5,26.5) with trial Ø2.3 holes and Ø3.6 heads. The USB blank grew 0.85 mm to clear the LEVEL mounting slots. Two side fasteners face the right wall at D 11 and 25, Y 15. The long arm steps forward to D 17.5 at X 216, clear of the W04 header. The arms project 30.75 mm and 8.5 mm from the inside of the bracket to their free ends. Check bend radius, captive-stud hardware, side joint intrusion and tool access beside the control. The model omits the supplier's side joint plates. Use the [mounting schedule](board-mounts.csv) for all 46 trial centres.

## STATUS and W14

The [front view](front-view.png) shows a 5 mm diffused addressable RGB LED with a captive rear retainer. Trial bore Ø5.2 at X 226.5, 10.5 down from the top. The inner face is at D 4.75, Y 69.5 up. The 7 mm holder and sleeved splice extend to D 16.75. The retainer and lens are envelopes. Prove tolerance, retention, antenna sweep, insulation, cable pull and readability in the assembled panel before machining.

The [nominal gaps](board-gaps.csv) are 8.25 mm to the SMA hardware and 6.56 mm to NETWORK. The 3 mm loom passes 13.6 mm from W10 and 6.372 mm from W05. The proposed MAIN top entry at X 223, D 72 clears the service envelope by 1.5 mm. That corresponds to PCB X 137, Y 60. Reserve space for latch access and a clip. J114 uses B3B-ZR and U2 PA8 feeds the level buffer. See [electrical checks and the status key](../docs/architecture/HOST-TRANSPORT.md#front-status-lamp).

## Routes through the case

[![The three-board front cluster with side bracket and vertical headphone board](cluster-view.png)](board-fit.html)

The route lengths below follow the illustrated guide paths between exits. They exclude insertion depth, bend allowance, assembly slack and strain relief. Use the [cable coordinate file](board-cables.csv) to reproduce the paths. The wire bundles and housings are approximate envelopes. W06 and W07 retire with the LINK carrier.

| Lead | Starting end | MAIN end | Guide | Assembly detail |
| --- | --- | --- | --- | --- |
| W01 | TOP rear edge | Top face at X 119 | 34.7 | 20.5 mm wide flex drops 17 mm. TOP pin 1 reaches MAIN pin 40. Pre-fit before the lid. |
| W02 | BOT rear edge | Top face at X 157 | 29.2 | Same width, drops 6.1 mm. BOT pin 1 reaches MAIN pin 1. Fit the lower latch before the row goes in. |
| W03 | HP right face, exits rearward | Underside at X 192 | 46.9 | [JST PH](https://www.jst-mfg.com/product/pdf/eng/ePH.pdf) surface-mount side entry on HP, vertical under MAIN. Keep left of P2. |
| W04 | USB underside at X 226.5 | Underside at X 217.5 | 70.3 | Level lead drops between the bracket arms, then turns around the outside of P2. |
| W05 | NET top at X 217.5 | Top face at X 212 | 80.1 | Raise the lead first and pass above the grey 36 × 26 × 12 service volume. |
| W08 | USB top, rear-facing at D 37.05 | MAIN underside at D 59.6 | 22.6 | Shielded tail from X 214 with opposite contact faces. Confirm insertion and bend allowance. |
| W13 | USB J4 captive pair, X 222.25 | Underside J113 at X 198.5 | 87.4 | Pass below the NETWORK tails and around the right edge of MAIN. Clamp before bending. |
| W14 | Front STATUS at X 226.5 | MAIN J114 at X 223 | 73.4 | Insulate and strain-relieve the pixel leads. |
| W09 | RPS-65-24 CN2 | J109, top face at X 98 | 50.4 | Isolated 24 V. Trial 4-position VH to 2-position VH. Verify the termination, cable bend and service length. |
| W14 | STATUS rear sleeve | Top of MAIN, X 223 | 73.4 | One 5 V, data and return loom. Allow for strain relief, mating and panel removal. |
| W10 | Panel bulkhead | Top access near X 187 | 103.4 | Direct coax lead above NET. Allow for the actual bulkhead tail, clip and module socket. |
| W11 | 5 V exhaust | J110, top face at X 93.81 | 125.3 | Four wires. Keep clear of blades and retain in the low voltage space. |
| W12 | Insulated inlet probe | J111, top face at X 107 | 72.1 | Passive NTC. Check the clip against the real air stream. |

**W13 power pair.** USB J4 pin 1 at board coordinates (18.75, 12.10) mm is VBUS. Pin 2 at (18.75, 16.70) mm is the return. A clamped captive pair runs below the NETWORK tails, around the right edge of MAIN, then underneath it to the keyed two-way Micro-Fit. The 3.8 mm guide clears the network connector by 0.781 mm, the USB board by 1.166 mm and MAIN by 1.60 mm. Verify the bend radii on an assembled harness. At MAIN J113, pin 1 is at (111.00, 60.50) mm on the underside. W08 remains the high-speed signal and CC cable. Refer to [the latest gaps](board-gaps.csv) and [wire lengths](board-cables.csv) for the new shelf. The cable estimate excludes stripping, mating and service allowance. Check each bend, entry, strain relief and how ground current divides before qualification. See the [cable and startup review](../docs/architecture/USB-POWER.md#cable-and-autonomous-startup).

**Mechanical candidates.** The [FH12-40S-0.5SH(92) manufacturer page](https://www.hirose.com/en/product/p/CL0586-0527-7-92) lists its replacement. The model reserves 24.1 × 6.5 × 2 mm for the [FH12-40S-0.5SH(55)](https://www.hirose.com/en/product/p/CL0586-0527-7-55). The depth is a planning allowance. Confirm the open actuator sweep. W04, W05 and W14 use [JST ZH](https://www.jst-mfg.com/product/pdf/eng/eZH.pdf) family envelopes. Check mated plugs, wire exits and vendor drawings. The proposed W09 [VH](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf) location and W10 module seat are provisional. This is a mechanical comparison only.

## Trial assembly sequence

1. Test the two LINK sockets in a loose rear plate. Trial-fit MAIN on all four posts with the plate still adjustable. Check the two bottom flange fixings against the edge recesses. Align the flanges before tightening.
2. Bench-fit the upper and lower jack rows to the loose front panel. Test opposing pin projection and the release tabs. Attach the two flat tails while both row latches are reachable.
3. Prepare the front cluster outside the shell. Seat PHONES with its retaining ring loose. Fit the level knob last. Check the side bracket against PHONES, then fit NET above the shelf. Confirm the wire paths with the real mating housings.
4. With the panels still free, connect W03, W04, W08 and W13 from below before lowering MAIN. Check both sides of P2, then bring the front and rear plates into their grooves together. A fixture may be necessary. Test whether this motion works with production-length cables.
5. Secure the side bracket and panel hardware, then attach the top-accessible tails, NET lead and antenna lead. Recheck latch access and knob travel. Check the supply carrier, fan access and W09 with an inert fit model. Leave all mains wiring out.

## Clearances and outstanding decisions

The portable [STEP](board-fit.step) and viewer use project-created bodies and grouped terminal windows. The [gap report](board-gaps.csv) gives shortest 3D distances between the named objects. The [panel report](board-seats.csv) measures sample seats on those simplified shapes. The private supplier comparison uses the local manufacturer solids for the Neutrik connectors and retains the same control, USB, bracket and cable approximations.

| Constraint | Nominal gap | Check before accepting the arrangement |
| --- | --- | --- |
| Level connector to bracket | 0.15 mm | Match the actual housing width, clip insertion and bracket bends. |
| USB lead to right front post | 0.75 mm | Test with cable jacket, strain relief and post fastener. |
| Bracket over HP board | 0.90 mm | Include tolerances, board bow and deflection under insertion. |
| Bracket over headphone jack | 0.93 mm in portable model | Confirm mounting ring seating with real parts. |
| USB lead to MAIN edge | 2.02 mm | Check bend radius around the board edge during assembly. |
| Opposing Main L/R pin tips | 1.80 mm | Include solder, projection differences and board tolerances. |
| Right wall and carrier | 0.15 mm from USB to X 232.5 planning limit | Check the supplier's side plates and the bracket attachment before ordering metalwork. |

**Panel seats remain open.** There were no unexpected solid overlaps in the interior checks. The separate seating test found the following local intersections in the supplier models. The public viewer uses simplified bodies that omit these features.

| Sample | Depth into trial plate | Contact volume |
| --- | --- | --- |
| [NCJ6FA-H](README.md#connector-checks), both orientations | 0.245 mm | about 0.013 mm³ per jack |
| [NC3MAH](README.md#connector-checks), both orientations | 0.507 mm | about 0.065 mm³ per jack |
| [NETWORK](PACKAGING.md#panel-seating), NE8FBH-M-Gb | 0.611 mm | 0.292 mm³ |
| LINK A, NE8FDH-M-Gb and PHONES, NRJ6HF | No measurable intersection | 0 mm³ |

The Neutrik NETWORK body reduces its gap to the proposed USB shell from 6.5 to 5.0 mm. The upper and lower combo jack tips in the supplier sample have 1.884 mm between them. Main L and R set the smaller 1.80 mm limit. Check the manufacturers' seating planes, prescribed fixing features and physical samples before revising the holes. Do not enlarge openings based only on a solid intersection.

The fit test checks occupied volumes in the assembled position. It treats mating endpoints, details of a single part and original enclosure or bay joints separately. It does not simulate assembly travel, insertion force, thread clearance, wire fatigue, connector ratings, component population or temperature. The pressed lid locally reduces interior height to 76.9 mm over the central area. The power envelope remains unapproved.

## Reproduce the study

Use the mechanical Python environment with CadQuery and Node. Run one command at a time from the repository root.

- `python -B mechanical/board_fit.py` rebuilds the portable STEP, viewer and schedules from the same mechanical data. It also updates the panel artwork, DXF and board plan. The browser reads its meshes from the HTML offline.
- `python -B mechanical/board_fit.py --vendor --check` repeats the tests with the local [supplier files](README.md). Reports go to the ignored vendor directory. Omit `--check` to also write a private supplier STEP.
- `python -B mechanical/check_board_view.py` exercises the viewer offline with Playwright and captures the two guide images. Rebuild the [handbook](../tools/handbook/README.md) after changing the model.
