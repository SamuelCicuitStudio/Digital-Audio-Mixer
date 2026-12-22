# CORE controller and MAIN carrier

**22 December 2026 · C2 schematic and placement study.** Keep the 142 × 92 mm MAIN mounting pattern. Put the two fine-pitch BGAs, local memories and tightly coupled logic on a removable 72 × 54 mm CORE. Leave the front sockets, microphones, phantom, gain, output drivers, codecs, radio, Ethernet PHYs, mixer power, thermal control and power qualification on the carrier or their existing daughterboards. One mixer still has twelve FLEX sockets.

[Compare all 600 contacts side by side](contact-guide.pdf) or open the [MAIN](../studio/MAIN/README.md) and [CORE](../studio/CORE/README.md) project notes. The two six-row arrays use the same physical site names on both sides. The guide follows the KiCad PDFs and the electrically checked contact table.

## Follow a signal

1. Start with the [709 package balls](balls.csv). Filter by U1 or U2 and the real package coordinate. The function column retains the pin name. A local entry has no additional external stub.
2. For a boundary signal, use the [600 contact assignments](contacts.csv) to find the connector on each board, the mating coordinate and both circuit endpoints. An unassigned GPIO has a unique contact on MAIN with no further connection. Do not drive these at boot.
3. Use the [1,618 component decisions](ownership.csv) for the original parts. The split assigns 159 to CORE and 1,459 to MAIN before adding mating connectors and changing the bridge. Check both the explicit bypass pins and Studio support groups. C353 follows the watchdog U75 and C758 follows the reset buffer U93. C759 and C760 are transmitter coupling capacitors on CORE.

[Open the proposed assembly](../../mechanical/board-fit.html#CORE). Review W01 and W02 under the front edge, J201 and J202 on the accessible top face, the two LINK housings at the back and antenna lead W10 to the right. Fit the two audio flex tails before mating the module. Keep the service headers accessible with the lid open and lift the module vertically after removing power and fasteners.

## Electrical partition

| Function | CORE | MAIN and other boards |
| --- | --- | --- |
| FPGA and memory | U1, U4 configuration flash, U6 HyperRAM, local 1 V supply U62 and transceiver support | Ethernet and audio converter interfaces, fault and mute indications |
| Supervisor | U2, U75 watchdog, U88 storage, translation and programming logic | U3 radio over SDIO, U5 and U85 USB policy, level input, STATUS, temperature and fan |
| Clock and reset | U40 and local dividers, oscillator and translation. U93 reset conditioning | Converter clocks and common external reset supervision. Recheck each domain and board skew. |
| USB / PD | U2 USB HS pair | Right receptacle to W08.2 and W08.3, CC to U5. Only W13 carries the front USB power input or accessory output. |
| PCIe audio on AC | U1 transceiver lane 3, local TX coupling and reset. No second endpoints on these traces. | Left receptacle, candidate bridge and crystal on USB. W08 brings PCIe, reset and reference clock across MAIN to CORE. Both orientations, clock direction and end-to-end loss need review. |

**Clock hold** · W08 contacts 16 and 17 reach the output pads of unpopulated U95. They do not reach FPGA F6 and E6 through this open circuit. The proposed bridge would drive a reference toward CORE. Verify the receiver and termination before replacing the generator. Never populate competing drivers. Neither the candidate ball map nor the firmware is released. See the [front-end evidence](../ASMEDIA-COMPARISON.md).

## Pin accounting

The FPGA constraints cover 96 programmable I/O and six dedicated transceiver pins. The **other six connected general-purpose positions** serve configuration flash and PUDC_B. Keep those on CORE. The 102 constrained pins and 102 connected general-purpose positions are different sets. On U2, the pin evidence and CubeMX project agree on 60 assignments including PA8 at F12 for STATUS. These checks establish the source assignments. The two exported netlists agree on the 113 shared signals and five rails or returns. Routing, return paths and electrical operation still need verification.

Run `python -B hardware/controller/check.py` for the CSV, IOC, firmware pin evidence and both Vivado pin files. Add `--fpga-package path/to/xc7a200tfbg484_pkg.xml --mcu-package path/to/STM32H7S3L8Hx.xml` when those vendor files are available. The local check matched all 285 SelectIO functions and all 225 STM32 positions by base pad name. The FPGA XML check covers only SelectIO.

| Group | Count | Use |
| --- | ---: | --- |
| Existing boundary signals | 113 | Each exported net has a terminal on each side. |
| Spare FPGA I/O | 183 | Preserve existing 1.8 V bank assignments. Check VREF, multi-function, configuration and clock restrictions before use. |
| Spare STM32 GPIO | 92 | Check voltage domain, alternate function, boot, debug and oscillator conflicts per pin. |
| Unused receivers | 6 | Bring each pin separately through CORE. Ground J302 F30, F31, F36, F37, F42 and F43 on MAIN. A future carrier must change these connections before enabling those lanes. |
| Unused transmitters and clock | 8 | Leave the three TX pairs and second reference pair floating at the carrier. |
| Supply contacts | 32 | 8 for 5 V, 12 for 1.8 V, 10 for 3.3 V and 2 for 3.3 V analogue. |
| Supply reservation | 8 | Keep D2–D5 on both arrays open at both ends pending the design of the switched native supply. |
| Ground | 158 | Returns include guards beside the USB and PCIe pairs. Check return continuity on both sides. |

The active PCIe link uses physical transceiver channel 3 in quad 216. For channels 0–2, follow [AMD UG482, table 5-6](https://0x04.net/~mwk/xidocs/ug/ug482_7Series_GTP_Transceivers.pdf#page=224). The six receiver connections on MAIN are separate from the 158 return contacts. Do not power CORE without a carrier or fixture providing their terminations. Check the analogue supplies and calibration resistor on CORE regardless of lane usage.

U1 has 285 ordinary I/O positions, 102 connected and 183 exposed spares. U2 has 152 GPIO positions, 60 connected and 92 unused. Treat U1 N9/N10 thermal diode and U2 G1 VLXSMPS separately. Power, ground, references, dedicated configuration, local memories and the live processor interconnect do not become generic expansion pins. A future carrier can use routed spare signals after electrical review and an updated bitstream or pin configuration. Fixed bank voltages and simultaneous peripheral limits still apply.

## Candidate connector pair

Two [SEAF-50-05.0-L-06-2-A-K-TR](https://www.samtec.com/products/seaf-50-05.0-l-06-2-a-k-tr) receptacles on MAIN mate with two [SEAM-50-03.0-L-06-2-A-K-TR](https://www.samtec.com/products/seam-50-03.0-l-06-2-a-k-tr) headers on CORE. Each array has six rows of 50 contacts on a 1.27 mm pitch. The [stack table and alignment guidance](https://suddendocs.samtec.com/notesandwhitepapers/seam-seaf.pdf#page=4) give 8 mm nominal separation. The [family drawing](https://suddendocs.samtec.com/catalog_english/seaf.pdf#page=2) sets the body study. Verify the exact [header](https://suddendocs.samtec.com/prints/seam-xx-xx.x-xxx-xx-x-a-xx-k-tr-mkt.pdf) and [socket](https://suddendocs.samtec.com/prints/seaf-xx-xx.x-xx-xx-x-xx-mkt.pdf) land patterns, solder charges, pick and place, coplanarity and stacked tolerance before layout.

| MAIN | CORE underside | Case X / depth | CORE local X / depth | MAIN local X / depth |
| --- | --- | --- | --- | --- |
| J301 | J401 | 147.5 / 78.25 | 36 / 22.25 | 61.5 / 38.25 |
| J302 | J402 | 147.5 / 98.25 | 36 / 42.25 | 61.5 / 58.25 |

### Contact orientation

Coordinates above start at the left and front of the laminate. Looking down onto MAIN with the front panel at the bottom, A1 is at the lower right and F50 is at the upper left. For the underside of CORE viewed from below with the front panel still at the bottom, A1 is at the lower left. Mirror the header land drawing exactly once when projecting the two boards onto the same plane.

| Installed corner, case X / depth in mm | J301 ↔ J401 | J302 ↔ J402 |
| --- | --- | --- |
| A1 | 178.615 / 75.075 | 178.615 / 95.075 |
| F1 | 178.615 / 81.425 | 178.615 / 101.425 |
| A50 | 116.385 / 75.075 | 116.385 / 95.075 |
| F50 | 116.385 / 81.425 | 116.385 / 101.425 |

Use the six-row mating faces in [SEAF figure 4](https://suddendocs.samtec.com/prints/seaf-xx-xx.x-xx-xx-x-a-xx-k-tr-mkt.pdf#page=3) and [SEAM figure 6](https://suddendocs.samtec.com/prints/seam-xx-xx.x-xxx-xx-x-a-xx-k-tr-mkt.pdf#page=5) to identify rows A to F. Keep the [socket land drawing](https://suddendocs.samtec.com/prints/seaf-xx-xx.x-xx-xx-x-xx-footprint.pdf#page=1) in its printed orientation. Rotate the **entire** [header land drawing](https://suddendocs.samtec.com/prints/seam-xx-xx.x-xx-xx-x-xx-footprint.pdf#page=1) by 180° on the underside view, including its key and both posts. Then reflect into assembly view once. Each locating pin seats in its own PCB. Only the 300 electrical contacts must coincide across a pair.

| Two Ø1.27 mm registration holes per connector | Left hole in case X / depth, mm | Right hole in case X / depth, mm |
| --- | --- | --- |
| MAIN J301 | 113.96 / 78.25 | 181.04 / 75.20 |
| CORE J401 | 113.96 / 81.298 | 181.04 / 78.25 |
| MAIN J302 | 113.96 / 98.25 | 181.04 / 95.20 |
| CORE J402 | 113.96 / 101.298 | 181.04 / 98.25 |

The holes are 67.08 mm apart along X. The SEAM body extends 34.24 mm each way from the contact array centre. Allow an additional 0.89 mm for its key towards the right in assembly view. The 72 mm board gives a nominal 0.87 mm margin to that edge.

Run `python -B hardware/controller/landings.py` from the project root. It pairs 600 nominal contact centres, checks the 8 mm gap and compares eight alignment holes against the board boundaries, mounts and package envelopes on both faces. Run `hardware/controller/placed.py` with the KiCad Python interpreter for the actual board files. It checks footprint locations, pad nets, hole centres, copper and paste apertures and all 600 contact centres across the two boards. Verify keyed body clearance and continuity on samples. Check simultaneous alignment of both arrays and four supports. The nominal 0.13 mm rigid misalignment allowance is a system budget. Do not use screws to force a misaligned mate.

The native 5 V allocation is a provisional power reservation only. Its source, gating, return capacity and feed to the front bridge still need design. It must never backfeed the USB port. Confirm the power domains and use measured simultaneous loads, copper temperature rise, inrush, drop, current sharing and derating for every rail. Keep native audio disabled until tested.

## Cost and sign-off

Request quotes for a six-layer carrier and ten-layer module, then compare a four-layer carrier after escape routing checks. The module blank is 3,888 mm², 29.76% of the 13,064 mm² MAIN blank. That moves 70.24% of the former board area out of the high-layer build while adding a second board. This is an area comparison. For cost, add carrier, module, four connectors, supports, two assembly setups, test and yield losses and compare against an equally populated single-board quote. Check layer count, drill rules, ground references, connector escape and rail distribution before choosing a stackup.

Run `python -B hardware/controller/check.py` from the repository root. The checker reads both physical designs, the [bypass table](../source/bypass.csv) and both native KiCad XML exports. It verifies part numbers, footprints, DNP status, 1,898 CORE terminals and 6,212 MAIN terminals. Collapsing the two connector pairs and the 289 new spare routes must recover the original 6,910-terminal fingerprint. Run `python -B hardware/controller/guide.py` with PyMuPDF installed to regenerate the paired guide after an export.
