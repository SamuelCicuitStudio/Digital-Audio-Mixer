# Betty · Mixer case and connector fit study

[3D assembly](board-fit.html) | [Panel artwork](labels/README.md) | [Dimensions](tables/board-sizes.csv) | [Connector positions](tables/board-connectors.csv) | [File guide](../docs/architecture/PROJECT-FILES.md)

For the [iPad and Android tablet workflow](../docs/FEATURES.md#mix-from-a-tablet), the [mixer controls](../control-ui/assets/previews/tablet-mix.png) reside on the tablet. The recessed rear WIFI SETUP switch restores access if the wireless connection is lost.

**[Open the C1 board assembly in 3D](board-fit.html)** · [Board dimensions, connector coordinates and mounting order](docs/BOARD-FIT.md) · [C1 STEP](board-fit.step)

The [CORE redesign](../hardware/controller/README.md) proposes seven custom boards and a separate supply bay. The two rear LINK ports and recessed WIFI SETUP switch sit on MAIN. [Switch dimensions and tablet recovery](docs/PACKAGING.md#panel-seating) use the same STEP and panel axes. [Plug clearance](board-fit.html#access) shows both cable housings above PHONES and LEVEL on the shared HP board. The antenna attaches to the panel and uses a coax lead. The shell, formed lid, print artwork and internal boards share a single coordinate frame.

## Front STATUS lamp

[See the front](assets/front-view.png) or open the [interactive front view](board-fit.html#front) and choose a STATUS colour. Select W14 in the cable list to inspect its route. One addressable RGB lens sits 16 mm right of WI-FI. The panel retains it. A three-wire lead returns to MAIN without another board. See the [opening and measured model gaps](docs/BOARD-FIT.md#status-and-w14). The sample colour illustrates visibility only.

## One switched AC inlet

[Open the rear power view](board-fit.html#ac). The standard C14 and local rocker share a single opening, aligned with LINK A/B. Each rack mixer takes one C13 cord. The [SCHURTER KEB2 4302.2002](https://www.schurter.com/en/datasheet/typ_KEB2.pdf#page=3) is the non-illuminated 1.5 mm snap-in candidate. Keep the fit study unpowered.

## Finished assembly

[Handbook](../docs/README.md) · [Dimensioned views](../docs/architecture/visuals/29-envelope.svg) · [Panel contact detail](../docs/architecture/visuals/30-panel-check.svg) · [Print at 100%](../docs/architecture/visuals/mockup-a4.pdf) · [Decision record](../docs/decisions/ADR-008.md)

**238 mm wide × 80 mm high × 140 mm deep** is the proposed bare enclosure. The S feet raise the height to **83 mm**. A 2U pitch leaves **5.9 mm total** for the tray and vertical clearance with those feet. Two removable brackets carry metal handles. The detailed model with handles and feet measures **278 × 83 × 177.25 mm** before the antenna and cables.

[![CAD study of the mixer with metal handles and dimensions](assets/fit-view.png)](board-fit.html#angle)

## Pressed lid

[![BETTY logo and faders pressed into a single metal lid](assets/lid-view.png)](assets/top-view.png)

Choose **Lid** to inspect the relief. Turn off the lid to see the boards from the same angle. **Artwork** toggles the panel ink. The blank case reference shows the unformed stock profile.

The [forming model](../scripts/mechanical/lid.py) follows [Betty.svg](labels/Betty.svg) in an 84 × 84 mm square centred at X 119, D 70 mm. The proposed displacement is 0.60 mm. The B, rails and fader caps share the same metal and finish as the lid. The relief has no ink or inlay. The reverse face projects 0.60 mm inside the case. The outer height stays 80 mm. See [forming limits](docs/PACKAGING.md#cover-forming) before quoting tooling.

## Inspect the model

Choose **Artwork** to see or hide the artwork on both faces. Download the [two Betty stickers on A4](labels/Betty-labels-A4.pdf) here or from the offline viewer. [Fit and identification notes](labels/README.md) explain the serial, hardware revision and prototype power fields.

Use [Enclosure](board-fit.html#angle), [Front](board-fit.html#front), [Rear](board-fit.html#rear) and [Lid](board-fit.html#lid) to inspect the finish. Open [the power bay](board-fit.html#bay) and hide **Service space** to see CN2. The [inside](board-fit.html), [exploded](board-fit.html#spread), [plan](board-fit.html#top) and [MAIN](board-fit.html#MAIN) views share the same board locations.

[![Board and fan layout](assets/board-plan.svg)](docs/PACKAGING.md#pcb-placement-limits)

| File | Purpose |
| --- | --- |
| [Offline 3D viewer](board-fit.html#angle) | Download the HTML and open it locally in a current browser. Drag to orbit, scroll to zoom and toggle the upper cover or feet. Toggle Handles to compare overall width with body width. |
| [Enclosure STEP](ucs-case-study.step) | Two covers, two loose blank panels and four S feet. Use this first to test shelf and cover clearances. |
| [Assembly STEP](board-fit.step) | Seven boards, panels, connectors, cable paths, supports, formed lid, handles, supply envelope and fan. Panel ink is embedded in the viewer and print files. |
| [Panel DXF](panel-study.dxf) | Exterior views at 1 drawing unit per mm. Front at X 0 and rear at X 273. The lower views show the boards and fan position. The 42 analog reference circles are separate from 16 trial cuts on TRIAL_CUT and four mounting circles on HANDLES. |
| [Part bounds](tables/part-bounds.csv) | X, depth and height limits by part in mm. The detailed build writes a second table beside its own STEP. |
| [Connector coordinates](../docs/architecture/visuals/panel-centres.csv) | All 22 locations measured from each face’s upper left, with Y increasing downward. |

**Hold panel machining.** The detailed Neutrik solids show local panel contacts at the [analog sockets](#connector-checks) and the [Ethernet fixings](docs/PACKAGING.md#panel-seating). Simplified geometry omits some of these features.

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

Use a conservative 25.6 × 28.9 rear body and terminal rectangle per position. The resulting gaps are 0.9 across and 1.8 between rows. These exclude boards, solder, tolerances and tool access. The assumed front recess puts the NCJ6FA-H latch about 2.96 beyond the case rim. The latch extends 16.413 vertically from its axis, leaving about 4.09 to the estimated opening edge. Check release travel and printed legends with cables fitted.

![Locations to check on a real panel sample](../docs/architecture/visuals/30-panel-check.svg)

**Model check.** Take the single solid from each supplier file, excluding loose drawing geometry. Intersect it with a 1.5 mm slab from local Z 0 to +1.5 after subtracting the three reference holes. The NCJ6FA-H intersects in two regions, about 0.013 mm³ combined, up to 0.245 mm deep. The NC3MAH intersects in one region of about 0.065 mm³, up to 0.507 mm deep. These are local features. The CAD check alone cannot determine their intended contact or whether the part seats correctly. Check the mounting datum, fastening and sample panel before altering hole sizes.

Use [Rear AC](board-fit.html#ac) for the switched C14 envelope. A 42.1 × 27.6 mm trial opening is centred 190 mm from the rear left and 40 mm from the top. Verify the spring fit and full mated cord depth. See [the power bay dimensions](docs/PACKAGING.md#pcb-placement-limits).

## Reproduce the study

The [placement register](../hardware/studio/3dmodels/placements.csv) supplies the package bounds for MAIN. After changing the PCB or its models, run `python -B scripts/hardware/check_models.py hardware/studio fpga/build/step-check` and review its CSV files before updating the copies in `hardware/studio/3dmodels`. The assembly checks the saved face, origin, rotation and part number against [MAIN locations](../hardware/studio/MAIN/locations.csv).

[Chassis data](../docs/architecture/visuals/chassis.mjs) defines board bounds, mounting datums and panel centres. [The builder](../scripts/mechanical/board_fit.py) uses [case helpers](../scripts/mechanical/ucs-fit.py), [component solids](../scripts/mechanical/population.py) and [the interactive viewer](../scripts/mechanical/board-view.in). Run from the project root with Node, CadQuery, ezdxf, Playwright, PyMuPDF, Pillow, qrcode and zxing-cpp. The build refreshes the DXF, artwork, CSVs, drawings, STEP and offline viewer. Run the checks in order to regenerate the reference images, printable mock-up and handbook.

```sh
python -B scripts/mechanical/board_fit.py
python -B scripts/mechanical/check-fit.py
python -B scripts/mechanical/check_board_view.py
python -B scripts/docs/validation/check-concept.py --write
python -B scripts/build_handbook.py
```

Optional supplier checks use local files in `mechanical/vendor`. Keep their original notices.

| Source | Local filename |
| --- | --- |
| [NCJ6FA-H](https://www.neutrik.com/media/13292/download/3D%20Model%20NCJ6FA-H.stp?v=5) | `NCJ6FA-H.stp` |
| [NC3MAH](https://www.neutrik.com/media/13337/download/nc3mah.stp?v=2) | `NC3MAH.stp` |
| [NRJ6HF headphone jack](https://www.neutrik.com/media/16242/download/nrj6hf.stp?v=1) | `NRJ6HF.stp` |
| [B-series Ethernet](https://www.neutrik.com/media/16806/download/ne8fbh-m-gb.stp?v=2) | `NE8FBH-M-GB.stp` |
| [D-series LINK](https://www.neutrik.com/media/16808/download/ne8fdh-m-gb.stp?v=1) | `NE8FDH-M-GB.stp` |
| [RPS-65 outline](https://www.meanwell.com/upload/pdf/RPS-65/RPS-65-3D.zip) | Extract `RPS-65.stp`. Use the [drawing](https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-SPEC.PDF#page=4) for lead projection and mounting dimensions. |
| [Noctua archive](https://cdn.noctua.at/media/46800471/NF-A4x10_Public-CAD.zip?download=true) | Extract `NF-A4x10_public-CAD.stp` |

```sh
python scripts/mechanical/board_fit.py --vendor
python scripts/mechanical/check-fit.py --with-vendor
# Check the IEC envelope, supply and exhaust
python scripts/mechanical/check-fit.py --with-supply
```

The optional build writes a private version of the same seven-board assembly to `vendor/board-fit.step` with separate bounds, clearance and seating checks. Finish [V11](../docs/validation/TEST-PLAN.md#v11-mixer-fit) before releasing hardware.
