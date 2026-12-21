# Betty · BTY-12 panel labels

[Print the two stickers on A4](Betty-labels-A4.pdf) · [Front artwork](front.svg) · [Rear artwork](rear.svg) · [3D viewer](../board-fit.html#front) · [Fit checks](../../docs/validation/TEST-PLAN.md#v11-mixer-fit)

![USB-C opening and reserved front panel mark](port-marking.svg)

The dashed area appears only in this review drawing. Keep 3 × 4 mm to the right of USB-C free, centred at (218.00, 54.82) mm from the top left. The opening is 0.90 mm away. Check that the plug collar, LEVEL and applicable artwork clearances allow the final mark. Leave the area above the receptacle free of text. Use the approved port symbol once [Intel certification](https://www.intel.com/content/www/us/en/support/articles/000098893/software.html) and marking instructions are confirmed. The reserved dimensions are a BETTY layout proposal.

**Samuel Circuit Studio** is the maker credit. The front and rear identify **BETTY** as a modular digital audio system. The twelve FLEX ports sit alongside fixed MAIN L and MAIN R outputs. **BTY-12** is the proposed model reference. Every unit of this model can share that reference. Each built unit needs its own serial number.

[![Betty logo with turquoise, blue and amber fader caps](Betty.png)](Betty.svg)

The [editable logo](Betty.svg) keeps the B and the three rails silver. The left, centre and right caps use turquoise (#55EED6), blue (#82CAFF) and amber (#FFBF75). The [GitHub banner](Betty-banner.png) and front panel use these colours. The lid uses only the logo contours pressed into the metal.

![Betty front overlay with the cutouts left white](front.svg)

![Betty rear overlay with the identification fields and handbook QR](rear.svg)

## Print a paper fit sample

1. Print [Betty-labels-A4.pdf](Betty-labels-A4.pdf) on plain A4 paper in landscape at **100% / Actual size**. Disable page fitting, headers and footers. Measure the outside edges of both **50 mm** bars.
2. Trim at the corner marks. Each graphic is **232 × 74 mm**, with 2.5 mm corner radii. Both are outside views. Keep the text upright and readable. The handles and case rim remain uncovered.
3. Leave the two white write-in spaces and handbook code intact. The other white holes locate the openings and fasteners on a paper mock-up. Check the WI-FI and STATUS cutouts above NETWORK against the overlay.
4. Centre the paper **3 mm from each edge** of the 238 × 80 mm body. This leaves 0.5 mm per side inside the estimated 233 × 75 mm opening. Check the actual lip, corners, tabs, screw heads, LEVEL pointer, headphone nut and cable boots before using adhesive.

The [four-page assembly mock-up](../../docs/architecture/visuals/mockup-a4.pdf) shows the fitted hardware. Use this folder’s separate A4 sheet for the stickers. The paper follows the [trial DXF](../panel-study.dxf). Keep it off powered equipment. Check panel fit and contacts before approving artwork or metalwork.

## What each mark means

| Location | Purpose |
| --- | --- |
| I/O 01–12 | Permanent numbers match the app. Each combo socket can change direction. |
| MAIN L / MAIN R | Fixed outputs for the PA, grouped in the lighter column. |
| WI-FI | One external antenna for control. Audio stays wired. |
| STATUS | One addressable RGB lamp, 16 mm to the right of WI-FI. Test legend contrast, dimming, installed antenna clearance and reflection. See the [state key](../../docs/architecture/HOST-TRANSPORT.md#front-status-lamp). |
| NETWORK and unlabelled USB-C socket | Gigabit Ethernet carries computer audio, control and discovery. USB-C carries local USB 2.0 audio and service as a design target. [USB power roles](../../docs/decisions/ADR-004.md) remain open. |
| PHONES / LEVEL | Full-size **6.35 mm stereo TRS** for Main L/R. The knob affects only this jack. The ticks provide a visual reference without claiming calibrated gain. |
| WIFI SETUP | Recessed SW1. Release after 5 seconds to restore the tablet hotspot. At 15 seconds restore network defaults only. |
| LINK A / LINK B | Chain the previous unit’s B to the next unit’s A. Use front Ethernet for LAN access. |
| Rear identification | Enter the actual hardware revision and serial number at assembly. Use the serial for the app and service record, independently of the mixer’s position in a chain. |
| Handbook | The QR opens the [project documentation](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/main/docs). It contains no credentials or device-specific data. |
| AC POWER / IEC IN | One C14 and local rocker. Each rack mixer needs its own AC cord. The rocker controls AC only. |

## Before a production label

Replace the prototype notice only after review of the actual unit. Reserve that area for the verified AC voltage range, frequency and input current or power. Confirm the responsible maker’s details, origin, safety text, market-specific markings and available space during the product review. Leave unverified ratings and certification logos off the prototype. Check adhesion, cleaner resistance, wear and legibility under stage lighting.

## Reproduce the artwork

[build.py](build.py) reads the panel schedule and DXF, generates two editable SVGs with separate artwork and cut groups, then prints and checks the PDF. Use Python with ezdxf, qrcode, Playwright, PyMuPDF, Pillow and zxing-cpp, plus Microsoft Edge. The PDF check measures both scale bars and trim rectangles and decodes the QR at 300 dpi.

Run `python -B mechanical/board_fit.py` from the project root to update the artwork, drawings and [3D assembly](../README.md#reproduce-the-study). The viewer maps the ink onto the exterior surfaces, including during rotation. The mechanical STEP files contain the open panels and hardware. They exclude panel ink and adhesive thickness. The [pressed lid](../README.md#pressed-lid) is part of the cover geometry.
