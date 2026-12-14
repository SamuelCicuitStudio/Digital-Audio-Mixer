# Panel parts, board limits and cooling

[Handbook](../docs/README.md) · [3D viewer and STEP sources](README.md) · [Panel axes](../docs/architecture/visuals/panel-centres.csv) · [Panel and board DXF](panel-study.dxf) · [Physical checks](../docs/validation/TEST-PLAN.md#v11-mixer-fit)

**Betty BTY-12 · Fit study S017 · 14 December 2026.** The body stays **238 W × 80 H × 140 D mm**. The right-hand strip now holds six features. The front handles extend the width to **278 mm**. Internal AC power leaves a **142 × 90 mm** main PCB in this layout, 76 mm narrower than the external-supply version. These are proposed volumes for an unpowered mock-up.

[![Front view with handles, two antenna positions and local PHONES level](front-view.png)](mixer-3d.html)

[Compare the front with both antenna sockets installed](kit-view.png) · [Inspect the handle brackets](#handles-and-rack-clearance)

![Two mixer links and switched AC inlet](rear-view.png)

![Board space beside the power bay with the LINK carrier above the main PCB](board-plan.svg)

## Panel selections

The twelve I/O jacks are specified. All other part numbers below are mechanical candidates. Rows marked **supplier** use the manufacturer's solids in the detailed local assembly. **Library** uses a part-specific KiCad 10 model in both assemblies. **Drawing** means project geometry based on a manufacturer's dimensions. Recheck mating parts, electrical limits and procurement before adopting the BOM.

| Location | Quantity and reference | Model and reasons for the choice |
| --- | --- | --- |
| I/O 01–12 | 12 × [Neutrik NCJ6FA-H](https://www.neutrik.com/en/product/ncj6fa-h) | Supplier. Horizontal combo receptacles, bottom row inverted. Keep the existing [voltage review](../docs/research/POWER.md#connector-voltage-review) open. |
| Main L/R | 2 × [Neutrik NC3MAH](https://www.neutrik.com/en/product/nc3mah) | Supplier. Dedicated male XLR outputs. Both rows put their tails toward the centre. |
| PHONES LEVEL | 1 × [Alps Alpine RK09K1130A5R](https://tech.alpsalpine.com/e/products/detail/RK09K1130A5R/) | Supplier. Use as a level command for the stereo headphone amplifier. The proposed Ø11.5 cap with a white pointer is project geometry. The sample model leaves 0.10 mm minimum clearance to the cap. Verify the shaft coupling, usable arc and retention. |
| Front handles | 2 × [GN 425-NI-8-64-EP](https://www.elesa-ganter.com/siteassets/PDF/EN/GN%20425.pdf#page=2) | Drawing. Polished stainless steel, Ø8 bar, 64 mm centres, 35 mm reach. Add separate brackets. |
| PHONES | 1 × [Neutrik NRJ6HF](https://www.neutrik.com/en/product/nrj6hf) with [NRJ-NUT-MK](https://www.neutrik.com/media/8610/download/nrj-nut-mk-2.pdf?v=1) | Supplier jack and drawing-based knurled ring. Full-size 6.35 mm stereo TRS, Main L/R only. The separate wearable RX retains its smaller jack. |
| WI-FI | 1 × [Amphenol RF 132289](https://www.mouser.com/datasheet/2/18/1/amphs06501_1-2259276.pdf) | Library. SMA end-launch bulkhead jack on an RF board. Match the external dual-band antenna to **standard SMA**. Verify polarity, nut, board stack and cable or hinge swing. |
| USB-C | 1 × [Amphenol 12401610E4#2A](https://www.amphenol-cs.com/product/12401610e42a.html) | Library. SuperSpeed-capable top-mount Type-C receptacle, 1.58 mm centre height. One PC device port. Verify insertion, board support and the high-speed channel to the controller. |
| ETHERNET | 1 × [Neutrik NE8FBH-M-Gb](https://www.neutrik.com/en/product/ne8fbh-m-gb) | Supplier. B-series horizontal RJ45 with magnetics. Green ring for wired Gigabit control. |
| LINK A/B | 2 × [Neutrik NE8FDH-M-Gb](https://www.neutrik.com/en/product/ne8fdh-m-gb) | Supplier. D-series horizontal locking RJ45 with magnetics. Blue rings identify the two mixer links. Their 32 mm spacing leaves 6 mm between 26 mm flanges. |
| AC IN and POWER | 1 × [SCHURTER KEB2 4302.2002](https://www.schurter.com/en/datasheet/typ_KEB2.pdf#page=2) | Drawing. Rear IEC C14 inlet with a black, unlit, two-pole plastic rocker. The model represents the flange, switch travel in one position and space behind the panel. Check the panel thickness variant and actual latch features. |
| Supply space | 1 × [MEAN WELL IRM-45-24](https://www.meanwell.com/Upload/PDF/IRM-45/IRM-45-SPEC.PDF#page=4) | Drawing. A 52 × 87 × 29.5 mm block tests the space needed by a 45 W class module. See the [power study](../docs/research/POWER.md) before choosing a rating. |
| FLEX | 1 × removable project blank | A capped trial hole leaves the standard mixer free of the optional engineer transmitter and antenna. Confirm the retainer after choosing the TX connector. |
| Left exhaust candidate | 1 × [Noctua NF-A4x10 PWM](https://www.noctua.at/en/products/nf-a4x10-pwm/downloads) | Supplier. 40 mm square frame and 32 mm fixing pitch. The supplied CAD includes pads. Check fan supply, startup, control and the noise floor before choosing active cooling. |

**The RJ45s can accept similar plugs.** The colours and B/D housings help identification. They cannot prevent mispatching. The LINK parts assume a transformer-coupled physical interface. Check that assumption against [link timing, throughput, grounding and mispatch tests](../docs/architecture/LINKED-MIXERS.md) before committing the board. The connectors alone do not provide a chain protocol or PC aggregation.

## Panel seating

Use the [panel schedule](../docs/architecture/visuals/panel-centres.csv) for exterior axes measured down from the top. Use the [DXF](panel-study.dxf) for nominal **trial** openings. Include component depth from the panel’s inner face. A positive projection past the rim adds to overall transport depth.

- The front strip starts beyond the Main bodies at X 202. The Wi-Fi SMA and capped FLEX position are 15 mm apart at Y 10.5. Front Ethernet sits below at X 217.5, Y 34. The closest nominal distances from the B-series solid to the SMA, blank and USB-C are 5.09, 4.85 and 6.30 mm respectively. These are distances between unconnected parts. Test actual antenna bases, hinge sweep, nut access and the release with a locking plug. Selecting **FLEX socket** in the viewer places a second copy of the Wi-Fi SMA at X 225.5. The bare connector bodies clear each other by 5.48 mm. The second nut clears the Ethernet solid by 5.15 mm. The kit needs a second RF feed and a coexistence test.
- USB-C sits at X 210.5, Y 56. PHONES sits at X 209.75, Y 69.25. LEVEL sits at X 225.5, Y 64.5. The [Betty labels](labels/README.md) follow the exterior panel coordinates. Test a right-angle headphone plug, large USB boot and turning the knob beside the right handle. Verify full insertion, the pointer at both stops and that only the local Main headphone volume changes. The app shows all status and metering. There is no mixer display or LED array.
- The [B-series drawing](https://www.neutrik.com/media/16786/download/20003659_-_NE8FBH-M-GB.pdf?v=2) gives a minimum Ø22 opening and 19.8 mm diagonal fixing offsets on each axis. Test Ø22.2. The [D-series drawing](https://www.neutrik.com/media/16785/download/20003790_-_NE8FDH-M-GB.pdf?v=1) gives a minimum Ø23.8 and a 19 × 24 fixing pattern. Test Ø24. Both use Ø3.2 trial fixings. In the supplier files, mounting planes are at local Z −2.70 and −2.55 respectively. The rear panel faces outward along negative world Z.
- **Hold machining.** At nominal seating the B-series model intersects the panel near the fixings by up to 0.611 mm. The D-series sample clears in CAD. Compare the [front fixing contacts](README.md#connector-checks). Inspect the physical features, compression, screw heads and grounding hardware before changing holes. Keep the case blank and grooves provisional.
- The rear C14 module sits at X 186, Y 23. The 44.5 × 30 flange surrounds a trial 42 × 27.5 opening. Check the drawing, wall thickness, retention, access to the rocker and room for the C13 cable end. Leave both LINK latches accessible.

## Cover forming

The [lid mark](lid-view.png) has a 0.60 mm nominal recess on the 2.5 mm top wall. In the CAD frame the unformed exterior is at Y 80.0 and the inner face at Y 77.5. Within the mark these move to Y 79.4 and Y 76.9. The thin colour fill ends at Y 79.43. The STEP uses square transitions to check space. A real pressing needs tool radii and material flow.

Ask the enclosure supplier to assess forming on the actual extrusion before finishing. Trial the narrow 2.8 mm rails, roughly 0.93 mm gaps at the fader caps, springback, finish adhesion, panel grooves and lid flatness. Confirm assembly over connectors and harnesses with the cover on. Keep the blank catalogue STEP separate from the formed mixer.

## Handles and rack clearance

Use two removable 20 mm side brackets so the bar centres sit 10 mm outside the body. Each bracket has two M4 mounting positions, 8 and 72 mm down from the top. The bracket extends to a depth of 32 mm along the side, stopping ahead of the vents. The brackets add 40 mm overall. The two grips alone add about 86 g before fasteners and brackets.

The proposed load path runs through reinforced side attachments into the lower shell. The CAD shows bracket space and handle mounting points. Shell fixings, reinforcement, load rating and transport tests remain open. Check finger space, bending, pull-out, fatigue, cover removal and lateral stability before using them to carry a mixer. The tray must retain the box independently.

The detailed assembly spans **278 × 83 × 177.35 mm** with feet, including 35 mm in front and 2.35 mm beyond the back. The simplified rear extends 2.26 mm. Allow extra space for plugs, antenna sweep, cable bends and both rack lids. Upright antennas may extend into the unit above. Check a folded or remote mounting option for a full rack.

## PCB placement limits

Use the front lower-left corner for X right and Y up. D runs back from the front rim and equals −Z in STEP. These values are outer limits for a first packaging pass with 1.6 mm boards. The [part bounds](part-bounds.csv) use the same frame. The [generator](population.py) places the boards. Carrier windows group pins for collision testing. Replace those windows with the actual connector footprints and support tabs in ECAD.

| Board | Width × depth | X interval | D interval | Y interval |
| --- | ---: | ---: | ---: | ---: |
| Main | 142 × 90 | 86–228 | 40–130 | 9–10.6 |
| Power | 58 × 91 | 23–81 | 40–131 | 8–9.6 |
| Upper audio | 196 × 32 | 7.5–203.5 | 6–38 | 42.85–44.45 |
| Lower audio | 196 × 32 | 7.5–203.5 | 6–38 | 35.55–37.15 |
| PHONES, vertical | 1.6 × 26 | 216.25–217.85 | 6–32 | 3.9–20.1 |
| Ethernet | 28 × 30.4 | 203.5–231.5 | 6.6–37 | 31.85–33.45 |
| LINK A/B | 62 × 33 | 86–148 | 99–132 | 25.85–27.45 |
| USB-C | 14 × 24 | 203.5–217.5 | 6–30 | 20.82–22.42 |
| Wi-Fi | 14 × 22.5 | 203.5–217.5 | 6.5–29 | 67.52–69.12 |
| LEVEL, vertical | 13.5 × 1.6 | 218.75–232.25 | 12.644–14.244 | 6.5–24.5 |

The purple **USB PD** block reserves **36 × 26 × 12 mm** on Main, X 182–218, D 54–80, Y 10.6–22.6 mm. It touches the PCB top and clears the trial support at X 223, D 45. It represents a zone for the proposed [TPS25751D, protected 5 V supply and HD3SS3212](../docs/decisions/ADR-004.md#proposed-hardware). Keep the 14 × 24 mm USB-C carrier for the receptacle and local protection. Check the 24 mm depth gap between carrier and zone with a real interconnect. Route length, signal integrity, component fit and cooling remain open.

The main PCB starts 2 mm behind the audio boards. Its right edge has 4.5 mm of nominal space. Its underside is 6.5 mm above the floor. Trial post centres are at X 91 and 223, D 45 and 125. The dial carrier approaches the nominal right boundary within 0.25 mm. Check groove intrusion, side joints, tolerances and retention in a real shell. Consolidate these boards only after confirming the relative heights.

**AC packaging remains provisional.** The supply occupies X 26–78, D 42–129, Y 9.6–39.1. The inlet and termination reserve spans X 29.75–74.25, D 99–135.25, Y 42–72. The 2.9 mm vertical gap and 5 mm gap between PCB outlines are geometric results only. No electrical clearance, insulation system, service access or airflow has been approved. Have a qualified power designer review the entire assembly before any powered prototype. Revise the case or board layout if separation or cooling requires more space.

The [NRJ6HF drawing](https://www.neutrik.com/media/8566/download/st-nrj6hf.PDF?v=4) specifies an **11.2 mm panel opening** for the threaded nose. The 6.35 mm dimension describes the plug. The 14.55 mm nut leaves about 0.48 mm to the bottom of the paper overlay. Check the trim and the nut against the actual case. The model omits nut threads and sticker thickness.

Rotating the jack 90° places its pins toward the right wall. The vertical PHONES board stands 16.2 mm high. Its carrier openings are reliefs for a fit check. Moving the LEVEL assembly 0.60 mm toward the front cleared the middle pins. The supplier jack has 0.50 mm minimum clearance to the LEVEL board, 1.10 mm to the potentiometer and 0.75 mm of vertical space to the USB board. The control itself clears the sample panel by about 0.24 mm. Check solder, board bow, alignment and shaft movement on a sample before committing these dimensions.

**Component height depends on position.** LINK pins at Y 23.93 leave 13.33 mm above the main PCB. With a proposed 3 mm allowance that leaves 10.33 mm under those pins. Reserve X 94–129, D 55–80, Y 16–28 for FLEX. Only 5.4 mm remains below it. Check the socket, removal path and route to the front antenna. From the top of Main, the bare lid leaves 66.90 mm of height in unoccupied areas. Under the recessed Betty mark this decreases to **66.30 mm** before allowances.

Check the two audio row boards as a pair. There is 5.70 mm between the opposing board faces, with a minimum **1.80 mm between bare pin tips**. Solder, insulation, connector tolerances and board bow must fit that gap. Check the small offsets between the nominal board planes and the supplier foot geometry. Use sample fixtures before assigning footprints or fixing the row pitch.

## Fan position and tests

Face the front. The trial airflow runs **right to left**, with exhaust on the left wall at D 65 and Y 48. The fan body covers D 45–85 and Y 28–68. The supplier CAD extends from X 6.117 to 18.50 including the projecting features. An internal bracket holds the fan on the lower half so the upper cover can lift away. Its four fixing axes are D 49 and 81 crossed with Y 32 and 64. Do not drill the case at those coordinates.

The stock case in the enclosure STEP has plain covers. The mixer model proposes seven 36 × 3 rounded slots in each wall at Y 30, 35, 45, 50, 55, 60 and 65. They leave the Y 40 split untouched. Confirm the bracket attachment, corner clearance, guards, cable route, side joint plates and rack obstructions. The supplied rotor is for packaging. It cannot predict airflow.

The supply now partially blocks the exhaust path. Check airflow over the module and access through the vents. Test passive cooling first. Measure temperatures in a loaded 2U tray, with and without the optional card, at the expected ambient limits. Repeat with the fan, blocked side access and fan failure. Measure microphone noise with gain high, fan speed changes and monitoring active. Record the thermal and acoustic data under [V11](../docs/validation/TEST-PLAN.md#v11-mixer-fit) before adopting a vent or fan.
