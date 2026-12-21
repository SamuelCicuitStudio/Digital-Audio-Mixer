# Panel parts, board limits and cooling

[Open the C1 assembly](board-fit.html#angle) · [Inspect board positions and cable runs](BOARD-FIT.md)

[Handbook](../docs/README.md) · [3D viewer and STEP sources](README.md) · [Panel axes](../docs/architecture/visuals/panel-centres.csv) · [Panel and board DXF](panel-study.dxf) · [Physical checks](../docs/validation/TEST-PLAN.md#v11-mixer-fit)

**Betty BTY-12 · C1 fit study.** The 238 × 80 × 140 mm case contains six boards and a separate power bay. Both LINK sockets sit on MAIN. The handles extend the width to 278 mm. This is an unpowered mock-up.

[![Front view with handles, one Wi-Fi connection and local PHONES level](front-view.png)](board-fit.html#front)

[Check the port roles](../docs/architecture/PRODUCT-CONCEPT.md#front-control-strip) · [Inspect the handle brackets](#handles-and-rack-clearance)

![Two LINK sockets and one switched IEC inlet](rear-view.png)

[![C14 inlet and local rocker](ac-view.png)](board-fit.html#ac)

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
| USB-C | 1 × [Amphenol 12401610E4#2A](https://www.amphenol-cs.com/product/12401610e42a.html) | Drawing. Top-mount Type-C receptacle for USB 2.0 High-Speed and PD, 1.58 mm centre height. Local audio and USB network management in computer mode. Verify insertion, board support and both high-speed channels. See the [Thunderbolt study and electrical holds](../docs/architecture/HOST-TRANSPORT.md#interface-drawing-and-holds). |
| NETWORK | 1 × [Neutrik NE8FBH-M-Gb](https://www.neutrik.com/en/product/ne8fbh-m-gb) | Supplier. B-series horizontal RJ45 with magnetics. Green ring for shared Gigabit computer audio, discovery, configuration and control. |
| WIFI SETUP | 1 × [Panasonic EVQP7A01P](https://na.industrial.panasonic.com/products/switches-encoders-interface-devices/switches/series/79247/model/79335) | SW1 on MAIN. Side push, 2.2 N nominal, 0.20 mm travel. Use a captive insulating plunger. |
| LINK A/B | 2 × [Neutrik NE8FDH-M-Gb](https://www.neutrik.com/en/product/ne8fdh-m-gb) | Supplier. D-series horizontal locking RJ45 with magnetics. Blue rings identify the two mixer links. Their 32 mm spacing leaves 6 mm between 26 mm flanges. |
| IEC and rocker | 1 × [SCHURTER KEB2 4302.2002](https://www.schurter.com/en/datasheet/typ_KEB2.pdf#page=3) | Switched C14, non-illuminated, 1.5 mm snap-in. Check retention, terminal envelope and switch duty. |
| Supply space | 1 × [MEAN WELL RPS-65-24](https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-SPEC.PDF#page=2) | Purchased open-frame board, 76.2 × 50.8 × 24 mm. Use the [supplier STEP](https://www.meanwell.com/upload/pdf/RPS-65/RPS-65-3D.zip) locally. [Load, insulation, cooling and EMC](../docs/research/POWER.md) remain open. |
| Left exhaust candidate | 1 × [Noctua NF-A4x10 5V PWM](https://www.noctua.at/en/products/nf-a4x10-5v-pwm/specifications) | 40 mm square frame, up to 12 mm with pads, 32 mm fixing pitch. Prefer the 5 V variant for the available digital rail. Reserve 0.35 W at the fan and verify startup and PWM noise. A connector and driver are still required. |

**The RJ45s can accept similar plugs.** The colours and B/D housings help identification. They cannot prevent mispatching. The LINK parts assume a transformer-coupled physical interface. Check that assumption against [link timing, throughput, grounding and mispatch tests](../docs/architecture/LINKED-MIXERS.md) before committing the board. The connectors alone do not provide a chain protocol or PC aggregation.

## Panel seating

Use the [panel schedule](../docs/architecture/visuals/panel-centres.csv) for exterior axes measured down from the top. Use the [DXF](panel-study.dxf) for nominal **trial** openings. Include component depth from the panel’s inner face. A positive projection past the rim adds to overall transport depth.

- The front strip starts beyond the Main bodies at X 202. One WI-FI SMA sits at X 210.5, Y 10.5. NETWORK is centred at X 217.5, Y 34. The external boot and jack allowances overlap by 0.68 mm. Test antenna base, hinge sweep, nut access and release with a locking plug. The next opening is STATUS. Its axis is X 226.5, Y 10.5 from the top. Verify a 5.2 mm trial bore, an insulated 7 mm retainer, a sleeved tail and a clear view with the antenna installed. [W14](BOARD-FIT.md#status-and-w14) runs to MAIN.
- USB-C sits at X 210.5, Y 54.82 from the top. PHONES sits at X 209.75, Y 69.25. LEVEL sits at X 225.5, Y 64.5. The [Betty labels](labels/README.md) follow the exterior panel coordinates. Test a right-angle headphone plug, large USB boot and turning the knob beside the right handle. Verify full insertion, the pointer at both stops and that only the local Main headphone volume changes. The app shows all status and metering. There is no mixer display or LED array.
- The [B-series drawing](https://www.neutrik.com/media/16786/download/20003659_-_NE8FBH-M-GB.pdf?v=2) gives a minimum Ø22 opening and 19.8 mm diagonal fixing offsets on each axis. Test Ø22.2. The [D-series drawing](https://www.neutrik.com/media/16785/download/20003790_-_NE8FDH-M-GB.pdf?v=1) gives a minimum Ø23.8 and a 19 × 24 fixing pattern. Test Ø24. Both use Ø3.2 trial fixings. In the supplier files, mounting planes are at local Z −2.70 and −2.55 respectively. The rear panel faces outward along negative world Z.
- **Hold machining.** At nominal seating the B-series model intersects the panel near the fixings by up to 0.611 mm. The D-series sample clears in CAD. Compare the [front fixing contacts](README.md#connector-checks). Inspect the physical features, compression, screw heads and grounding hardware before changing holes. Keep the case blank and grooves provisional.
- Rear **WIFI SETUP** restores tablet access. Viewed from behind, the trial Ø3.0 mm opening is 29.0 mm from the left and 51.90 mm from the top. The MAIN origin of SW1 is (123, 1.90) mm on F at 180°. The STEP actuator centre is 0.65 mm above the laminate. A Ø2.2 mm insulating cap is recessed 0.65 mm from the panel exterior. Its 4 mm shoulder sits behind the 1.5 mm panel. Allow 0.10 mm lost motion before 0.20 mm switch travel. Check full tolerance stack, capture during assembly, overtravel, ESD and rear tool access in a rack. Never insert metal through an unprotected aperture. No extra board or cable.
- The C14 and local rocker share one opening at rear X 190, Y 40 from the outside upper left. The 44.5 × 30 flange spans X 167.75–212.25 and Y 25–55. Trial opening 42.1 × 27.6, R2.9. Check snap fit and cord access on an unpowered sample.

## Cover forming

The [lid mark](lid-view.png) has a 0.60 mm nominal recess on the 2.5 mm top wall. In the CAD frame the unformed exterior is at Y 80.0 and the inner face at Y 77.5. Within the mark these move to Y 79.4 and Y 76.9. Use one continuous lid finish across the pressed letter, rails and fader caps. Leave the entire lid free of printed or filled artwork. The STEP uses square transitions to check space. A real pressing needs tool radii and material flow.

Ask the enclosure supplier to assess forming on the actual extrusion before finishing. Trial the narrow 2.8 mm rails, roughly 0.93 mm gaps at the fader caps, springback, finish adhesion, panel grooves and lid flatness. Confirm assembly over connectors and harnesses with the cover on. Keep the blank catalogue STEP separate from the formed mixer.

## Handles and rack clearance

Use two removable 20 mm side brackets so the bar centres sit 10 mm outside the body. Each bracket has two M4 mounting positions, 8 and 72 mm down from the top. The bracket extends to a depth of 32 mm along the side, stopping ahead of the vents. The brackets add 40 mm overall. The two grips alone add about 86 g before fasteners and brackets.

The proposed load path runs through reinforced side attachments into the lower shell. The CAD shows bracket space and handle mounting points. Shell fixings, reinforcement, load rating and transport tests remain open. Check finger space, bending, pull-out, fatigue, cover removal and lateral stability before using them to carry a mixer. The tray must retain the box independently.

The public assembly spans **278 × 83 × 177.25 mm** including feet and handles. It projects 35 mm at the front and 2.25 mm beyond the rear at LINK. Allow additional space for cables, antenna and rack lids.

See the [AC distribution study](../docs/research/POWER.md#can-several-mixers-share-one-ac-feed) for the proposed single feed from either end of a rack. The prototype must stay unpowered.

## PCB placement limits

The [C1 schedule](board-sizes.csv) uses X right, D back and Y up. See the [board guide](BOARD-FIT.md) for heights, mounting holes, cable routes and assembly order. [PCB plan](board-fit.html#top) uses the same six solids as the artwork view.

| PCB | Size in mm | Location |
| --- | --- | --- |
| MAIN | 142 × 92 | Rear shelf, Y 25.85–27.45, stepped edge at the LINK brackets |
| TOP and BOT | 195 × 32 each | Facing rows, 5.70 mm between the boards |
| NET | 28 × 30.4 | Front top shelf with the NETWORK jack |
| USB | 28.85 × 32 | USB-C above, LEVEL below and a 10.7 mm square router reservation |
| HP | 30 × 16.2 | Vertical strip with jack pins toward the right wall |

The 36 × 26 × 12 mm service space on MAIN spans X 182–218, D 54–80 and Y 27.45–39.45. Check cable bends and component clearance. The formed lid leaves 49.45 mm above the bare top of MAIN under the logo. The [clearance table](board-gaps.csv) checks individual parts and leads. The 0.15 mm between W04 and the bracket needs a physical fitting trial.

[![Supply bay and single switched inlet](bay-view.png)](board-fit.html#bay)

**Power bay dimensions in mm** · Inside coordinates use X from the front left, D from the front, Y from the base.

| Item | X | D | Y | Review |
| --- | --- | --- | --- | --- |
| Open carrier | 5–83.2 | 40–94 | 6–7.5 | Four seats rise to Y 8.5. Open under the solder side. Mount, material, retention and insulation require review. |
| RPS-65-24 | 6–82.2 | 42–92.8 | 8.5–32.5 | Component envelope from board underside. Separately allow up to 3 mm of lead projection to Y 5.5. |
| Switched IEC | 48 centre | 135.25 inner face | 40 centre | Single rear panel part. Confirm snap-in retention. |
| Service reserve | 23.5–72.5 | 99–106.95 | 23–57 | Inboard of IEC terminals. Verify boots, bend radius and service access. |

**Open carrier.** The supplier drawing specifies four Ø3.2 mm holes on 69.85 × 44.45 mm centres. See [mount positions](board-mounts.csv). A continuous tray at Y 7.5 would leave just 1 mm below the PCB, so the carrier has an open centre and four mounting seats. The model locates the seats. It does not specify a load-bearing bracket or prove separation from the case. Check actual solder points, board bow, barriers, fasteners and the lid before releasing any metalwork.

[![Supply board showing isolated DC cable and position under the exhaust](supply-view.png)](board-fit.html#bay)

**Cable access.** The CN1 plug sits below the exhaust. The [VH family](https://www.jst.co.uk/productSeries.php?pid=9008) gives a 16.5 mm mated height. The resulting Y 26.6 leaves 8.4 mm to the bracket starting at Y 35. This is a tight exit. No mains lead or insulation boot is represented. Check the bend with an inert sample and verify strain relief, blade access, vent access and removal sequence. Keep the fan position fixed during this test. CN2 faces MAIN and the [50.4 mm W09 path](board-cables.csv) includes neither termination nor service slack. The service reserve leaves 2.1 mm to the modeled inlet contacts. These are nominal body gaps only. See the [power review](../docs/research/POWER.md#power-bay-selection).

**Supplier geometry check.** Four 2.9 mm gauges passed the RPS-65 holes. The fan model represents the family outline. CN1 is a mated envelope. These mechanical gaps do not establish mains clearances.

| Object | Fan body | Fan bracket |
| --- | ---: | ---: |
| RPS-65 supplier model | 4.63 mm | 10.39 mm |
| CN1 mated envelope without leads | 8.40 mm | 8.40 mm |


**Single C14 study.** The public model leaves 16.5 mm from the switched inlet to LINK B and 16.5 mm to the supply. The protected wiring, conductor path and cord are outside the assembly. Check actual mated dimensions and insulation before any release.

**Air path.** The rack assembly is behind the enclosure. It occupies no internal fan volume. Confirm adequate flow around the module, guards, leads and the side of a loaded rack.

The [NRJ6HF drawing](https://www.neutrik.com/media/8566/download/st-nrj6hf.PDF?v=4) specifies an **11.2 mm panel opening** for the threaded nose. The 6.35 mm dimension describes the plug. The 14.55 mm nut leaves about 0.48 mm to the bottom of the paper overlay. Check the trim and the nut against the actual case. The model omits nut threads and sticker thickness.

The headphone jack rotates 90° with pins to the right. Check solder and the nut against the USB saddle, LEVEL sleeve and neighbouring panel hardware. Recheck both W03 and W04 with strain relief fitted.

Check the two audio row boards as a pair. There is 5.70 mm between the opposing board faces, with a minimum **1.80 mm between bare pin tips**. Solder, insulation, connector tolerances and board bow must fit that gap. Check the small offsets between the nominal board planes and the supplier foot geometry. Use sample fixtures before assigning footprints or fixing the row pitch.

## Fan position and tests

Face the front. The trial airflow runs **right to left**, exhausting at D 65, Y 55. The fan frame covers D 45–85 and Y 35–75. Its upper bracket clears the crosswise supply. Verify lid retention, detachable lead and removal access. The four bracket axes are D 49 and 81 crossed with Y 39 and 71. Do not drill the case at those coordinates.

The stock case in the enclosure STEP has plain covers. The mixer model proposes seven 36 × 3 rounded slots in each wall at Y 35, 45, 50, 55, 60, 65 and 70. They leave the Y 40 split untouched. Confirm the bracket attachment, corner clearance, guards, cable route, side joint plates and rack obstructions. The supplied rotor is for packaging. It cannot predict airflow.

Check the fan intake, service access and duct under obstruction. Measure inlet temperature and the module hot spots in a loaded rack. Compare passive and full-speed cooling before testing quieter PWM settings.
