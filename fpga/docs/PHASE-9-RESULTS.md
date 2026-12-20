# Phase 9 · Board feasibility

[Requirements](HARDWARE-REQUIREMENTS.md) · [Package inventory](../reports/audit/mig-catalog.json) · [Reproducible checks](../reports/audit/board.json) · [Current route status](FPGA-RESOURCE-BUDGET.md)

**No board release.** The integrated design exposes a wide synchronous register bus, prototype LINK signals and separate management streams. Its [187 mapped IOBs](../reports/audit/baseline-map.json) do not represent a proposed PCB. Compare two physical profiles using the existing XC7A200T-2FBG484I. Reserve 112 user pads for the mixer including debug and expansion. The optional single-rank memory study raises the reservation to 168. Neither count is an implemented adapter. No production pin locations, package constraints or configuration image are provided.

## Explore the interfaces

[Open the interactive map and contract](../contracts/README.md) · [Board UI folder](../board-ui/README.md)

[![Six banks, their reservations and the audio interface inspector](../board-ui/assets/previews/board-explorer.png)](../board-ui/html/index.html)

The map accounts for 107 input bits and 80 output bits in the Verilog top. Select **RTL signals** to inspect the direction, width and domain. The board budget groups signals by future adapter and includes reservations outside the core. The display does not imply a physical location for any port.

## Bank capacity

[ISE MIG 7 Series v2.0](MEMORY-ARCHITECTURE.md#ise-memory-controller-boundary) reports 285 user positions across six HR banks. There are 137 differential pairs including 23 DQS pairs and 24 clock pairs. These capabilities overlap. The [checker](../audit/board.py) reads the actual functional names and verifies positive and negative mates for the special resources in this study. Single-ended input clocks also reserve the unused mate. It checks two full data lanes with DQS after removing reference positions, two MRCC pairs in the memory control bank and all six shared configuration functions. Results give necessary capacity bounds only.

| Bank | Trial VCCO | Signals reserved | Pads | Input clocks | Additional held mates | Remaining |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| 16 | 1.8 V | ADC 4, DAC 2, USB 6, supervisor 6, timing 6, diagnostic 4, expansion 8 | 36 / 50 | 3 | 3 | 11 |
| 15 | 1.8 V | NETWORK 16 and LINK A 16 | 32 / 50 | 2 | 2 | 16 |
| 13 | 1.8 V | LINK B 16 and management 14 | 30 / 35 | 1 | 1 | 4 |
| 14 | 1.8 V | SPI configuration 6 and debug 8 | 14 / 50 | 0 | 0 | 36 |
| 35 | 1.5 V | Optional x16 data 22 plus two VREF positions | 24 / 50 | 0 | 0 | 26 |
| 34 | 1.5 V | Optional address and control 26, clocks 4, VREF 2 | 32 / 50 | 2 differential | 0 | 18 |

Five deliberate conflicts fail the check. Six more positions overflow bank 13. Two more clock inputs exhaust bank 16 clock pairs while raw pads still fit. A 3.3 V bank 14 or 1.8 V bank 35 breaks the proposed rails. Five DQS lanes cannot fit the data bank. The remaining 111 positions include partial DDR banks. Do not treat them as a pool for arbitrary use.

### Signal definitions

| Budget | What the candidate board must provide |
| --- | --- |
| Converter TDM | Two ADC data in, BCLK and FS in, two DAC data out. MCLK goes directly from the generator to converters in this example. |
| USB and MCU | Two data each way, BCLK and FS in. Four-wire SPI to a supervisor (historical direction superseded by C1 STM32 host), independent mute and permit inputs. The physical inhibit must also act outside the FPGA. No USB D+/D−, CC pins or high-voltage switching in these banks. |
| Timing and status | Core clock, tick, lock, sync and two-wire clock control. Only core clock uses a dedicated clock site in this group. Synchronize events or generate them internally. Four test observations for deadline, fault, ready and ownership. Eight expansion positions. |
| NETWORK, LINK A, LINK B | Independently reserve four TX bits, TX control, forwarded TX clock, four RX bits, RX control, RX clock, MDC, MDIO, reset and interrupt per port. The LINK count assumes gigabit PHYs with a new framing adapter. |
| Management | One 8-bit bidirectional bus with six controls, e.g. forwarded clock, select, direction, valid, ready and interrupt. Include turnaround, timing, reset and CDC checks. This bus has no implemented bridge yet. |
| Configuration and debug | Four data positions, flash select and PUDC_B in bank 14. Reserve eight debug signals. Separately preserve dedicated JTAG TCK, TMS, TDI, TDO and configuration clock, mode, CFGBVS, PROGRAM_B, INIT_B and DONE functions. These dedicated functions are outside the 285. |
| Optional DDR | 16 DQ, two DM, two DQS pairs. Example 14 address, three bank address, RAS/CAS/WE, CS, CKE, ODT, reset and one CK pair. Two further differential clock inputs for system and delay reference. Four reserved VREF positions across the banks. |

The candidate uses LVCMOS18 for the low-voltage buses and SSTL15 with differential clocks and strobes for the optional example. Require compatible peer voltages. Reject direct 2.5 or 3.3 V interfaces on the modeled banks. A 1.35 V DDR3L variant requires a separate SSTL135 review of both banks, reference, termination, clocking and generator rules. The memory banks share a column separate from 16–13. A generic count cannot check DQ ordering, address groups, clock regions, IDELAY resources, legal reference placement or generated controller rules. Validate them in the [legacy generator](MEMORY-ARCHITECTURE.md), package drawing and device tools.

Compare [UG475 package restrictions](https://docs.amd.com/api/khub/documents/kHyYQ6XzXnQwR2O~gaV~MQ/content) and [UG470 configuration voltage rules](https://docs.amd.com/api/khub/documents/FOs3lXmlcWxBhTIFxVKyGA/content#page=29). Keep bank 0, CFGBVS and the configuration-sharing banks compatible with the 1.8 V study throughout boot. Verify pulls, shared input behaviour, escape routing, decoupling and return paths. Model worst simultaneous transitions on the two PHYs in bank 15, the bus turnaround alongside LINK B, and the DDR byte groups. Include trace impedance, drive and slew, package delay, crosstalk into clocks and analog references, and measured load in the I/O constraints. Require a new placed design with the adapters and constrained input/output delays.

## Boot and recovery

The [supervisor proposal](../../docs/decisions/ADR-005.md#remembering-a-setup-after-power-loss) keeps boot straps, FPGA configuration images and per-show scene data separate. A controller can load different socket masks through the existing pre-tick interface without generating a new FPGA image.

[UG470 device table](https://docs.amd.com/api/khub/documents/FOs3lXmlcWxBhTIFxVKyGA/content#page=10) gives 77,845,216 configuration bits or 9,730,652 bytes for the uncompressed XC7A200T. **Actual file size is unavailable.** No bitstream was generated. Compare Master SPI ×4 with one protected recovery slot and one replaceable application. The two raw payloads need 19,461,304 bytes before erase alignment, version records, integrity data and headers. A 128 Mbit device cannot hold that layout. Screen 256 Mbit or larger and separately budget any CPU firmware. At a hypothetical sustained 25 MHz ×4 the data alone takes 0.77845 s per image. Measure initial clock, mode changes, configuration, validation and self-test time.

Verify the [addressing rules above 128 Mbit](https://docs.amd.com/api/khub/documents/FOs3lXmlcWxBhTIFxVKyGA/content#page=52), compatible read commands, power-up mode, legacy tool support and consistent addressing across fallback images. Require authenticated versions, read-back verification and atomic activation by an authorized updater. Keep the working recovery slot protected. On invalid metadata, interrupted update, failed self-test, lost supervision or a boot loop keep outputs inhibited. Test rollback at every erase and commit boundary, independent recovery access and cold and warm restarts.

## FPGA rails and heat

Use [DS181 operating conditions](https://docs.amd.com/api/khub/documents/iAkxxTOk96ANLJqYf2hgrQ/content#page=2) for the standard −2 industrial part. [Tables 5 through 7](https://docs.amd.com/api/khub/documents/iAkxxTOk96ANLJqYf2hgrQ/content#page=8) give a power-on requirement expressed relative to quiescent current. The last column substitutes **typical** quiescent values for orientation. These figures cannot size a regulator or bound load current.

| Rail | Nominal | Required power-on comparison | Example only |
| --- | --- | --- | --- |
| VCCINT | 1.00 V ±5% | INT quiescent + 340 mA | 328 + 340 = 668 mA |
| VCCBRAM | 1.00 V ±5% | BRAM quiescent + 80 mA | 11 + 80 = 91 mA |
| VCCAUX | 1.80 V ±5% | AUX quiescent + 50 mA | 73 + 50 = 123 mA |
| VCCO | Per bank above | I/O quiescent + 40 mA per bank | 5 mA base plus bank allowance. Recalculate per supply group. |

Plan the shared equal-voltage INT and BRAM rail first, then AUX and VCCO, with reverse shutdown. Check the applicable 0.2–50 ms ramp to 90%, all unused-bank and dedicated supplies including XADC and any transceiver requirements, power-good and cross-power paths. Keep mute independent of FPGA startup. Confirm stable rails and reference, valid configuration, local reset release, converter lock, clock and queue readiness, a validated scene and safe physical state before ramping audible outputs.

**Worst-case current, transient response and junction rise are TBD.** Require post-route activity with all strips, both transports, both links, simultaneous recalls and a worst toggle scene. Sweep process, voltage, temperature, PD and phantom loads, FPGA idle and startup, memory bursts and radio activity. Add capacitor charging, regulator response, supply routing drops and transient overshoot. Measure the rails and noise at the package and test supply loss under load. The industrial junction range extends to 100 °C. Set a positive design margin before calculating the required thermal resistance from worst dissipation and local inlet temperature. Qualify rack airflow, fans, blocked vents, acoustic noise and failure protection with the [full enclosure and power study](../../docs/research/POWER.md).

## Reproduce the count

From `fpga/`, use the local ISE MIG 7 Series v2.0 library containing `fpga_tlib` and `mem_tlib`. Supply its path in `MIG_ROOT`. Compare the inventory first. The checker refuses another package digest. Only aggregate results are published.

```bash
python3 audit/mig_inventory.py "$MIG_ROOT" build/catalog.json
python3 audit/board.py "$MIG_ROOT/fpga_tlib/artix7/7a/xc7a200tfbg484_pkg.xml" build/board.json
python3 -c "import json; assert all(json.load(open('build/'+a+'.json'))==json.load(open('reports/audit/'+b+'.json')) for a,b in (('catalog','mig-catalog'),('board','board')))"
```
