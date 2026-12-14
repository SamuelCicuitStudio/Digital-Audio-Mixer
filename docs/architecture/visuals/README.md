# Mixer and receiver gallery

[Product guide](../PRODUCT-CONCEPT.md) · [Rack installation](23-rack.svg) · [Print mock-up](mockup-a4.pdf) · [Earlier drawings](../PRODUCT-CONCEPT.md#earlier-drawings) · [Session S017](../../progress/SESSION-LOG.md#s017)

[![Current front panel with two handles](../../../mechanical/front-view.png)](02-front.svg)

## Mixer

**Betty · BTY-12** · [A4 panel stickers](../../../mechanical/labels/Betty-labels-A4.pdf) · [Editable front](../../../mechanical/labels/front.svg) · [Editable rear](../../../mechanical/labels/rear.svg). The mixer uses a full-size 6.35 mm stereo PHONES jack.

| View | What to check |
| --- | --- |
| [Board plan](../../../mechanical/board-plan.svg) · [Part list](../../../mechanical/PACKAGING.md) | Panel component models, PCB heights, left fan and vent allowances |
| [3D model and viewer](../../../mechanical/README.md) · [Orthographic views](29-envelope.svg) | Body, removable covers, panel recess and example S feet |
| [Reference pattern](print-reference.svg) · [Panel contact detail](30-panel-check.svg) | Confirm Neutrik seating and fixing clearances on a sample |
| [Chassis dimensions](26-chassis.svg) · [Feature coordinates](panel-centres.csv) | 238 × 80 × 140 mm body, connector positions and depth allocation |
| [Front drawing](02-front.svg) | Twelve NCJ6FA-H sockets in two rows of six, two fixed Main XLRs, antenna positions, Ethernet, USB-C, PHONES and LEVEL |
| [Rear](03-rear.svg) | LINK A and B plus switched C14 AC entry |
| [Standard and optional kit](27-flex.svg) | Empty slot, card appearance and insertion, antenna access and installed TX |
| [Radio paths](22-radio.svg) · [One card across six mixers](28-linked-cue.svg) | The optional card sends a single stereo cue to the engineer. Phone monitoring stays on Main L/R. |
| [Top](04-enclosure.svg) · [Both sides](05-side.svg) | [Recessed Betty mark](../../../mechanical/lid-view.png) and stock side profiles before vent cuts |
| [Connector key](06-connectors.svg) · [Dimensions](07-dimensions.svg) | [XLR or jack in either direction](../PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h), plug spacing and labels |
| [Rack installation](23-rack.svg) | One compact module per 2U tray |
| [Maximum stack](16-stack.svg) · [Physical totals](25-scale.svg) | Six modules including master, five jumpers and one USB device |
| [End master](20-daisy.svg) · [Middle master](21-middle.svg) | Computer connection on two-, three- and six-box examples |
| [Patch planner](../patch-planner.html) · [Direction examples](19-allocation.svg) | Choose the direction and plug for each of the twelve sockets |

## Optional FLEX Monitor and live use

[![Empty motherboard slot and removable FLEX Monitor kit](27-flex.svg)](../WIRELESS-MONITORING.md)

| View | What to check |
| --- | --- |
| [FLEX Monitor RX fronts](08-receivers.svg) | Two alternative designs for the engineer’s RX |
| [Back and edges](09-receiver-views.svg) · [Dimensions](10-receiver-dimensions.svg) | Clip, side wheel, power, headphone and charging ports |
| [Common scale](13-comparison.svg) | Compare front elevations and appearance |
| [Listening paths](17-listening.svg) | The optional engineer cue is independent of the band’s wired AUX mixes. Mixer jack, phone and PC carry Main L/R. |
| [Show setup](18-ecosystem.svg) · [Range selection](24-range.svg) | Route I/O 09–10 to a wired in-ear amplifier in the example patch. Match the radio range on the engineer’s receiver. |

![Fixed Main playback, the sound engineer’s wireless receiver and the live band’s wired AUX mix](17-listening.svg)

## Rebuild and print

Run `node docs/architecture/visuals/build.mjs` from the project root. The [generator](build.mjs) uses Node.js built-ins to check the [chassis geometry](chassis.mjs) and write 29 self-contained SVGs and a [CSV of feature positions](panel-centres.csv). Edit dimensions and reservations in the geometry file, then update the captions and [decision record](../../decisions/ADR-008.md) together. It leaves photos, archives and the PDF unchanged.

The [A4 mock-up](mockup-a4.pdf) includes [both panels](print-panels.svg), [sides and receivers](print-sides.svg) the [footprint](print-plan.svg) and the [connector pattern](print-reference.svg). The standard front template shows the Wi-Fi mount and FLEX blank. Page two includes the optional 40 × 50 mm RX faces. Export the four SVGs in that order using Chromium, A4 landscape, zero margins, no headers and 100% scale. Check each 50 mm bar before the [fit procedure](../PRODUCT-CONCEPT.md#fit-check).

## Earlier mixer renders

The [earlier front render](01-compact.png) predates the handles and front control ports. The [S011 twin-antenna render](03-rear-antennas.png) illustrates the appearance with the optional TX antenna installed. The [earlier receiver pair](08-receiver-hero.png), [hand](11-hand.png) and [belt](12-belt.png) predate the size and pairing changes. Use the [current RX dimensions](10-receiver-dimensions.svg) for fit checks.

The [S010 rear render](../archive/03-compact-rear-s010.png) and [USB surface study](../archive/22-surface-s010.svg) show the previous USB host proposal. The [current front](02-front.svg) carries USB-C, Wi-Fi and the FLEX position. The [S010 prompt record](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/4a9633548c256f44025395c8123304d19754831741dabb43047a1e0fdef8e3ec/docs/architecture/visuals/README.md#render-prompts) retains the earlier rear prompt.

The S008 [family](14-family.png), [front](01-hero.png), [rear](03-equipment.png) and [rack installation](23-installed.png) show the earlier styling. Those images show retired fixed banks. Use the [compact layout](26-chassis.svg) for current fit checks.

## Render prompts

Archived references for the earlier renders only. Use the [current panel drawings](print-panels.svg) for future renders.

The nine PNGs are AI-generated styling studies. Read coordinates and labels from the editable drawings. The [earlier prompt record](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/8ea26e7421b3dd84af3e1fa4041f3dbdc69f1d93e445aa2c94c69550e10ba5ec/docs/architecture/visuals/README.md#render-prompts) covers the earlier receiver styling.

<details>
<summary>S010 compact mixer render</summary>

The reference was the [earlier front view](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/0a2e7b8eb9a209930837f8469a24fa3b420f302aaab8f3de813a7056c9bcaeb6/docs/architecture/visuals/02-front.svg) rasterized at 1180 pixels wide.

```text
Make a photorealistic engineering product hero shot based EXACTLY on the dark physical mixer inside this attached dimensioned panel illustration.
Preserve connector count, two-row 6+1 grid, individual labelling, status panel and scale positions exactly.
Remove all surrounding poster text, diagrams and titles.
Only the compact 238 mm wide, 80 mm high, 140 mm deep satin black powder-coated aluminium desktop mixer on a light warm grey seamless tabletop with a soft shadow, no rack ears or cables.
Slightly elevated frontal studio photograph, level straight onto front panel with a glimpse of flat black top, softbox reflections.
Landscape composition, the box fills most of the frame with a narrow clean margin, professional realistic machined edges and tiny screws.
The front face is 3 times as wide as tall.
Strictly two rows.
Each row has exactly six BLACK FEMALE COMBO XLR sockets with three small circular receptacle holes around one large central metal-lined quarter-inch TRS jack in EVERY socket.
Upper row latches above, bottom row latches below.
Print these six labels across the top above the six combos in small crisp white lettering: "I/O 01" "I/O 02" "I/O 03" "I/O 04" "I/O 05" "I/O 06".
Under bottom row: "I/O 07" "I/O 08" "I/O 09" "I/O 10" "I/O 11" "I/O 12".
After the six identical combo columns, there is one additional separate seventh column, bounded by thin cyan lines, with only two male XLR sockets one over the other, each with three gold pins.
Upper label "MAIN L", lower label "MAIN R".
Far right strip as in reference: a tiny cyan display "M01" and "6 IN 6 OUT", five tiny shared round lights vertically, "USB" "LAN" "SYNC" "SYS" "SIG", one small headphone jack "PHONES".
Total of 14 large connectors and one small phones jack.
No logo, no knobs, no sliders, no individual LEDs, no surrounding text.
```

</details>

<details>
<summary>S011 rear render with antennas</summary>

The reference was the [S011 rear drawing](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/b5aae54081dcf27c62956165cb0f2fbabe8d8ccedc85991cc6afc2181df56d11/docs/architecture/visuals/03-rear.svg), rasterized at 1140 pixels wide.

```text
Generate a photoreal industrial design product photograph of the BACK of the compact digital audio mixer in this attached drawing.
Use the precise arrangement of the black device and its two mounted rod antennas as the design.
Remove ALL surrounding infographic titles, captions, arrows, callouts, and lines.
Only the product, clean light warm gray studio tabletop with a soft shadow.
Matte black slightly textured powder-coated metal enclosure 238 mm wide by 80 mm high by 140 mm deep.
The rear face is THREE times as wide as tall.
Camera nearly head-on, centered and level, slightly elevated to show just a small sliver of the plain top.
Landscape studio photograph, camera fills the frame with the entire product, narrow breathing room on all sides.
Both antenna tips completely in frame.
High-end pro sound hardware with large clear small print labels directly on the panel.
Match the reference layout very precisely.
Two mounted black articulated whip antennas angled slightly away from each other extending above the case.
Each has a distinct collar color matching its lower port label.
The antenna on the far LEFT has a lavender purple band and a purple ring around its connection with text "WI-FI" and "HOTSPOT" BELOW it.
The antenna on far RIGHT has an amber orange band and ring with orange "RF TX" and "MONITOR" BELOW it.
Between these antennas is ONE evenly spaced horizontal row of exactly SIX components.
LEFT TO RIGHT between the two antennas: 1) exactly ONE small oval USB Type-C port with blue tongue, label "USB-C" above and "TO PC" below.
2) exactly ONE standard rectangular RJ45 network socket with eight gold contacts and thin green outline, "ETHERNET" in green above, "CONTROL" below.
3 and 4) Exactly TWO identical rugged metal locking network sockets with circular silver surrounds, rectangular RJ45 center opening each with eight gold contacts and black square flange with corner screws, fine cyan border, labelled "LINK A" and "LINK B" in cyan above, with a shared caption "MIXER CHAIN" in cyan underneath the pair.
5) round DC barrel inlet labelled "DC IN" above.
6) black I/O vertical rocker switch labelled "POWER" above, "ON / OFF" below.
The two antennas at the ends and the six components between them are all on the same horizontal centre line.
Preserve labels and color accents.
Only the two visible antennas, no additional connectors or cables, absolutely no USB-A port, no audio connector, no window, no extra text.
No logo.
```

</details>

### Archived S008 prompts

<details>
<summary>Front of the 2U mixer</summary>

Reference — 02-front.svg

```text
Turn this exact mixer drawing into an ultraprecise photorealistic studio product hero shot for a
professional live sound catalogue. The provided diagram is authoritative for front geometry and
silkscreen. Discard titles and margins. Do not reinterpret its layout. Show one WIDE, slim 19-inch
2U rackmount mixer, 483 mm wide by 86 mm high and 160 mm deep. Front nearly face on, camera
centred, slightly from above so we see some unmarked matte black metal lid and four shallow
rectangular corner recesses. Full wide satin-black rack ears with TWO horizontal mounting slots at
each end. A broad rectilinear metal enclosure with subtly softened edges. Fine matte black powder
coat, narrow metal edge highlight, realistic precise black screws, cyan separators and crisp white
silkscreen. Bright softbox lighting from left, light gray seamless background, well grounded
shadow. Extra-wide 3:1 frame tight on product, entire object visible.
Follow reference exactly for the 26 jacks. TWO straight rows of THIRTEEN round connectors, followed
by status column. Left bank 2 rows of SIX female XLR/TRS combo mic inputs with round centre phone
jack holes and small silver release tabs. Fine cyan vertical divider. Middle bank 2 rows of SIX
male XLR outputs, with three distinct metallic pins projecting inside each shell, no centre hole,
no tabs. Fine cyan divider. Separate column TWO additional male XLRs for Main. Label beneath each
connector with these exact labels, top: IN 1, IN 2, IN 3, IN 4, IN 5, IN 6 | AUX 1, AUX 2, AUX 3,
AUX 4, AUX 5, AUX 6 | MAIN L. Bottom: IN 7, IN 8, IN 9, IN 10, IN 11, IN 12 | AUX 7, AUX 8, AUX 9,
AUX 10, AUX 11, AUX 12 | MAIN R. Main labels cyan. Very narrow status section on far right with
small display M01, LINK OK, CUE TX; vertical 5 tiny lamps labeled USB LAN SYNC SYS SIG, then only a
single round headphone jack labeled MAIN. No LEDs beside audio connectors. No knobs. No cables. No
writing outside mixer.
```

</details>

<details>
<summary>Rear equipment connections</summary>

Reference — 03-rear.svg

```text
Photorealistic professional studio photo of the REAR of a wide 19 inch 2U rackmount digital audio
mixer. Use the attached orthographic drawing as the exact model: copy every jack and label at
precisely the drawn locations, nothing more. Ignore the text outside the product. Rear face 442 mm
wide, 86 mm high, 160mm deep. Straight-on slightly elevated camera centred on the back panel, some
flat dark lid showing, four shallow small rectangular stacking recesses near corners. Fine matte
black powder-coated metal with subtle radius, thin vertical silver highlights at edges. Very light
grey seamless background with softbox lighting, realistic grounding shadow. One row of ports left
to right: tiny brass antenna fitting WI-FI 1, small USB-C labeled PC 3.0, USB-A labeled HOST, green
accented rectangular Ethernet jack CONTROL, two cyan-accented rugged round locking RJ45 jacks
labeled LINK A and LINK B, a round DC IN socket, one black rocker switch POWER, tiny brass fitting
WI-FI 2. Slim flush black rectangular window marked MON TX just above USB ports. Keep all exact
header labels LAN EXPANSION POWER. No microphone jacks or other ports, no cables, no antennas
fitted, no lights, no branding. Only this single rear panel view. Make it feel as real as a premium
equipment catalogue product photo. Panoramic 3:1 landscape with all corners of the wide product
inside frame, no text outside product.
```

</details>

<details>
<summary>Rack installation</summary>

Reference — 01-hero.png

```text
Edit the reference photo to show this exact product installed in a touring road rack. Lock the
camera directly facing the rack. Keep the ENTIRE long front from the reference photo exactly the
same. Use the full width of the road rack. No shelves or access gaps at either side of the product.
The black mounting ears on the two ends now have real rack screws in the four slots attaching it
flush to the vertical rails of a 19-inch case. The product, exactly as in the photo and matching
every connector and label, is the full width of the rack. No cable plugged in. Add one narrow black
perforated rack blank just below it. Close-up of a professional touring flight case with brushed
aluminium edging, black corner protectors, standing backstage, concert stage bathed in softly
defocused indigo and amber light in the distant background. Same metallic material of the black
mixer and cyan silk screen. The subject is entirely visible. Crisp realistic product detail,
landscape frame 2.4:1. Preserve 2 rows of SIX female combo connectors on left, labelled IN 1
through IN 12, 2 rows of SIX male XLR AUX 1 through AUX 12 with three gold metal pins each, plus
MAIN L and MAIN R male jacks with pins, plus a narrow strip with M01 summary screen, five small
system indicators, and MAIN headphone socket. No additional equipment or words outside the
product.
```

</details>

<details>
<summary>Mixer and receivers</summary>

Reference — 01-hero.png and 08-receiver-hero.png

```text
Extend the studio product photograph in image 1 to the right, adding two very small receivers
standing to the right on the same grey floor, using image 2 for the exact receiver appearance.
Product family portrait. The original rack mixer must remain absolutely unchanged from image 1 in
its entirety, wide horizontal enclosure viewed from the front, preserve all 26 XLRs and exact
legends. 2 rows of 6 female combo inputs labelled IN 1 to IN 12, 2 rows of 6 male AUX outputs
labelled AUX 1 to AUX 12, MAIN L MAIN R, small M01 screen and MAIN jack. Preserve black mounting
ears with slots. The two matching black belt receivers to the right of this mixer should be
miniature. Each one is a mere 9% as wide as the mixer including the ears and 75% as tall as its
front panel, one no screen, one with the tiny IN 04 VOCAL display. Keep the three devices side by
side on the same baseline, no overlaps or cables. Matching seamless studio grey background and
gentle grounding shadows. Complete products, sharp focus, ultra-wide landscape frame ratio 3:1,
tidy whitespace. No additional words outside products.
```

</details>
