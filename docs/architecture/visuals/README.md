# Illustration sources

The [eight-view guide](../PRODUCT-CONCEPT.md) shows the current design. The [earlier versions](../PRODUCT-CONCEPT.md#earlier-drawings) are retained for comparison.

## Editable views

The [drawing generator](build.mjs) uses Node.js built-ins. From the repository root, run `node docs/architecture/visuals/build.mjs` to rebuild the seven SVGs beside the script. The generator reuses the same front and rear geometry for every occurrence. It leaves the hero PNG and archived illustrations untouched.

The dimensions, cable ends, electronics packages and software screens are visual studies. Verify real footprints and plug clearances against the selected parts. The diagrams do not define a PCB stack, fabrication drawing, electrical pinout or measured performance.

## Hero render

The built-in image generation tool used the front drawing as a layout reference. The first render is in [the archive](../archive/hero-with-meters.png). The second pass used that render and the [revised front](02-front.svg) to produce the [current hero](01-hero.png). The second prompt supersedes the input lights in the first.

<details>
<summary>Initial render prompt</summary>

```text
Make a photorealistic hero product catalog photograph for the engineering handbook of this original six-input digital audio mixer. The attached image is the authoritative front panel sketch. Convert it into a physical three-dimensional enclosure. Keep every front connector, LED group, control and label in the exact positions shown, in the same proportions and colors. Discard all page captions, titles and outside text. The faceplate MUST match the reference exactly. Two perfectly aligned rows of SEVEN round XLR connectors per row, no more. First row from left: IN 1, IN 2, IN 3 are female XLR/TRS combo inputs with a center quarter inch hole, then AUX 1, AUX 2, AUX 3, MAIN L are male XLR outputs with 3 slender pins. Second row: IN 4, IN 5, IN 6 female combo, AUX 4, AUX 5, AUX 6, MAIN R male. To their right one narrow status strip with 4 LEDs marked USB, LAN, SYNC, SYSTEM, a single small volume knob and headphones socket beneath marked PHONES. Keep the cyan rules, white legends, small colored signal indicators. Accurate horizontally rectangular rigid 330mm wide, 108mm high, 180mm deep box, folded fine matte black powder-coated metal top with no graphics or openings. Protective dark aluminum corner rails with a thin silver machined edge highlight like the drawing. Short feet. Only neat vertical cooling slots on the short side wall. No side ports. All digital ports and RF jacks face away at the rear and remain invisible in this shot, antennas detached. No branding, no logos, no rack ears, no wires, no headphones, no other accessories. Photograph one complete original product at a very slight three-quarter angle viewing the front from its right (15 degrees sideways and 14 degrees elevation) so every socket on the long front panel is fully visible and legible and we see a little of its right side and top. Professional studio photograph on seamless light cool gray background with natural grounding shadow, raking softbox light reveals fine metal texture and machined hardware. Wide horizontal composition landscape ratio 2:1, fill most of frame while leaving clear margins, sharp realistic engineering detail, no external typography.
```

</details>

<details>
<summary>Final edit prompt</summary>

```text
Precise product photo edit. Image 1 is the hero photo to edit. Image 2 is the updated engineering reference for the six inputs ONLY. On the left MIC / LINE bank of the first photo, REMOVE ALL SIX vertical strips of tiny colored LEDs and their holes beside inputs 1, 2, 3, 4, 5, 6. The gaps between sockets must be clean uninterrupted flat matte black metal. Remove the small '+48 V' text near the cyan rule over that input bank. There must be ZERO lights or indicator dots anywhere in this left input bank. Keep the four USB LAN SYNC SYSTEM lights on the far RIGHT exactly as they are. Preserve every other element, same landscape framing, angle, studio shadow, power-coated black case and silver edges, cyan rules, clean readable silkscreen, knob and jack. Maintain the exact face layout as in image 2 with two rows of seven sockets each: IN 1 IN 2 IN 3 AUX 1 AUX 2 AUX 3 MAIN L / IN 4 IN 5 IN 6 AUX 4 AUX 5 AUX 6 MAIN R. No extra text or graphics outside the product. Return the one photorealistic hero shot only.
```

</details>
