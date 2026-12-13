# Mixer and receiver gallery

[Product guide](../PRODUCT-CONCEPT.md) · [Rack installation](23-installed.png) · [Print mock-up](mockup-a4.pdf) · [Earlier drawings](../PRODUCT-CONCEPT.md#earlier-drawings) · [Session report](../../progress/S007-REPORT.md)

![Proposed compact mixer and both receiver versions](14-family.png)

## Mixer

| View | What to check |
| --- | --- |
| [Front render](01-hero.png) · [Front drawing](02-front.svg) | Twelve female combo inputs, small status display, shared lights and MAIN headphone jack |
| [Rear render](03-outputs.png) · [Rear drawing](03-rear.svg) | Twelve male AUX and two male Main outputs |
| [Top](04-enclosure.svg) · [Both sides](05-side.svg) | Locating pockets, service access, transmitter window and vents |
| [Connector key](06-connectors.svg) · [Dimensions](07-dimensions.svg) | Plug spacing and labels |
| [Rack render](23-installed.png) · [Tray and cable bays](23-rack.svg) | One box per open tray, with clearance on each side |
| [Maximum stack](16-stack.svg) · [Physical totals](25-scale.svg) | Six modules including master, five jumpers and one USB device |
| [End master](20-daisy.svg) · [Middle master](21-middle.svg) | Computer connection on two-, three- and six-box examples |
| [Active channel examples](19-allocation.svg) · [Motorized surface](22-surface.svg) | App state and an external eight-fader surface |

## Receiver and live use

| View | What to check |
| --- | --- |
| [Receiver pair](08-receiver-hero.png) · [Fronts](08-receivers.svg) | Screen-free and small display versions |
| [Back and edges](09-receiver-views.svg) · [Dimensions](10-receiver-dimensions.svg) | Clip, side wheel, power, headphone and charging ports |
| [Hand](11-hand.png) · [Belt](12-belt.png) | Illustrative wearable scale |
| [Common scale](13-comparison.svg) · [Product family](14-family.png) | Compare front elevations and appearance |
| [Engineer at work](15-engineer.png) · [Listening paths](17-listening.svg) | Mixer jack, phone and PC carry Main L/R. Only the receiver plays an app-selected cue. |
| [Show setup](18-ecosystem.svg) · [Range selection](24-range.svg) | Choose a source in the app. Match the wireless range on the receiver. |

![Wired and wireless listening choices](17-listening.svg)

## Rebuild and print

Run `node docs/architecture/visuals/build.mjs` from the project root. The [generator](build.mjs) uses Node.js built-ins and emits 22 self-contained SVG files with native text and shapes. Edit shared definitions in the generator before rebuilding. It leaves photos, archives and the PDF unchanged.

For [A4 sheets](mockup-a4.pdf), print [front and rear](print-panels.svg) and [sides and receivers](print-sides.svg) as two landscape pages at 100%, with zero page margins and no headers or footers. The PDF uses Chromium print output. Verify both 50 mm bars before using the cutouts. See the [fit procedure](../PRODUCT-CONCEPT.md#fit-check).

## Render prompts

The eight published PNGs are AI-generated industrial design concepts made with built-in image generation. Use the vector drawings to read labels, measure approximate scale or count ports. The studio and venue scenes illustrate appearance. The two intermediate prompts below explain the earlier screen-free mixer composition. The current mixer includes a summary display.

<details>
<summary>First compact mixer</summary>

References used — Front and side drawings before the display revision.

```text
Photorealistic industrial design concept photograph of one tiny professional stagebox mixer, studio
catalogue. The two attached orthographic drawings are the authoritative front and side elevations.
Copy image 1 EXACTLY as the front, omit all captions and page furniture, use ONLY the vented face
at the right of image 2 as the right wall. Show the complete single 240 mm wide by 84 mm high by
145 mm deep rectangular unit in slightly elevated front three-quarter view from right, front
dominant, 19 degrees sideways and 17 degrees from above. Exactly TWO horizontal rows of SIX
generously sized black female XLR/TRS combo mic inputs each, big round quarter inch centre holes,
silver latch release tabs at top. NO OTHER audio sockets visible. Labels in white beneath sockets:
upper "IN 1" "IN 2" "IN 3" "IN 4" "IN 5" "IN 6", lower "IN 7" "IN 8" "IN 9" "IN 10" "IN 11" "IN
12". Far right of front has only a single fine cyan vertical divider and a slim vertical status
column with exactly five small lit indicators labeled USB, LAN, SYNC, SYS, SIG from top to bottom.
No lights near individual inputs, no knobs. All other connector panels hidden. Right wall has nine
narrow black vertical vent slots plus one sealed dark inset patch with short cyan line over tiny
white text MON TX. Fine matte black powder coated metal, silver sliver edge guards, radiused
corners, tiny corner screws, clean blank flat top with only four small shallow rounded rectangular
stacking recesses near corners. No branding, no decoration. Unplugged. No antennas visible. Cool
soft studio light picks up subtle textures, premium engineering photo, crisp real manufactured
detail with soft grounding shadow on very light cool grey seamless background. Wide landscape
composition. All four corners fully inside frame, no extra objects, no external
typography.
```

</details>

<details>
<summary>Receiver pair</summary>

References used — Receiver front drawing.

```text
Produce an elegant photorealistic concept product shot of the two miniature wearable professional
audio monitoring receivers drawn on the reference. Copy these exact designs as real devices,
omitting page furniture and all text outside the products. One screenless variant on left with
blank matte black panel above the arrow buttons, one tiny OLED variant on right showing exactly "IN
04" over "VOCAL" on the screen. Same very small size, both upright, standing side by side, front
faces towards camera, slightly turned to see a little right edge and a sliver of the top edge on
each. Landscape product catalogue photo. Each is only 45 mm wide by 65 mm high by 15 mm thick with
a thin shirt clip on back out of sight. Black fine satin texture, gently rounded matte metal,
subtle silver edge, cyan hairline above two tiny lit status lamps with white LINK and BAT labels.
Both have two tactile arrow keys below the display area and one wide MUTE button. At top of each
the only opening is a flush 3.5 mm headphone jack towards left. Inset knurled volume thumbwheel
with cyan line revealed through the upper right edge, tiny recessed edge power button below it. NO
antenna protrusion, no cables, no brands or logo, no other objects. Grounding shadows and premium
studio softbox light on a very pale grey seamless background. Realistic sharp engraved detail,
maintain the exact industrial design, layout and proportions. Leave clear margin around the
devices.
```

</details>

<details>
<summary>Screen-free receiver in hand</summary>

References used — Receiver pair.

```text
Create one realistic landscape editorial close-up photograph, a scale study for a very small 45mm
wide x 65mm high x 15mm thick wireless audio receiver. An adult person's natural open palm holds
ONLY the screenless device on the LEFT in the attached design. It occupies just half the width of
the open palm, similar to a very small matchbox. Look down at entire open hand from wrist to
fingertips, adult dark brown skin, natural relaxed pose, unmistakable physical scale. Subject is
the tiny matte black object with exact front face facing camera and a subtle sliver of the right
edge. Preserve the thin cyan line, LINK and BAT lights, perfectly blank screenless space, small
right edge knurled wheel with cyan line, two triangle buttons and MUTE. NO display, no other
product, no cables, no text outside the product. Soft overcast lighting and subtle neutral pale
warm grey studio backdrop with slightly out of focus dark cuff.
```

</details>

<details>
<summary>Receiver on belt</summary>

References used — Receiver pair.

```text
Make a realistic professional audio lifestyle photo in landscape orientation. Tight detail at waist
level of an adult sound engineer at a live music venue wearing dark charcoal denim trousers, black
belt and tucked dark shirt. Clipped onto the outside of the belt is ONLY the tiny advanced receiver
shown on RIGHT of the reference photo. Faithful exact copy including cyan line, two status LEDs
LINK BAT, tiny display "IN 04" "VOCAL", both arrow buttons and MUTE button, wheel on right upper
edge. Only 45mm wide and 65mm high, 15mm thick, about one and a half belt widths tall. The spring
clip slides over the belt and is hidden behind the device. A single slim, fully inserted mini-jack
plug comes out of top left of receiver and a thin black headphone cable runs upward out of frame.
Unit sits flat and secure. Crisp close-up on the wearable, natural fabric textures, stage lights
softly blurred in background, believable scale. No face, no visible skin required, no brands,
graphics or other products.
```

</details>

<details>
<summary>Engineer at the event</summary>

References used — Belt study.

```text
Photorealistic editorial documentary photo at a professional live concert, a demonstration of
hands-on monitoring by the sound engineer. Image 1 shows the exact miniature 45 × 65 mm receiver
clipped to the belt. Use it precisely at that small size, on a black belt on the near hip.
Landscape 3:2 medium close side view of a focused adult Black live audio engineer from top of head
to hips on left, wearing a dark tucked short sleeve shirt and over-ear black wired studio
headphones. A single thin visible black wire travels down from the left headphone earcup along the
front of the dark shirt directly to the mini jack at TOP of the tiny black OLED receiver on their
belt as in reference, fully visible. The engineer is facing right looking at a smartphone held at
chest height, its screen visible at an angle to camera with a dark multichannel mixer app with slim
cyan/green faders and a highlighted vocal channel. No wire goes to phone. Engineer touches a fader.
Keep the engineer and the phone in sharp focus. At right in background on a small stage two fully
clothed adult musicians softly out of focus using in-ear monitors, an electric guitarist and a
singer with microphone. Stage truss, black PA cabinets, warm key light and rich steel blue accents,
natural event lighting, convincing professional live audio use. No overlay, no extra devices on
belt, no logos, no collage.
```

</details>

<details>
<summary>First family composition</summary>

References used — First compact mixer and receiver pair.

```text
A single crisp photorealistic product design catalogue cover in a wide landscape frame on a cool
white seamless studio background. Show the original audio equipment family together at their
correct relative scale. Place the ONE mixer in image 1, identical to it, at left and the matching
TWO tiny pocket monitoring receivers from image 2 standing side by side to the right of it. The
three devices on one baseline, same focal plane, subtle contact shadows. SCALE CRITICAL: whole
mixer width 240 mm, height 84 mm, depth 145 mm. Each receiver width only 45 mm and height 65 mm
(each is 19 percent as wide as mixer, and three quarters its height), thickness only 15 mm. Angle
and perspective as in the reference images. Do not change any ports, LEDs or inscriptions. Exactly
TWO rows of SIX female XLR/TRS inputs with silver latches on the mixer (top IN 1 to IN 6 and lower
IN 7 to IN 12), the same slim right column of status lamps USB LAN SYNC SYS SIG, same nine vent
slits on right wall and four shallow lid recesses. One blank screenless mini receiver, one with
small screen reading IN 04 over VOCAL. Keep exact matte black texture, cyan accents, white legends,
edge highlights. Balanced premium softbox lighting, slight natural shadow under products. No extra
objects, no printed text or graphics outside products, no cables, no people, no cropping. Aspect
ratio 2.4:1 landscape.
```

</details>

<details>
<summary>Current mixer front</summary>

References used — First compact mixer and revised front drawing.

```text
Revise the studio concept photo of the mixer from reference 1. Preserve the exact camera angle,
lighting, metal finish, top recesses, vents and industrial design. Replace the front face with
EXACTLY the new face from reference 2. Precisely copy the new right-hand status panel of image 2:
thin cyan vertical line, tiny rectangular black OLED status display at the TOP reading "M01" in
cyan on the first line, "LINK OK" white on second, "CUE TX" green on third. Under the screen, FIVE
much more closely spaced tiny LEDs labeled USB, LAN, SYNC, SYS, SIG. At the base of this column add
one small circular headphone jack with "MAIN" printed below. Shift the XLR jacks slightly to the
left to make room. The 12 black female XLR / TRS combo sockets with silver release and centre holes
MUST stay in two rows of SIX as in both references, top row IN 1 IN 2 IN 3 IN 4 IN 5 IN 6, bottom
IN 7 IN 8 IN 9 IN 10 IN 11 IN 12. No individual level LEDs. No wire, no branding, no captions, no
antennas. Single wide photorealistic product photo showing whole mixer, clear uncropped
margins.
```

</details>

<details>
<summary>Rear output panel</summary>

References used — Rear drawing and first compact mixer.

```text
Single photorealistic industrial design studio hero shot of the REAR OUTPUT side of a professional
small digital stagebox. Copy the FIRST drawing faithfully and exactly as the entire visible panel.
Its rear face is 240 × 84 mm. Second photo is for black texture / light / radiused corners and
silver edges ONLY. Completely ignore its front face. This image shows NO INPUTS. All fourteen
connectors must be MALE balanced XLR receptacles with three prominently projecting narrow brass
metal pins INSIDE each circular black shell. Distinct pin shafts visible, bright highlights at
ends. Never holes, never combo jacks, no latch tabs. Exactly TWO ROWS OF SEVEN male XLR outputs per
row. Under each connector precise white text. Upper row left to right "AUX 1" "AUX 2" "AUX 3" "AUX
4" "AUX 5" "AUX 6" then fine vertical cyan divider then "MAIN L" in cyan. Lower row "AUX 7" "AUX 8"
"AUX 9" "AUX 10" "AUX 11" "AUX 12" then cyan divider then "MAIN R". No lights, no display, no other
ports. Camera centred horizontally on the rear panel, slightly elevated to show strong perspective
on projecting pins and some of the flat top with four shallow alignment recesses. No side wall
visible. Light cool grey seamless background. Professional engineering catalogue product
photography, no typography outside the product, no other objects, no cropping. Landscape
2:1.
```

</details>

<details>
<summary>Rack installation</summary>

References used — Current mixer front and rack drawing.

```text
Photorealistic installation concept image of the exact mixer in image 1, mounted in a 19 inch road
rack as shown in the upper drawing of image 2. A single mixer centred on a professional low black
metal 2U support shelf bolted into the two silver-edged vertical rails of a compact black touring
rack flight case. Show the front head-on, a tiny bit from above, in a venue with soft cool
out-of-focus stage lighting behind the rack. The entire rack width is visible. Rack width is twice
the width of this mixer. Leave an OPEN ACCESS BAY of dark negative space at left and another open
bay to right of the mixer on its tray, framing the mixer on the same shelf, like the diagram. A
couple of thin data cables into the LEFT side wall of the unit can be glimpsed in the left access
bay. Clear air to the right. Mounting ears and screws on both sides of the SHELF, subtle textured
surfaces. No other electronics, no input cables, no accessories, plain narrow vented rack blank
above, no brand or advertising. EXACTLY COPY THE ORIGINAL FRONT from image 1: two rows each of SIX
jet black round female combo sockets with latch tabs and legible white labels IN 1 to IN 6 top and
IN 7 to IN 12 bottom. Same small right OLED "M01" "LINK OK" "CUE TX", five pinprick LEDs and MAIN
headphone jack. No knobs. Sharp, premium, realistic, utilitarian, clearly rack-mounted. Landscape
2:1 crop around the rack, no captions outside the product.
```

</details>

<details>
<summary>Current family composition</summary>

References used — First family composition and current mixer front.

```text
Precise product photo edit of image 1 for the official concept catalogue. KEEP everything exactly
as in the first reference except replace just the mixer with the UPDATED MIXER from photo 2
including its small OLED display, closely spaced status LEDs and extra MAIN headphone jack.
Reproduce the exact front from photo 2. Retain exactly twelve female inputs in 2 rows of 6, label
them IN 1 through IN 12. Copy the new thin cyan rule and tiny screen reading M01 / LINK OK / CUE
TX, then five tiny lights USB LAN SYNC SYS SIG then the circular headphone jack with "MAIN" under
it. Do not change the two receivers on the right or their markings. Each receiver is about 19% of
the mixer face width, 77% its height. Same clean gray background, matte black professional finish,
2.4:1 wide aspect ratio. No extra text or objects.
```

</details>
