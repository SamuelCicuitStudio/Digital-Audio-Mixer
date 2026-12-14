# Mixer case and connector fit study

[Handbook](../docs/README.md) · [Dimensioned views](../docs/architecture/visuals/29-envelope.svg) · [Panel contact detail](../docs/architecture/visuals/30-panel-check.svg) · [Print at 100%](../docs/architecture/visuals/mockup-a4.pdf) · [Decision record](../docs/decisions/ADR-008.md)

**238 mm wide × 80 mm high × 140 mm deep** is the proposed bare enclosure. The S feet raise the height to **83 mm**. A 2U pitch leaves **5.9 mm total** for the tray and vertical clearance with those feet. The front release tabs, rear hardware, antennas, strain reliefs and cables need additional space.

[![CAD study of the mixer with overall body dimensions](fit-view.png)](mixer-3d.html)

## Inspect the model

| File | Purpose |
| --- | --- |
| [Offline 3D viewer](mixer-3d.html) | Download the HTML and open it locally in a current browser. Drag to orbit, scroll to zoom and toggle the upper cover or feet. The dimension lines follow the bare body. |
| [Enclosure STEP](ucs-case-study.step) | Two covers, two loose blank panels and four S feet. Use this first to test shelf and cover clearances. |
| [Mixer STEP](mixer-fit.step) | Same case with 14 simplified socket models and reference openings. Thin rear and status pads show reserved areas only. |
| [Panel DXF](panel-study.dxf) | Exterior views at 1 drawing unit per mm. Front at X 0 and rear at X 273. Use separate layers for body, opening, reference holes, clearances and labels. |
| [Connector coordinates](../docs/architecture/visuals/panel-centres.csv) | All 29 locations measured from each face’s upper left, with Y increasing downward. |

**Hold panel machining.** The local assemblies using actual Neutrik STEP solids show small intersections at nominal seating. The project STEP uses simplified geometry that omits these details. [See the checks below](#connector-checks).

## Enclosure evidence

The [Takachi configurator](https://takachi-web.com/freeSize/ucs.php) returned **UCS238-80-140BB3KS** on 14 December 2026. Use W 238, H 80, D 140, BB black, R3 internal bends, K plain covers and S adhesive feet. These are study choices. The English and Japanese configurators recognized the code, but the CAD service returned empty download responses. This project built its own approximation. For a future comparison, choose STP assembly and DXF panel in step 8 of the configurator.

| Basis | Dimensions and model treatment |
| --- | --- |
| [UCS series, D140 R3](https://www.takachi-enclosure.com/products/UCS) | Internal planning span W − 11, H − 5, depth 130 gives **227 × 75 × 130 mm**. Local obstructions remain possible. |
| [Catalogue pp. 4–5](https://www.takachi-enclosure.com/assets/attachments/images/ucs_catalog.pdf#page=4) | Two 1.5 mm panels and four 3 mm S feet. Feet locations near the corners are illustrative. Side joint plates, screws and restraints are omitted from the solids. |
| [Catalogue p. 11, D140 cross-section](https://www.takachi-enclosure.com/assets/attachments/images/ucs_catalog.pdf#page=11) | Wall 2.5, first groove offset 3, groove width 2, depth 1. Model the three grooves on each end with 1.7 and 10 mm lands, continuing around the bends. |
| Project assumptions | Uniform thickness gives R5.5 outside. The estimated exposed opening is 233 × 75. Allowing 0.2 per edge inside the grooves gives illustrative **234.6 × 76.6** blanks. Confirm actual blank shape, radii and mounting before fabrication. |
| Panel seating | Centre a 1.5 mm panel in the first 2 mm groove. Outer face is 3.25 behind the rim, inner face 4.75. The resulting 130.5 mm between panels is a model assumption. Keep the catalogue’s 130 mm depth budget. |

The model uses X right, Y up and positive Z toward the person facing the front. The lower left of the front rim is (0, 0, 0). The rear rim is at Z = −140. Convert CSV locations to CAD using Y = 80 − Y from the top, and X = 238 − X from the rear for rear parts. All distances below are in millimetres.

## Connector checks

The upper sockets are upright. Rotate the lower row 180° about the connector axis. The manufacturer’s cutout drawings look at the back of the panel. Mirroring for the front view puts the fixings at upper left and lower right. The published minima are Ø22 and two Ø3.2 holes with 19.8 spacing on each axis. The [paper pattern](../docs/architecture/visuals/print-reference.svg) and DXF retain those values.

| Local model | Envelope relative to mounting plane | At 34 mm vertical pitch |
| --- | --- | --- |
| [NCJ6FA-H drawing](https://www.neutrik.com/media/8443/download/Drawing%20NCJ6FA-H.pdf?v=4) · [STEP v5](https://www.neutrik.com/media/13292/download/3D%20Model%20NCJ6FA-H.stp?v=5) | 25.0 wide, 24.5 behind panel, 7.713 forward at latch, terminal extent 16.058 toward centre | 1.884 minimum distance between opposed solids |
| [NC3MAH drawing](https://www.neutrik.com/media/8308/download/nc3mah-2.pdf?v=1) · [STEP v2](https://www.neutrik.com/media/13337/download/nc3mah.stp?v=2) | 25.3 wide, 19.0 behind panel, 2.7 forward, terminal extent 16.1 toward centre | 1.800 minimum distance between opposed solids |

Use a conservative 25.6 × 28.9 rear body and terminal rectangle per position. The resulting gaps are 2.4 across and 1.8 between rows. These exclude boards, solder, tolerances and tool access. The assumed front recess puts the NCJ6FA-H latch about 2.96 beyond the case rim. The latch extends 16.413 vertically from its axis, leaving about 4.09 to the estimated opening edge. Check release travel and printed legends with cables fitted.

![Locations to check on a real panel sample](../docs/architecture/visuals/30-panel-check.svg)

**Model check.** Take the single solid from each supplier file, excluding loose drawing geometry. Intersect it with a 1.5 mm slab from local Z 0 to +1.5 after subtracting the three reference holes. The NCJ6FA-H intersects in two regions, about 0.013 mm³ combined, up to 0.245 mm deep. The NC3MAH intersects in one region of about 0.065 mm³, up to 0.507 mm deep. These are local features. The CAD check alone cannot determine their intended contact or whether the part seats correctly. Check the mounting datum, fastening and sample panel before altering hole sizes.

## Reproduce the study

The public [generator](ucs-fit.py) reads [chassis.mjs](../docs/architecture/visuals/chassis.mjs). The [viewer template](viewer-template.html) embeds a tessellation of the same solids at export. The [checker](check-fit.py) reimports the STEP files and audits the DXF. The public viewer needs no server or package installation. For regeneration, use Node.js and Python 3.11 with CadQuery 2.8.0 and ezdxf 1.4.5.

```sh
node docs/architecture/visuals/build.mjs
python mechanical/ucs-fit.py
python mechanical/check-fit.py
```

For the local high-detail assembly, save the two linked Neutrik files as `mechanical/vendor/NCJ6FA-H.stp` and `mechanical/vendor/NC3MAH.stp`. Run the following from the repository root.

```sh
python mechanical/ucs-fit.py --with-vendor
python mechanical/check-fit.py --with-vendor
```

The optional build writes `mechanical/vendor/mixer-with-neutrik.step`. Manufacturer originals and this combined assembly stay local. They are excluded from the public project sources. The check reports overlaps to investigate even if the file integrity checks pass. Complete [V11](../docs/validation/TEST-PLAN.md#v11-mixer-fit) before releasing panel drawings.
