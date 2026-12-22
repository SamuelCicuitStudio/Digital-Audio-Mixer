# CORE controller and MAIN carrier

**22 December 2026 · C3 electrical target and C2 placement study.** Keep the 142 × 92 mm MAIN mounting pattern. Put the two fine-pitch BGAs, local memories and tightly coupled logic on a removable 72 × 54 mm CORE. Leave the front sockets, microphones, phantom, gain, output drivers, codecs, radio, Ethernet PHYs, mixer power, thermal control and power qualification on the carrier or their existing daughterboards. One mixer still has twelve FLEX sockets.

[System diagrams](../system/BETTY-system-C3.pdf) and [600 contact targets](contacts.csv) describe the new split. The [contact guide](contact-guide.pdf) checks both saved KiCad exports against the C3 targets. It flags 38 mismatches, including two HOST label changes on J301 A48 and A49. The remaining 36 require wiring changes, including J302.F10 and F9 for FX3 supervision. The board layouts predate this revision. Reconcile MAIN and CORE before assembly.

## Follow a signal

1. Start with the [709 package balls](balls.csv). Filter by U1 or U2 and the real package coordinate. The function column retains the pin name. A local entry has no additional external stub.
2. For a boundary signal, use the [600 contact assignments](contacts.csv) to find the connector on each board, the mating coordinate and both circuit endpoints. An unassigned GPIO has a unique contact on MAIN with no further connection. Do not drive these at boot.
3. Use the [component ownership table](ownership.csv) to find the board assigned to each part. It excludes the four array connectors.

[Open the proposed assembly](../../mechanical/board-fit.html#CORE). Review W01 and W02 under the front edge, J201 and J202 on the accessible top face, the two LINK housings at the back and antenna lead W10 to the right. Fit the two audio flex tails before mating the module. Keep the service headers accessible with the lid open and lift the module vertically after removing power and fasteners.

## Electrical partition

| Function | CORE | MAIN and other boards |
| --- | --- | --- |
| FPGA and memory | U1, U4 configuration flash, U6 HyperRAM, local 1 V supply U62 and GPIF II | Ethernet and audio converter interfaces, fault and mute indications |
| Supervisor | U2, U75 watchdog, U88 storage, translation and programming logic | U3 radio over SDIO, U5 and U85 USB policy, level input, STATUS, temperature and fan |
| Clock and reset | U40 and local dividers, oscillator and translation | Converter clocks and common external reset supervision. Recheck each domain and board skew. |
| HOST | U2 USB 2.0 High Speed | J1 through W08 to STM32. C3 source assigns CC to U103, with its own EEPROM U104. U86 remains unpopulated. W15 carries the proposed switched 5 V output. |
| COMPUTER | U1 bank 35 receives a 50.4 MHz GPIF clock on K4. | J5 accepts PD through W13. C3 source uses U98 for orientation and U96 FX3 for USB 3.0 and HS fallback. U5 and U85 handle sink policy. |

**Integration hold**. See the [USB C3 review](../docs/USB-REVIEW.md) and [FX3 pin list](../../fpga/contracts/fx3.csv). Do not mate the existing MAIN and USB designs.

## Pin accounting

The C3 [carrier check](../../scripts/hardware/controller/carrier.py) reserves U96 for the CYUSB3014-BZXI. The endpoint notation `FX3.F10` denotes U96 ball F10. The 134 distinct shared nets comprise 108 ordinary signals, 21 GPIF II signals, four supply rails and ground. J115 receives the independent W15 connection to HOST. Check the 36 MAIN connector positions including the W08 shield, both power pairs and the vacant J115.3 position against [the USB drawing](../studio/USB/README.md).

Run `python -B scripts/hardware/controller/test_contacts.py` to exercise the checker with synthetic carrier data and deliberately incorrect connections. This test cannot qualify the actual MAIN export. The full check also protects the 5,389 terminals on 1,406 MAIN parts outside the port and supply changes. Review any change to that baseline before replacing its digest.

The package contract has 95 base I/O plus 21 GPIF signals, all LVCMOS18. The first USB-only route matched the pin contract and failed setup timing. The [FPGA review](../../fpga/docs/LIVE-C1.md) explains the remaining checks.

The controller check follows the 16 GPIF data lines, PCLK and four controls from the FPGA package through J402 and J302 to their proposed FX3 pins. It also checks HOST DM and DP against the STM32 and reversed W08 contact order. These comparisons cover planned endpoints. Physical continuity through MAIN requires a matching KiCad export.

Use `python -B scripts/hardware/controller/check.py --core-only --core path/to/export` to compare a generated CORE netlist directly against the C3 design and the mechanical array coordinates. This check is independent of the unfinished MAIN migration. A stale CORE export must fail.

Run `python -B scripts/hardware/controller/check.py` for the CSV, IOC, firmware pin evidence and both Vivado pin files. Add `--fpga-package path/to/xc7a200tfbg484_pkg.xml --mcu-package path/to/STM32H7S3L8Hx.xml` when those vendor files are available. The local check matched all 285 SelectIO functions and all 225 STM32 positions by base pad name. The FPGA XML check covers only SelectIO. Use `--io path/to/live_io.rpt` to compare all 484 package functions and 116 fixed assignments against a Vivado report. Use `--intent-only` to restrict the schematic scope to CORE source before export.

| Group | Count | Use |
| --- | ---: | --- |
| Other boundary signals | 108 | Verify both sides in the KiCad netlists. |
| Spare FPGA I/O | 163 | Preserve existing 1.8 V bank assignments. Check VREF, multi-function, configuration and clock restrictions before use. |
| Spare STM32 GPIO | 90 | Check voltage domain, alternate function, boot, debug and oscillator conflicts per pin. |
| FX3 GPIF II | 21 | Sixteen bidirectional data lines, PCLK, ONLINE, READ, STROBE and READY on J402. |
| Reserved | 28 | Keep disconnected on both boards. These include the released transceiver sites. |
| Supply contacts | 32 | 8 for 5 V, 12 for 1.8 V, 10 for 3.3 V and 2 for 3.3 V analogue. |
| Ground | 158 | Verify return continuity and connector pin orientation. |

The entire GTP power group is unused. Follow [AMD UG482 table 5-4](https://docs.amd.com/api/khub/documents/Xk_zMbXsJj92suJ4_0Akkg/content#page=223). Ground the receive pins, analog supply pins and RREF on CORE. Leave TX and reference clock pairs floating. Enabling any transceiver would require a new CORE design.

U1 has 285 ordinary I/O positions, 116 application pins, six boot positions and 163 exposed spares. U2 has 152 GPIO positions, 62 assigned including FX3 I2C2 and 90 unused. Treat U1 N9/N10 thermal diode and U2 G1 VLXSMPS separately. Power, ground, references, dedicated configuration, local memories and the live processor interconnect do not become generic expansion pins. A future carrier can use routed spare signals after electrical review and an updated bitstream or pin configuration. Fixed bank voltages and simultaneous peripheral limits still apply.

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

Run `python -B scripts/hardware/controller/landings.py` from the project root. It pairs 600 nominal contact centres, checks the 8 mm gap and compares eight alignment holes against the board boundaries, mounts and package envelopes on both faces. Run `scripts/hardware/controller/placed.py` with the KiCad Python interpreter for the actual board files. It checks footprint locations, pad nets, hole centres, copper and paste apertures and all 600 contact centres across the two boards. Verify keyed body clearance and continuity on samples. Check simultaneous alignment of both arrays and four supports. The nominal 0.13 mm rigid misalignment allowance is a system budget. Do not use screws to force a misaligned mate.

D2 through D5 on both connectors are reserved and carry no power.

## Cost and sign-off

Request quotes for a six-layer carrier and ten-layer module, then compare a four-layer carrier after escape routing checks. The module blank is 3,888 mm², 29.76% of the 13,064 mm² MAIN blank. That moves 70.24% of the former board area out of the high-layer build while adding a second board. This is an area comparison. For cost, add carrier, module, four connectors, supports, two assembly setups, test and yield losses and compare against an equally populated single-board quote. Check layer count, drill rules, ground references, connector escape and rail distribution before choosing a stackup.

Use the CORE intent check first. Run the full carrier audit and regenerate the two-sided guide only after both exports implement C3. Run `python -B scripts/hardware/controller/review_contacts.py` to refresh the comparison while MAIN is under revision.

Run `python -B scripts/hardware/controller/check.py --intent-only --front-network` from the repository root to check the 16 NETWORK signals between the target CORE contacts and the saved MAIN XML. This also checks U20, the six bias resistors and the STM32 address. Add `--io path/to/live_io.rpt` to compare the implementation pin report. Check the actual latched straps on a prototype before accepting the physical interface.
