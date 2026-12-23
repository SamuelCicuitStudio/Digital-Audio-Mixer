# BETTY C2 PCB placement

[Inspect the enclosure in 3D](../../mechanical/board-fit.html) · [Board schedule](../../mechanical/tables/board-sizes.csv) · [Connector positions](../../mechanical/tables/board-connectors.csv) · [Paired contact drawings](../controller/contact-guide.pdf)

**Start with [MAIN](../studio/MAIN/README.md) and [CORE](../studio/CORE/README.md).** These KiCad 10 projects contain the paired C2 netlists and an unrouted placement study. Other board entries below give the target envelope. Check each drawing revision before using it. Use the power module manufacturer's mounting drawing for the purchased supply.

## Board schedule

| Board | Blank in mm | Layers | Layout responsibility |
| --- | --- | ---: | --- |
| [MAIN](../studio/MAIN/BETTY-MAIN.kicad_pcb) | 142 × 92 with two rear reliefs | 6 | Audio, converters, radio, PHYs, DC power and supervision. [73 parts and eight mounts](../studio/MAIN/locations.csv). |
| [CORE](../studio/CORE/BETTY-CORE.kicad_pcb) | 72 × 54 | 10 | STM32, FPGA, local memories, support, programming headers, clocks and translation. [78 parts and four mounts](../studio/CORE/locations.csv). |
| NET | 27.5 × 32.25 | 4 | Front edge meets the NETWORK panel datum; the NE8FBH locating holes stay inside the board. W05 goes to MAIN J105. |
| USB | 38 × 26 | Review | Two side-by-side USB-C receptacles. Keep COMPUTER input and HOST output separate. |
| HP | 38 × 30 | 2 | Shared PHONES and LEVEL board. W03 to J103 and W04 to J104. |
| TOP and BOT | 185.25 × 32 each | 2 | Six FLEX sockets and one Main output per row. |
| RPS | [Supply bay](../../mechanical/tables/board-mounts.csv) | Module | Purchased isolated AC/DC supply. Use the four defined module fixing centres. |

## Follow the two front ports

Use the [USB C3 map](../studio/USB/W08.csv). The following numbers refer to MAIN J108 targets. USB J2 uses the reverse contact order. The C3 MAIN schematic matches this assignment, but the MAIN PCB file predates it. Keep W08 disconnected until the boards are updated.

| Function | From W08 | Endpoint and review |
| --- | --- | --- |
| COMPUTER left | 5, 6 and 22, 23 | CC1/2 to sink policy and D?/D+ to FX3. W13 carries input power separately. |
| COMPUTER SuperSpeed | 10, 11 and 13, 14 plus 16, 17 and 19, 20 | Two orientations to the proposed switch and FX3. Validate the cable and return paths. |
| HOST right | 2, 3 and 25, 26 | D?/D+ to STM32 and CC1/2 to independent source policy. W15 is a proposed AC-budgeted supply. |
| STATUS | Separate W14 | U92 on MAIN F.Cu at (136.5, 67.8) and J114 at (135.5, 60.3) drive a panel pixel. No LED board. |

## Model checks and local supplies

Inspect [3D registrations](../studio/3dmodels/placements.csv) and [unplaced parts](../studio/3dmodels/unplaced.csv). Entries marked as envelopes represent clearance only. The mating arrays share an 8 mm gap. Both 300-pad patterns have an independent pair of Ø1.27 mm locating holes. Verify alignment, connector tolerance and sample fit before production.

CORE U6 is an 8 MiB HyperRAM at (8.5, 27.5) on F.Cu. The [memory measurements](../studio/3dmodels/hyperram.csv), [transceiver measurements](../studio/3dmodels/gtp.csv) and [processor measurements](../studio/3dmodels/stm32.csv) give projected pad distances. R601.1 is 0.775 mm from U1.F8. C529–C555 and C472–C474 are on the back of CORE. C772–C774 still need placement. Keep U62 and U88 in the placement review.

MAIN uses top-entry headers for the two cooling leads. J110 pin 1 is at (4, 45) mm, with pin 4 at (11.62, 45). J111 pin 1 is at (20, 45), with pin 2 at (22, 45). Both are fixed on F.Cu with zero rotation. [W11 and W12](../../mechanical/tables/board-cables.csv) use exit midpoints above the header bodies. Check latch access, cable bend, probe clip and rotor clearance with physical samples. Keep fan currents out of the probe and analog reference returns.

On sheets 32–33 the two house amplifiers U240/U241 and U242 sit on F.Cu. The private cue amplifiers U244/U245 and U243 sit on B.Cu beside J103, with U246 behind the mute section. Filter the [placement list](../studio/MAIN/locations.csv) by those references. [Board checks](../../scripts/hardware/check_boards.py) verify that all 13 local bypass capacitors face the intended pin, on the same side, within 2 mm between pad centres. Confirm via clearance, switching noise, return loops, thermal pads, cable access and channel isolation when routing.

## Coordinates and fitting

Use the top left of the enclosing rectangle in KiCad front view. On horizontal boards, local x = X − X0 and y = D1 − D. The enclosure axes and fixing centres are in the [mounting schedule](../../mechanical/tables/board-mounts.csv).

| Feature | Local x, y in mm | Fit check |
| --- | --- | --- |
| MAIN H1, H2 | 5, 87 and 139.3, 80 | 3.3 mm NPTH on Ø5 supports. H2 leaves a 1.05 mm laminate web to the right edge. Check screw head and W08 clearance. |
| MAIN H3, H4 | 5, 34 and 137, 7 | 3.3 mm NPTH on the rear posts. Check the bosses and screw heads. |
| MAIN SW1 | 123, 1.90 on F at 180° | Side actuator faces the rear at exterior X 29.0, down 51.9. R572 sits at 118, 2.0. The centre is set back to meet the existing 0.50 mm copper-edge rule. Keep the insulating plunger clear of J202. |
| MAIN LINK reliefs | x 0–8.5 and 33–40.5, y 0–5.6 | The two low flange bosses clear these reliefs. J106 and J107 use the rear flange datum, 2 mm behind the panel face for the drawing dimensions. |
| MAIN service space | x 98.5–132, y 52–78 | Preserve access on the front face. Check protruding connector tails and tool travel. |
| MAIN H5–H8 | (49.5,71.5), (92.5,71.5), (29,25.5), (84,25.5) | Ø2.7 mm. Align to CORE H1–H4 and check support height. |
| MAIN J301 and J302 | (61.5,53.75) and (61.5,33.75) | Top side. Seat W01 and W02 before lowering CORE. Check the key and A1 corners. |

**Follow W01 before laying out the rows.** J8 is fitted on opposite faces of TOP and BOT. Without twisting the flat cable, TOP J8.1 aligns with MAIN J101.40 and J8.40 aligns with J101.1. BOT J8.1 aligns with MAIN J102.1. Check the [cable schedule](../../mechanical/tables/board-cables.csv) and confirm exposed contact faces and actuator travel on samples. Never infer the cable order from the connector part number alone.

## Proposed JLCPCB build

See **Board Setup → Physical Stackup** in KiCad. The target thickness is 1.60 mm. Copper is 35 µm on the outside and 15.2 µm inside on multilayer boards.

| Use | Construction | Dielectric gaps from F to B in mm | Intended copper use |
| --- | --- | --- | --- |
| TOP, BOT, HP | Two layers, 1 oz outer | 1.530 nominal | Signal and return. Check routing capacity at J8. |
| NET | JLC04161H-7628 | 0.2104 / 1.065 / 0.2104 | Signal, ground, reference, signal |
| MAIN | JLC06161H-3313 | 0.0994 / 0.550 / 0.1088 / 0.550 / 0.0994 | Signal, ground, signal, power, ground, signal |
| CORE | JLC10161H-2116 | 0.1194 / 0.200 / 0.1118 / 0.200 / 0.1118 / 0.200 / 0.1118 / 0.200 / 0.1194 | Signal, ground, signal, power, ground, signal, power, signal, ground, signal |

Reconfirm the [published layer tables](https://jlcpcb.com/impedance) and the [CORE stack reference](../../third_party/board_reference/README.md) with the fabricator. Final impedance, drill sizes, via strategy and return paths require a routed board. The Main output J7 STEP tail at pad 3 measures 1.6 mm across at the board plane against a 1.2 mm drill. Check the manufacturer's terminal drawing and physical fit before accepting TOP and BOT.

Run [electrical checks](../../scripts/hardware/controller/check.py) with Python and [physical checks](../../scripts/hardware/controller/placed.py) with KiCad's Python from the repository root. See [interface verification](../controller/README.md) for definitions.
