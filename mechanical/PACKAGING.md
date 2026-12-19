# Panel parts, board limits and cooling

[Open the C1 assembly](board-fit.html#angle) · [Inspect board positions and cable runs](BOARD-FIT.md)

[Handbook](../docs/README.md) · [3D viewer and STEP sources](README.md) · [Panel axes](../docs/architecture/visuals/panel-centres.csv) · [Panel and board DXF](panel-study.dxf) · [Physical checks](../docs/validation/TEST-PLAN.md#v11-mixer-fit)

**Betty BTY-12 · C1 fit study.** The 238 × 80 × 140 mm case contains six boards and a separate power bay. Both LINK sockets sit on MAIN. The handles extend the width to 278 mm. This is an unpowered mock-up.

[![Front view with handles, one Wi-Fi connection and local PHONES level](front-view.png)](board-fit.html#front)

[Check the port roles](../docs/architecture/PRODUCT-CONCEPT.md#front-control-strip) · [Inspect the handle brackets](#handles-and-rack-clearance)

![Two mixer links, rack AC IN and OUT, standard IEC and local rocker](rear-view.png)

[![TRUE1 TOP IN on the left and OUT on the right above the IEC inlet and rocker](ac-view.png)](board-fit.html#ac)

[Rotate the coupler in 3D](board-fit.html#ac) · [Read the AC model comparison and safety review](../docs/research/POWER.md#local-power-and-service)

![Board space beside the power bay with LINK on MAIN](board-plan.svg)

## Panel selections

The twelve I/O jacks are specified. All other part numbers below are mechanical candidates. Rows marked **supplier** use the manufacturer's solids in the detailed local assembly. **Drawing** means project geometry based on a manufacturer's dimensions. Recheck mating parts, electrical limits and procurement before adopting the BOM.

| Location | Quantity and reference | Model and reasons for the choice |
| --- | --- | --- |
| I/O 01–12 | 12 × [Neutrik NCJ6FA-H](https://www.neutrik.com/en/product/ncj6fa-h) | Supplier. Horizontal combo receptacles, bottom row inverted. Keep the existing [voltage review](../docs/research/POWER.md#connector-voltage-review) open. |
| Main L/R | 2 × [Neutrik NC3MAH](https://www.neutrik.com/en/product/nc3mah) | Supplier. Dedicated male XLR outputs. Both rows put their tails toward the centre. |
| PHONES LEVEL | 1 × [Bourns PTV09A-7020F-B103](https://www.bourns.com/data/global/pdfs/ptv09.pdf#page=3) | Side mount on the underside of USB. Check cap travel, shaft length and retention by the two-stud bracket. |
| Front handles | 2 × [GN 425-NI-8-64-EP](https://www.elesa-ganter.com/siteassets/PDF/EN/GN%20425.pdf#page=2) | Drawing. Polished stainless steel, Ø8 bar, 64 mm centres, 35 mm reach. Add separate brackets. |
| PHONES | 1 × [Neutrik NRJ6HF](https://www.neutrik.com/en/product/nrj6hf) with [NRJ-NUT-MK](https://www.neutrik.com/media/8610/download/nrj-nut-mk-2.pdf?v=1) | Supplier jack and drawing-based knurled ring. Full-size 6.35 mm stereo TRS, Main L/R only. |
| WI-FI | 1 × panel SMA bulkhead and W10 | Confirm polarity and cable end at the radio module. The panel takes the antenna load. |
| USB-C | 1 × [Amphenol 12401610E4#2A](https://www.amphenol-cs.com/product/12401610e42a.html) | Drawing. Top-mount Type-C receptacle for USB 2.0 High-Speed and PD, 1.58 mm centre height. Local audio and service only. Verify insertion, board support and the high-speed channel to the controller. |
| NETWORK | 1 × [Neutrik NE8FBH-M-Gb](https://www.neutrik.com/en/product/ne8fbh-m-gb) | Supplier. B-series horizontal RJ45 with magnetics. Green ring for shared Gigabit computer audio, discovery, configuration and control. |
| LINK A/B | 2 × [Neutrik NE8FDH-M-Gb](https://www.neutrik.com/en/product/ne8fdh-m-gb) | Supplier. D-series horizontal locking RJ45 with magnetics. Blue rings identify the two mixer links. Their 32 mm spacing leaves 6 mm between 26 mm flanges. |
| AC IN / OUT | 1 × [Neutrik NAC3PX-TOP](https://www.neutrik.com/en/product/nac3px-top) | [Drawing](https://www.neutrik.com/media/12881/download/st-nac3px-top.PDF?v=1) and [supplier STEP](https://www.neutrik.com/media/12886/download/NAC3PX-TOP.stp?v=2). Place the latter in vendor/NAC3PX-TOP.stp for the detailed build. The public model simplifies contacts and keyways. |
| IEC and rocker | 1 × [SCHURTER KEB2](https://www.schurter.com/en/datasheet/typ_KEB2.pdf#page=1) | Request the unwired snap-in option. The standard factory-wired module does not implement shared local switching. Verify latch thickness, order code and rear terminal envelope. |
| Supply space | 1 × [MEAN WELL RPS-65-24](https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-SPEC.PDF#page=2) | 76.2 × 50.8 × 24 mm open-frame drawing envelope, long side across the case. [Load, insulation, cooling and EMC](../docs/research/POWER.md) remain open. |
| Left exhaust candidate | 1 × [Noctua NF-A4x10 PWM](https://www.noctua.at/en/products/nf-a4x10-pwm/downloads) | Drawing. 40 mm square frame and 32 mm fixing pitch. Check fan supply, startup, control and the noise floor before choosing active cooling. |

**The RJ45s can accept similar plugs.** The colours and B/D housings help identification. They cannot prevent mispatching. The LINK parts assume a transformer-coupled physical interface. Check that assumption against [link timing, throughput, grounding and mispatch tests](../docs/architecture/LINKED-MIXERS.md) before committing the board. The connectors alone do not provide a chain protocol or PC aggregation.

## Panel seating

Use the [panel schedule](../docs/architecture/visuals/panel-centres.csv) for exterior axes measured down from the top. Use the [DXF](panel-study.dxf) for nominal **trial** openings. Include component depth from the panel’s inner face. A positive projection past the rim adds to overall transport depth.

- The front strip starts beyond the Main bodies at X 202. One WI-FI SMA sits at X 210.5, Y 10.5. NETWORK is centred at X 217.5, Y 34. The external boot and jack allowances overlap by 0.68 mm. Test antenna base, hinge sweep, nut access and release with a locking plug. There is no second SMA hole or cap.
- USB-C sits at X 210.5, Y 54.82 from the top. PHONES sits at X 209.75, Y 69.25. LEVEL sits at X 225.5, Y 64.5. The [Betty labels](labels/README.md) follow the exterior panel coordinates. Test a right-angle headphone plug, large USB boot and turning the knob beside the right handle. Verify full insertion, the pointer at both stops and that only the local Main headphone volume changes. The app shows all status and metering. There is no mixer display or LED array.
- The [B-series drawing](https://www.neutrik.com/media/16786/download/20003659_-_NE8FBH-M-GB.pdf?v=2) gives a minimum Ø22 opening and 19.8 mm diagonal fixing offsets on each axis. Test Ø22.2. The [D-series drawing](https://www.neutrik.com/media/16785/download/20003790_-_NE8FDH-M-GB.pdf?v=1) gives a minimum Ø23.8 and a 19 × 24 fixing pattern. Test Ø24. Both use Ø3.2 trial fixings. In the supplier files, mounting planes are at local Z −2.70 and −2.55 respectively. The rear panel faces outward along negative world Z.
- **Hold machining.** At nominal seating the B-series model intersects the panel near the fixings by up to 0.611 mm. The D-series sample clears in CAD. Compare the [front fixing contacts](README.md#connector-checks). Inspect the physical features, compression, screw heads and grounding hardware before changing holes. Keep the case blank and grooves provisional.
- Rear AC IO centre at X 190, Y 22 from the outside upper left. IN at 174.8 and OUT at 202.8. The 61 × 35.4 mm flange covers a 54.4 × 28.7 mm stadium cutout with R14.35 ends. Four Ø3.2 mm fixing holes span 50 × 24.4 mm. Verify tool access and both mating plugs beside LINK B.
- Lower IEC with rocker at X 183, Y 60. The 44.5 × 30 flange spans X 160.75–205.25, Y 45–75. Trial opening 42.1 × 27.6, R2.9. Leave 5.3 mm between faceplates. Test finger clearance to the rocker with both TRUE1 cables locked. Test angled and straight IEC plugs separately. These are unmated envelopes.
- Keep this mock-up unpowered. [Select one source](../docs/research/POWER.md#local-power-and-service). The lower rocker is intended to control the local mixer under either source. AC OUT may remain live in rack mode. Never connect both sources.

## Cover forming

The [lid mark](lid-view.png) has a 0.60 mm nominal recess on the 2.5 mm top wall. In the CAD frame the unformed exterior is at Y 80.0 and the inner face at Y 77.5. Within the mark these move to Y 79.4 and Y 76.9. The thin colour fill ends at Y 79.43. The STEP uses square transitions to check space. A real pressing needs tool radii and material flow.

Ask the enclosure supplier to assess forming on the actual extrusion before finishing. Trial the narrow 2.8 mm rails, roughly 0.93 mm gaps at the fader caps, springback, finish adhesion, panel grooves and lid flatness. Confirm assembly over connectors and harnesses with the cover on. Keep the blank catalogue STEP separate from the formed mixer.

## Handles and rack clearance

Use two removable 20 mm side brackets so the bar centres sit 10 mm outside the body. Each bracket has two M4 mounting positions, 8 and 72 mm down from the top. The bracket extends to a depth of 32 mm along the side, stopping ahead of the vents. The brackets add 40 mm overall. The two grips alone add about 86 g before fasteners and brackets.

The proposed load path runs through reinforced side attachments into the lower shell. The CAD shows bracket space and handle mounting points. Shell fixings, reinforcement, load rating and transport tests remain open. Check finger space, bending, pull-out, fatigue, cover removal and lateral stability before using them to carry a mixer. The tray must retain the box independently.

The public assembly spans **278 × 83 × 181.96 mm** including the feet, 35 mm in front and 6.96 mm beyond the back. Allow extra space for plugs, antenna sweep, cable bends and both rack lids. An upright antenna may extend into the unit above. Check a folded or remote mounting option for a full rack.

See the [AC distribution study](../docs/research/POWER.md#can-several-mixers-share-one-ac-feed) for the proposed single feed from either end of a rack. The prototype must stay unpowered.

## PCB placement limits

The [C1 schedule](board-sizes.csv) uses X right, D back and Y up. See the [board guide](BOARD-FIT.md) for heights, mounting holes, cable routes and assembly order. [PCB plan](board-fit.html#top) uses the same six solids as the artwork view.

| PCB | Size in mm | Location |
| --- | --- | --- |
| MAIN | 142 × 92 | Rear shelf, Y 25.85–27.45, stepped edge at the LINK brackets |
| TOP and BOT | 195 × 32 each | Facing rows, 5.70 mm between the boards |
| NET | 28 × 30.4 | Front top shelf with the NETWORK jack |
| USB | 28.85 × 22 | USB-C above and LEVEL below |
| HP | 30 × 16.2 | Vertical strip with jack pins toward the right wall |

The 36 × 26 × 12 mm service space on MAIN spans X 182–218, D 54–80 and Y 27.45–39.45. Check cable bends and component clearance. The formed lid leaves 49.45 mm above the bare top of MAIN under the logo. The [clearance table](board-gaps.csv) checks individual parts and leads. The 0.15 mm between W04 and the bracket needs a physical fitting trial.

[![Power bay cutaway showing the two inlets, local supply and selector space](bay-view.png)](board-fit.html#bay)

**Power bay dimensions in mm** · Inside coordinates use X from the front left, D from the front, Y from the base.

| Item | X | D | Y | Review |
| --- | --- | --- | --- | --- |
| Tray | 5–83.2 | 40–94 | 6–7.5 | 78.2 × 54 blank. Allow for supports and bonding. |
| 24 V module | 6–82.2 | 42–92.8 | 8.5–32.5 | Depth falls from 87 to 50.8 mm. Open frame needs a protected mount. |
| Source selector space | 26–69 | 67–92 | 39–62 | 43 × 25 × 23 placeholder above supply. Check actual part, heat and insulation. |
| Entry and termination space | 17.5–78.5 | 99–135.25 | 5–75.7 | Behind both connectors. Verify boots, conductor bends, latches and service access. |

**Fit only.** The module saves 36.2 mm of depth and about 30% of bounding volume. The tray uses about 20% less plan area. The module has 6.2 mm to the termination reserve, 6.5 mm to the selector space and 2.69 mm to the fan support. These geometry checks do not establish safe electrical separation. A qualified power designer must validate touch protection, isolation, mounting, bonding, airflow and cable space. Enlarge the bay if needed. Only isolated DC reaches MAIN via W09.

The [NRJ6HF drawing](https://www.neutrik.com/media/8566/download/st-nrj6hf.PDF?v=4) specifies an **11.2 mm panel opening** for the threaded nose. The 6.35 mm dimension describes the plug. The 14.55 mm nut leaves about 0.48 mm to the bottom of the paper overlay. Check the trim and the nut against the actual case. The model omits nut threads and sticker thickness.

The headphone jack rotates 90° with pins to the right. Check solder and the nut against the USB saddle, LEVEL sleeve and neighbouring panel hardware. Recheck both W03 and W04 with strain relief fitted.

Check the two audio row boards as a pair. There is 5.70 mm between the opposing board faces, with a minimum **1.80 mm between bare pin tips**. Solder, insulation, connector tolerances and board bow must fit that gap. Check the small offsets between the nominal board planes and the supplier foot geometry. Use sample fixtures before assigning footprints or fixing the row pitch.

## Fan position and tests

Face the front. The trial airflow runs **right to left**, exhausting at D 65, Y 55. The fan frame covers D 45–85 and Y 35–75. Its upper bracket clears the crosswise supply. Verify lid retention, detachable lead and removal access. The four bracket axes are D 49 and 81 crossed with Y 39 and 71. Do not drill the case at those coordinates.

The stock case in the enclosure STEP has plain covers. The mixer model proposes seven 36 × 3 rounded slots in each wall at Y 35, 45, 50, 55, 60, 65 and 70. They leave the Y 40 split untouched. Confirm the bracket attachment, corner clearance, guards, cable route, side joint plates and rack obstructions. The supplied rotor is for packaging. It cannot predict airflow.

Check the exhaust path past the selector space and over the supply. Check airflow over the module and access through the vents. Test passive cooling first. Measure temperatures in a loaded 2U tray, with and without the optional card, at the expected ambient limits. Repeat with the fan, blocked side access and fan failure. Measure microphone noise with gain high, fan speed changes and monitoring active. Record the thermal and acoustic data under [V11](../docs/validation/TEST-PLAN.md#v11-mixer-fit) before adopting a vent or fan.
