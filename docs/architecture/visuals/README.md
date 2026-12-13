# Mixer and receiver gallery

[Product guide](../PRODUCT-CONCEPT.md) · [Rack installation](23-rack.svg) · [Print mock-up](mockup-a4.pdf) · [Earlier drawings](../PRODUCT-CONCEPT.md#earlier-drawings) · [Session S009](../../progress/SESSION-LOG.md#s009)

[![2U Hammond chassis layout and depth allocation](26-chassis.svg)](../../decisions/ADR-008.md)

## Mixer

| View | What to check |
| --- | --- |
| [Chassis dimensions](26-chassis.svg) · [Feature coordinates](panel-centres.csv) | 431.80 × 88.34 × 203.44 mm body, bracket clearance and internal depth zones |
| [Front drawing](02-front.svg) | Twelve female combos, twelve male AUX, two male mains, status display and fixed MAIN headphone jack |
| [Rear drawing](03-rear.svg) | USB, control, expansion, Wi-Fi, monitor transmitter window and power |
| [Top](04-enclosure.svg) · [Both sides](05-side.svg) | Plain stock lid and unvented walls |
| [Connector key](06-connectors.svg) · [Dimensions](07-dimensions.svg) | Plug spacing and labels |
| [Rack ears and cable routing](23-rack.svg) | Removable ears, 2U chassis and no side cables |
| [Maximum stack](16-stack.svg) · [Physical totals](25-scale.svg) | Six modules including master, five jumpers and one USB device |
| [End master](20-daisy.svg) · [Middle master](21-middle.svg) | Computer connection on two-, three- and six-box examples |
| [Active channel examples](19-allocation.svg) · [Motorized surface](22-surface.svg) | App state and an external eight-fader surface |

## Receiver and live use

| View | What to check |
| --- | --- |
| [Receiver pair](08-receiver-hero.png) · [Fronts](08-receivers.svg) | Screen-free and small display versions |
| [Back and edges](09-receiver-views.svg) · [Dimensions](10-receiver-dimensions.svg) | Clip, side wheel, power, headphone and charging ports |
| [Hand](11-hand.png) · [Belt](12-belt.png) | Illustrative wearable scale |
| [Common scale](13-comparison.svg) | Compare front elevations and appearance |
| [Engineer at work](15-engineer.png) · [Listening paths](17-listening.svg) | Mixer jack, phone and PC carry Main L/R. Only the receiver plays an app-selected cue. |
| [Show setup](18-ecosystem.svg) · [Range selection](24-range.svg) | Choose a source in the app. Match the wireless range on the receiver. |

![Wired and wireless listening choices](17-listening.svg)

## Rebuild and print

Run `node docs/architecture/visuals/build.mjs` from the project root. The [generator](build.mjs) uses Node.js built-ins to check the [chassis geometry](chassis.mjs) and write 24 self-contained SVGs and a [CSV of feature positions](panel-centres.csv). Edit dimensions and reservations in the geometry file, then update the captions and [decision record](../../decisions/ADR-008.md) together. It leaves photos, archives and the PDF unchanged.

The [A4 mock-up](mockup-a4.pdf) has three landscape sheets. Export [left ends](print-panels.svg), [right ends](print-right.svg) and [sides and receivers](print-sides.svg) at 100% with zero page margins and no headers or footers. The PDF uses Chromium print output. Verify all three 50 mm bars. Cut sheet 2 along the crosses and overlay it on sheet 1 as described in the [fit procedure](../PRODUCT-CONCEPT.md#fit-check).

## Earlier mixer renders

The S008 [family](14-family.png), [front](01-hero.png), [rear](03-equipment.png) and [rack installation](23-installed.png) show the earlier styling. The case dimensions, rack ears and row orientation have since changed. Use the [Hammond layout](26-chassis.svg) for fit checks.

## Render prompts

The eight published PNGs are AI-generated industrial design concepts made with built-in image generation. Use the vector drawings to read labels, measure approximate scale or count ports. The studio and venue scenes illustrate appearance. The [previous prompt record](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/8ea26e7421b3dd84af3e1fa4041f3dbdc69f1d93e445aa2c94c69550e10ba5ec/docs/architecture/visuals/README.md#render-prompts) covers the unchanged receiver, hand, belt and engineer images. The four S008 renders use built-in image generation and these prompts.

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
