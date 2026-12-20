# BETTY C1 PCB placement

**[Review KiCad renders and U2 and U6 capacitors](studio/models.html)** · **[Open the placement viewer](studio/placement.html)** · [Check the enclosure in 3D](../mechanical/board-fit.html) · [Trace the schematics](studio/index.html) · [Review open issues](REVIEW.md)

These six KiCad 10 boards set out the mechanical constraints for layout. On MAIN the fixed items locate the external connections. The movable ICs, U2 and U6 capacitors and headers show a first placement for review. On the five carriers every schematic part has a position. All six boards are unrouted. Hold fabrication and assembly.

In the viewer choose a board, select the front or back, then click a part. **Focus part** enlarges the pad field. Follow a linked pin number into the TraceForge schematic. The origin and angle refer to the KiCad footprint. Switch to the 3D assembly for panel centres, the direction of insertion and the cable path. Each project has a `locations.csv` with the same local origins and faces.

## Where to start

| Board | Outline in mm | Layers | What to inspect | Positions |
| --- | --- | ---: | --- | --- |
| [NET](studio/NET/BETTY-NET.kicad_pcb) | 28 × 30.4 | 4 | J1 at the front flange, J2 rising toward W05. The two flange screws fasten to the panel. | [2 parts](studio/NET/locations.csv) |
| [HP](studio/HP/BETTY-HP.kicad_pcb) | 30 × 16.2 | 2 | Vertical strip. J1 on B, secured by the panel ring. J2 on F is a side-entry surface-mount PH header to avoid solder tails under J1. | [2 parts](studio/HP/locations.csv) |
| [USB](studio/USB/BETTY-USB.kicad_pcb) | 28.85 × 22 | 4 | J1 and J2 on F, RV1 and J3 on B. H1 and H2 locate the side bracket. | [4 parts and 2 holes](studio/USB/locations.csv) |
| [TOP](studio/TOP/BETTY-TOP.kicad_pcb) | 195 × 32 | 2 | Upper row on F. J1–J6 take FLEX 01–06, J7 takes MAIN L. Fit W01 before seating the flanges. | [8 parts](studio/TOP/locations.csv) |
| [BOT](studio/BOT/BETTY-BOT.kicad_pcb) | 195 × 32 | 2 | Lower row on B. J1–J6 take FLEX 07–12, J7 takes MAIN R. Check opposing tails before closing the case. | [8 parts](studio/BOT/locations.csv) |
| [MAIN](studio/MAIN/BETTY-MAIN.kicad_pcb) | 142 × 92 with two edge recesses | 8 | Both rear LINKs, J110 fan and J111 probe, board harnesses, service headers, digital core, radio, translators, PHYs, clock, converters, monitor and 12 preamps. | [120 parts and 4 holes](studio/MAIN/locations.csv) |

The [mounting schedule](../mechanical/board-mounts.csv) covers the enclosure as well. Only six studs or posts pass through PCB laminate. The panel flanges and jack ring carry the other boards. Connector locating pegs belong to the footprints. There is no RF carrier.

## Model checks and local supplies

U6 is an [8 MiB HyperRAM](../fpga/docs/MEMORY-ARCHITECTURE.md#c1-external-memory-on-main) beside bank 34 on the front of MAIN at (55.8, 32.0) mm. R287–R289 sit above it. On the back, C589–C592 face their [supply balls](studio/3dmodels/hyperram.csv). Check the FPGA escape, CK and RWDS timing, return paths and local bypass vias before fixing these positions.

MAIN uses top-entry headers for the two cooling leads. J110 pin 1 is at (4, 45) mm, with pin 4 at (11.62, 45). J111 pin 1 is at (20, 45), with pin 2 at (22, 45). Both are fixed on F.Cu with zero rotation. [W11 and W12](../mechanical/board-cables.csv) use exit midpoints above the header bodies. Check latch access, cable bend, probe clip and rotor clearance with physical samples. Keep fan currents out of the probe and analog reference returns.

Open the [3D review](studio/3dmodels/README.md) for model sources, limitations and the list of parts awaiting placement. The six boards now contain 144 electrical footprints. The [placement register](studio/3dmodels/placements.csv) gives the STEP file for each reference. Keep the shared model directory beside the board directories.

The MAIN study now includes U41–U43 for clocking, U74 and U75 for supervision, U85 for PD configuration and U89 for loading. Keep U61 and U80 unplaced. The current 26.9 mm square courtyards have no clear through-board sites with these seats. Review [DC conversion and space](MAIN-POWER-REVIEW.md) and repeat `python -B hardware/main_space.py` after changes to the assembly.

On sheets 32–33 the two house amplifiers U240/U241 and U242 sit on F.Cu. The private cue amplifiers U244/U245 and U243 sit on B.Cu beside J103, with U246 behind the mute section. Filter the [placement list](studio/MAIN/locations.csv) by those references. [Board checks](check_boards.py) verify that all 13 local bypass capacitors face the intended pin, on the same side, within 2 mm between pad centres. Confirm via clearance, switching noise, return loops, thermal pads, cable access and channel isolation when routing.

On MAIN, switch to the back face and look below U2. C529–C555 are the 27 bypass capacitors. C472–C474 share VCAP. The four rows are a proposal for reviewing escape, power and ground vias. Compare [pad-to-ball distances](studio/3dmodels/stm32.csv) with [sheet 35](studio/MAIN/handoff/BETTY-MAIN.pdf#page=35) before moving them.


## Coordinates and fitting

Use the top left of the enclosing rectangle in KiCad front view. For all horizontal boards, local x = X − X0 and y = D1 − D. HP uses x = D − D0 and y = Y1 − Y. X, D and Y come from the [enclosure schedule](../mechanical/board-sizes.csv). A negative origin can locate a flange beyond the laminate. Hole positions below use the same local frame.

| Feature | Local x, y in mm | Fit check |
| --- | --- | --- |
| MAIN H1, H2 | 5, 87 and 138.5, 80 | 3.3 mm NPTH on the front posts. Keep the two underside plugs accessible. |
| MAIN H3, H4 | 5, 34 and 137, 7 | 3.3 mm NPTH on the rear posts. Check the bosses and screw heads. |
| MAIN SW1 | 123, 1.90 on F at 180° | Side actuator faces the rear at exterior X 29.0, down 51.9. R572 sits at 118, 2.0. The centre is set back to meet the existing 0.50 mm copper-edge rule. Keep the insulating plunger clear of J202. |
| MAIN LINK reliefs | x 0–8.5 and 33–40.5, y 0–5.6 | The two low flange bosses clear these reliefs. J106 and J107 use the rear flange datum, 2 mm behind the panel face for the drawing dimensions. |
| MAIN service space | x 96–132, y 52–78 | Preserve access on the front face. Check protruding connector tails and tool travel. |
| USB H1, H2 | 3, 9.95 and 25, 1.5 | 2.3 mm NPTH. Check the proposed 3.6 mm head, the thin web at H2 and the 0.15 mm W04 bracket gap. |

**Follow W01 before laying out the rows.** J8 is fitted on opposite faces of TOP and BOT. Without twisting the flat cable, TOP J8.1 aligns with MAIN J101.40 and J8.40 aligns with J101.1. BOT J8.1 aligns with MAIN J102.1. Check the [107 conductors](studio/harness.csv) and confirm exposed contact faces and actuator travel on samples. Never infer the cable order from the connector part number alone.

## Proposed JLCPCB build

The six custom PCBs use nominal 1.60 mm FR-4. See **Board Setup → Physical Stackup** for dielectric records and **User.Comments** for fit notes. The layer purposes below guide the first routing study. Verify the actual cross-section, finished copper and impedance rules with the fabricator before setting widths or pair gaps.

| Use | Construction | Dielectric gaps from F to B in mm | Intended copper use |
| --- | --- | --- | --- |
| TOP, BOT, HP | Two layers, 1 oz outer | 1.530 nominal | Signal and return. Check routing capacity at J8. |
| USB, NET | JLC04161H-7628 | 0.2104 / 1.065 / 0.2104 | Signal, ground, reference, signal |
| MAIN | JLC08161H-2116 candidate | 0.1164 / 0.300 / 0.1528 / 0.300 / 0.1528 / 0.300 / 0.1164 | Signal, ground, signal, power, ground, signal, ground, signal |

The model uses 35 µm outside and 15.2 µm inside on multilayer boards. The sums of nominal materials can differ from the finished board thickness. The four-layer choice follows [JLCPCB's build table](https://jlcpcb.com/features/4-layer-pcb). The eight-layer values come from a [published stackup transcription](https://github-wiki-see.page/m/RolandThsive/KiCad-EM-Stackup-Exporter-KESE/wiki/Real-PCB-Stackup). Reconfirm this candidate with [JLCPCB](https://jlcpcb.com/impedance) and review [copper weights](https://jlcpcb.com/help/article/jlcpcb-copper-weight) and [process limits](https://jlcpcb.com/capabilities/pcb-capabilities).

USB uses 0.25 mm copper-to-edge clearance for the receptacle. TOP and BOT use 0.21 mm hole clearance for the NCJ6FA-H ground pad near the locator. The proposed Ethernet patterns use 0.75 mm drills and leave a 0.155 mm annulus on the narrow side. Check finished holes, sample tails, plating, edge tolerances and drill registration before accepting these choices. Keep the clearances under review when adding copper.

## What the checks cover

[KiCad placement checks](check_boards.py) reopen each board, check mounting datums, matching schematic identifiers, MPNs and pad nets, and compare the enclosure X coordinate of all 80 flat-cable conductors. Each project includes a `placement-drc.json` with the error-level KiCad report. NET, USB, HP, TOP and BOT also run full schematic parity. MAIN checks the placed subset. Its remaining parts still have to be added and placed. The [review register](REVIEW.md#power-footprint-studies) lists provisional power patterns and the checks still required.

Run [the rebuild](README.md#rebuild-and-inspect) to a fresh directory. Studio owns the electrical source and schematic export. The board generator uses the exported netlist, local [land patterns](source/BETTY.pretty/) and KiCad 10 libraries. It refuses to replace an edited board. Save manual placement edits separately before regenerating. The viewer reads the actual board edges, pad centres and drills. It approximates footprint extents and pad corners. It has no manufacturing purpose.
