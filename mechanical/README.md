# Betty · Mixer case and connector fit study

**[Open the C1 board assembly in 3D](board-fit.html)** · [Board dimensions, connector coordinates and mounting order](BOARD-FIT.md) · [C1 STEP](board-fit.step)

C1 proposes six custom boards and a separate supply bay. The two rear LINK ports sit on MAIN. LEVEL shares the USB board. The antenna attaches to the panel and uses a coax lead. The USB opening moves up 1.18 mm. Use C1 for internal planning and keep the earlier S020 views below for the enclosure, finish and artwork.

## S020 enclosure reference

[Handbook](../docs/README.md) · [Dimensioned views](../docs/architecture/visuals/29-envelope.svg) · [Panel contact detail](../docs/architecture/visuals/30-panel-check.svg) · [Print at 100%](../docs/architecture/visuals/mockup-a4.pdf) · [Decision record](../docs/decisions/ADR-008.md)

**238 mm wide × 80 mm high × 140 mm deep** is the proposed bare enclosure. The S feet raise the height to **83 mm**. A 2U pitch leaves **5.9 mm total** for the tray and vertical clearance with those feet. Two removable brackets carry metal handles. The detailed model with handles and feet measures **278 × 83 × 177.35 mm** before the antenna and cables.

[![CAD study of the mixer with metal handles and dimensions](fit-view.png)](mixer-3d.html)

## Pressed lid

[![Recessed silver Betty mark with teal, blue and amber faders](lid-view.png)](top-view.png)

Choose **Top** for the [full lid](top-view.png) or **Lid detail** for the angled close-up. The letter and three faders are formed into the cover in both mixer STEP files. Toggle **Upper cover** to remove the mark with the metal. **Labels** controls only front and rear ink. The separate catalogue case stays blank.

The [forming model](lid.py) follows [Betty.svg](labels/Betty.svg) in an 84 × 84 mm square centred at X 119, D 70 mm. The proposed displacement is 0.60 mm. A 0.03 mm colour film sits inside the recess. The reverse face projects 0.60 mm inside the case. The outer height stays 80 mm. See [forming limits](PACKAGING.md#cover-forming) before quoting tooling.

## Inspect the model

Choose **Labels** to see or hide the artwork on both faces. Download the [two Betty stickers on A4](labels/Betty-labels-A4.pdf) here or from either offline viewer. [Fit and identification notes](labels/README.md) explain the serial, hardware revision and prototype power fields.

Start with the [part numbers and placement limits](PACKAGING.md). Choose **Front** for the [single Wi-Fi antenna position and NETWORK port](front-view.png). The two fixed Main XLRs remain separate from the twelve FLEX sockets. Choose **Inside**, **PCB plan** or **Fan** to remove the upper cover in the viewer. In **PCB plan**, purple marks the [USB PD space](PACKAGING.md#pcb-placement-limits) above Main. Toggle **Panels** to inspect seating. The [detailed build](#reproduce-the-study) substitutes supplier CAD for the front and rear Neutrik sockets, full-size stereo headphone jack, level control and fan.

[![Board and fan layout](board-plan.svg)](PACKAGING.md#pcb-placement-limits)

| File | Purpose |
| --- | --- |
| [Offline 3D viewer](mixer-3d.html) | Download the HTML and open it locally in a current browser. Drag to orbit, scroll to zoom and toggle the upper cover or feet. Toggle Handles to compare overall width with body width. |
| [Enclosure STEP](ucs-case-study.step) | Two covers, two loose blank panels and four S feet. Use this first to test shelf and cover clearances. |
| [Mixer STEP](mixer-fit.step) | Populated panels, trial vents, front handles, switched AC entry, fan, supply and ten board outlines. The separate case STEP retains plain covers. |
| [Panel DXF](panel-study.dxf) | Exterior views at 1 drawing unit per mm. Front at X 0 and rear at X 273. The lower views show the boards and fan position. The 42 analog reference circles are separate from 14 trial cuts on TRIAL_CUT and four mounting circles on HANDLES. |
| [Part bounds](part-bounds.csv) | X, depth and height limits by part in mm. The detailed build writes a second table beside its own STEP. |
| [Connector coordinates](../docs/architecture/visuals/panel-centres.csv) | All 22 locations measured from each face’s upper left, with Y increasing downward. |

**Hold panel machining.** The detailed Neutrik solids show local panel contacts at the [analog sockets](#connector-checks) and the [Ethernet fixings](PACKAGING.md#panel-seating). Simplified geometry omits some of these features.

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

[Component definitions](population.py) and the [board plan](board_plan.py) share the same datums. The DXF, STEP assembly and bounds table use NETWORK for the front Gigabit carrier, LINK for the rear pair and WiFi for the single antenna feed. Both builds use two models from the [KiCad 10 3D library](https://gitlab.com/kicad/libraries/kicad-packages3D). Set `KICAD10_3DMODEL_DIR` to the 3dmodels directory outside the default Windows installation. See the two paths in population.py. The [KiCad library licence](https://www.kicad.org/libraries/license/) covers the original component files and includes a design exception.

The public [generator](ucs-fit.py) reads [chassis.mjs](../docs/architecture/visuals/chassis.mjs). The [viewer template](viewer-template.html) embeds a tessellation of the same solids at export. The [checker](check-fit.py) reimports the STEP files and audits the DXF. The public viewer needs no server or package installation. For regeneration, use Node.js and Python 3.11 with CadQuery 2.8.0 and ezdxf 1.4.5.

```sh
node docs/architecture/visuals/build.mjs
python mechanical/ucs-fit.py
python mechanical/check-fit.py
```

For a panel change, regenerate [the two overlays](labels/README.md#reproduce-the-artwork) after the DXF and CSV, then repeat the public build to embed the new graphics. For the detailed build, save these seven files in `mechanical/vendor`. Keep the vendor notices. Run the second command pair after the public build.

| Source | Local filename |
| --- | --- |
| [NCJ6FA-H](https://www.neutrik.com/media/13292/download/3D%20Model%20NCJ6FA-H.stp?v=5) | `NCJ6FA-H.stp` |
| [NC3MAH](https://www.neutrik.com/media/13337/download/nc3mah.stp?v=2) | `NC3MAH.stp` |
| [NRJ6HF headphone jack](https://www.neutrik.com/media/16242/download/nrj6hf.stp?v=1) | `NRJ6HF.stp` |
| [B-series Ethernet](https://www.neutrik.com/media/16806/download/ne8fbh-m-gb.stp?v=2) | `NE8FBH-M-GB.stp` |
| [D-series LINK](https://www.neutrik.com/media/16808/download/ne8fdh-m-gb.stp?v=1) | `NE8FDH-M-GB.stp` |
| [Alps Alpine control archive](https://tech.alpsalpine.com/cms.media/product_3dcad_rk09k1130a5r_en_39c1a176ff.zip) | Extract `RK09K1130-20.STEP` |
| [Noctua archive](https://cdn.noctua.at/media/46800471/NF-A4x10_Public-CAD.zip?download=true) | Extract `NF-A4x10_public-CAD.stp` |

```sh
python mechanical/ucs-fit.py --with-vendor
python mechanical/check-fit.py --with-vendor
```

The optional build updates `mechanical/vendor/mixer-with-neutrik.step`, `mixer-detailed.html` and `part-bounds.csv` in the same local folder. Supplier originals and detailed assemblies stay local. Both builds check board, fan, handle and supply intersections and accessory seating. The STEP checker reports outstanding contacts separately. Complete [V11](../docs/validation/TEST-PLAN.md#v11-mixer-fit) before releasing panel drawings.
