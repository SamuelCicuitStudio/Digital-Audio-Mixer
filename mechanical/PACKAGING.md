# Panel parts, board limits and cooling

[Handbook](../docs/README.md) · [3D viewer and STEP sources](README.md) · [Panel axes](../docs/architecture/visuals/panel-centres.csv) · [Panel and board DXF](panel-study.dxf) · [Physical checks](../docs/validation/TEST-PLAN.md#v11-mixer-fit)

**Fit study S015 · 14 December 2026.** The proposed Takachi UCS body measures **238 W × 80 H × 140 D mm**. The 218 × 90 main board can extend under the rear ports because those ports sit on higher boards. The tightest rear constraint under the network pins is 13.33 mm above the main PCB. The board outlines are starting sizes. None is a released layout.

![Main board below separate data, power and RF boards, two audio rows and left side exhaust](board-plan.svg)

## Panel selections

The twelve I/O jacks are specified. All other part numbers below are mechanical candidates. Rows marked **supplier** use the manufacturer's solids in the detailed local assembly. **Library** uses a part-specific KiCad 10 model in both assemblies. **Drawing** means project geometry based on a manufacturer's dimensions. Recheck mating parts, electrical limits and procurement before adopting the BOM.

| Location | Quantity and reference | Model and reasons for the choice |
| --- | --- | --- |
| I/O 01–12 | 12 × [Neutrik NCJ6FA-H](https://www.neutrik.com/en/product/ncj6fa-h) | Supplier. Horizontal combo receptacles, bottom row inverted. Keep the existing [voltage review](../docs/research/POWER.md#connector-voltage-review) open. |
| Main L/R | 2 × [Neutrik NC3MAH](https://www.neutrik.com/en/product/nc3mah) | Supplier. Dedicated male XLR outputs. Both rows put their tails toward the centre. |
| Summary | 1 × [Crystalfontz CFAL6448A-066BW](https://www.crystalfontz.com/product/cfal6448a066bw-64x48-small-graphic-oled) | Supplier. 64 × 48 white OLED, 18.46 × 18.10 glass, 13.42 × 10.06 active area. Show module ID and I/O totals. Check reading distance. |
| USB, LAN, SYS, SIG | 4 × [Kingbright WP710A10ZGDK](https://www.kingbrightusa.com/images/catalog/SPEC/WP710A10ZGDK.pdf) | Drawing. Green T-1 status lamps. Trimmed leads in the study. Leave per-channel levels in the app. |
| SYNC | 1 × [Kingbright WP710A10QBC-D](https://www.kingbrightusa.com/images/catalog/SPEC/WP710A10QBC-D.pdf) | Drawing. Blue T-1 in the same pitch. Check brightness and readability against the printed labels. |
| PHONES | 1 × [Same Sky SJ1-3523N](https://www.sameskydevices.com/product/resource/sj1-352xn.pdf#page=2) | Library. 3.5 mm stereo, 6 mm nose, 12 mm body width. Main L/R only. Use a small supported PCB and check plug shoulder clearance inside the recessed face. |
| WI-FI | 1 × [Amphenol RF 132289](https://www.mouser.com/datasheet/2/18/1/amphs06501_1-2259276.pdf) | Library. SMA end-launch bulkhead jack on an RF board. Match the external dual-band antenna to **standard SMA**. Verify polarity, nut, board stack and cable or hinge swing. |
| USB-C | 1 × [Amphenol 12401610E4#2A](https://www.amphenol-cs.com/product/12401610e42a.html) | Library. SuperSpeed-capable top-mount Type-C receptacle, 1.58 mm centre height. One PC device port. Verify insertion, board support and the high-speed channel to the controller. |
| ETHERNET | 1 × [Neutrik NE8FBH-M-Gb](https://www.neutrik.com/en/product/ne8fbh-m-gb) | Supplier. B-series horizontal RJ45 with magnetics. Green ring for wired Gigabit control. |
| LINK A/B | 2 × [Neutrik NE8FDH-M-Gb](https://www.neutrik.com/en/product/ne8fdh-m-gb) | Supplier. D-series horizontal locking RJ45 with magnetics. Blue rings identify the two mixer links. Their 32 mm spacing leaves 6 mm between 26 mm flanges. |
| DC IN | 1 × [Same Sky PJ-063AH](https://www.sameskydevices.com/product/resource/pj-063ah.pdf) | Library. Right-angle jack, 5.5 mm plug OD and 2.0 mm centre pin. The part rating of 24 V DC and 8 A bounds this candidate. Check supply tolerances, inrush, retention and polarity before specifying a supply. |
| POWER | 1 × [NKK MN11SS1W01](https://www.nkkswitches.com/wp-content/themes/impress-blank/search/inc/part.php?part_no=MN11SS1W01) | Drawing. Maintained SPST toggle, 6.5 mm hole, solder lugs. Use as an enable request to a rated power stage. The [single-pole drawing, A61](https://www.nkkswitches.com/pdf/MN_ToggleSections_DP.pdf#page=10) sets the envelope. Verify nut stack, terminals and both lever positions. |
| FLEX | 1 × removable project blank | A capped trial hole leaves the standard mixer free of the optional engineer transmitter and antenna. Confirm the retainer after choosing the TX connector. |
| Left exhaust candidate | 1 × [Noctua NF-A4x10 PWM](https://www.noctua.at/en/products/nf-a4x10-pwm/downloads) | Supplier. 40 mm square frame and 32 mm fixing pitch. The supplied CAD includes pads. Check fan supply, startup, control and the noise floor before choosing active cooling. |

**The RJ45s can accept similar plugs.** The colours and B/D housings help identification. They cannot prevent mispatching. The LINK parts assume a transformer-coupled physical interface. Check that assumption against [link timing, throughput, grounding and mispatch tests](../docs/architecture/LINKED-MIXERS.md) before committing the board. The connectors alone do not provide a chain protocol or PC aggregation.

## Panel seating

Use the [panel schedule](../docs/architecture/visuals/panel-centres.csv) for exterior axes measured down from the top. Use the [DXF](panel-study.dxf) for nominal **trial** openings. Include component depth from the panel’s inner face. A positive projection past the rim adds to overall transport depth.

- The OLED window centre is X 218, Y 15. The [module drawing](https://www.crystalfontz.com/products/document/3730/CFAL6448A-066BW_Datasheet.pdf#page=5) puts the active centre 1.92 mm above the glass centre. The trial window is 16 × 12.5. The straight tail reaches Y 46.97 and passes beside the LED column. The first LED is at Y 30. The glass to first LED collar gap is about 2.43 mm. The widest tail to LED collar gap in X is only 1.17 mm. Add a carrier, connector and strain relief and check viewing angle.
- PHONES uses a trial Ø6.4 opening. The LEDs use Ø3.2. Rear trial cuts are Ø6.7 for the SMA and blank, 10.2 × 4.7 for USB-C, 10.8 × 10 for DC and Ø6.5 for the toggle. The DC opening centre is 0.5 mm below the plug axis. Check boot widths, full engagement and switch access with neighbouring leads present.
- The [B-series drawing](https://www.neutrik.com/media/16786/download/20003659_-_NE8FBH-M-GB.pdf?v=2) gives a minimum Ø22 opening and 19.8 mm diagonal fixing offsets on each axis. Test Ø22.2. The [D-series drawing](https://www.neutrik.com/media/16785/download/20003790_-_NE8FDH-M-GB.pdf?v=1) gives a minimum Ø23.8 and a 19 × 24 fixing pattern. Test Ø24. Both use Ø3.2 trial fixings. In the supplier files, mounting planes are at local Z −2.70 and −2.55 respectively. The rear panel faces outward along negative world Z.
- **Hold machining.** At nominal seating the B-series model intersects the panel near the fixings by up to 0.611 mm. The D-series sample clears in CAD. Compare the [front fixing contacts](README.md#connector-checks). Inspect the physical features, compression, screw heads and grounding hardware before changing holes. Keep the case blank and grooves provisional.
- The detailed assembly reaches 2.96 mm beyond the front rim at the combo latches and 14.40 mm past the rear rim at the toggle in the modelled position. Allow **157.36 mm overall** in that pose before the antenna, plugs and cable bends. Check the rear rack lid with the lever in both positions.

## PCB placement limits

Use the front lower-left corner for X right and Y up. D runs back from the front rim and equals −Z in STEP. These values are outer limits for a first packaging pass with 1.6 mm boards. The [part bounds](part-bounds.csv) use the same frame. The [generator](population.py) places the boards. Carrier windows group pins for collision testing. Replace those windows with the actual connector footprints and support tabs in ECAD.

| Board | Width × depth | X interval | D interval | Y interval |
| --- | ---: | ---: | ---: | ---: |
| Main | 218 × 90 | 10–228 | 40–130 | 9–10.6 |
| Upper audio | 196 × 32 | 7.5–203.5 | 6–38 | 42.85–44.45 |
| Lower audio | 196 × 32 | 7.5–203.5 | 6–38 | 35.55–37.15 |
| PHONES | 22 × 22 | 207–229 | 7.1–29.1 | 11.9–13.5 |
| Ethernet and LINK | 96 × 33 | 85–181 | 99–132 | 25.85–27.45 |
| DC | 20 × 29 | 59–79 | 105–134 | 33.4–35 |
| USB | 20 × 24 | 185–205 | 110–134 | 36.82–38.42 |
| Wi-Fi feed | 14 × 24.5 | 215–229 | 109–133.5 | 38.02–39.62 |

The main PCB leaves 4.5 mm per side inside the nominal 227 mm span, 2 mm to the front carriers in depth and 5.25 mm to the inner rear face. Its underside is 6.5 mm above the flat floor on four example posts. The left front post lies below the fan in plan. Fit that fastener before the fan. Check post attachment, side plates, retention and actual tool access.

The KiCad PHONES jack shoulder originally entered the sheet by 1.0 mm. The revised carrier sits 1.10 mm farther inside, leaving a nominal 0.10 mm shoulder gap and 0.70 mm nose projection past the panel. Check the real jack against the drawing.

**Component height depends on position.** From the top of the main PCB, the rear data pins at Y 23.93 leave 13.33 mm. Using a proposed 3 mm assembly allowance gives **10.33 mm** for components under that pin field. Under the fan body allow at most 14.4 mm with the same allowance. Reserve the entire 35 × 25 FLEX footprint at X 10–45 and D 96–121. The trial space spans Y 16–28. Keep room for the socket and extraction path. The 66.9 mm to the upper cover is a geometric ceiling in unoccupied areas. Keep the air path open.

Check the two audio row boards as a pair. There is 5.70 mm between the opposing board faces, with a minimum **1.80 mm between bare pin tips**. Solder, insulation, connector tolerances and board bow must fit that gap. Check the small offsets between the nominal board planes and the supplier foot geometry. Use sample fixtures before assigning footprints or fixing the row pitch.

## Fan position and tests

Face the front. The trial airflow runs **right to left**, with exhaust on the left wall at D 65 and Y 48. The fan body covers D 45–85 and Y 28–68. The supplier CAD extends from X 6.117 to 18.50 including the projecting features. An internal bracket holds the fan on the lower half so the upper cover can lift away. Its four fixing axes are D 49 and 81 crossed with Y 32 and 64. Do not drill the case at those coordinates.

The stock case in the enclosure STEP has plain covers. The mixer model proposes seven 36 × 3 rounded slots in each wall at Y 30, 35, 45, 50, 55, 60 and 65. They leave the Y 40 split untouched. Confirm the bracket attachment, corner clearance, guards, cable route, side joint plates and rack obstructions. The supplied rotor is for packaging. It cannot predict airflow.

Test passive cooling first. Measure temperatures in a loaded 2U tray, with and without the optional card, at the expected ambient limits. Repeat with the fan, blocked side access and fan failure. Measure microphone noise with gain high, fan speed changes and monitoring active. Record the thermal and acoustic data under [V11](../docs/validation/TEST-PLAN.md#v11-mixer-fit) before adopting a vent or fan.
