# BETTY schematic handoff

**C3 design review.** Start with the [system diagrams](../../hardware/system/BETTY-system-C3.pdf) and [electrical holds](../../hardware/docs/MAIN-POWER-REVIEW.md). Seven custom boards and the purchased RPS assembly form one mixer. The saved layouts are mechanical studies. Keep D14 and U86 unpopulated. Verify each export against its source before using it for PCB work.

## Board files and first sheet for each

Use the [project index](../../hardware/studio/index.html), [board dimensions](../../mechanical/tables/board-sizes.csv), [connector positions](../../mechanical/tables/board-connectors.csv) and [assembly view](../../mechanical/board-fit.html#angle). Select **Inside** to see the boards behind the finished panels.

| Project | Outline in mm | Responsibility |
| --- | --- | --- |
| MAIN | 142 × 92 with rear reliefs | Lower-layer carrier, converters, analog circuits, radio, both LINK ports and power |
| [CORE](../../hardware/controller/README.md) | 72 × 54, proposed | STM32, FPGA, U6 HyperRAM, flash, clocks and support, 8 mm above MAIN |
| TOP | 185.25 × 32 | FLEX 01–06 and Main L at 26.5 mm pitch |
| BOT | 185.25 × 32 | FLEX 07–12 and Main R at 26.5 mm pitch |
| NET | 27.5 × 32.25 | Upright NETWORK; front board edge aligns to the panel datum |
| USB | 38 × 26 | COMPUTER and HOST at 21.5 mm pitch. Check retention, protection, cable clearance and board interconnects. |
| HP | 38 × 30 | Horizontal jack and level board. W03 and W04 exit from HP to MAIN. |
| RPS | Purchased module | [RPS-65-24 interface](../../hardware/studio/RPS/BETTY-RPS.kicad_pro), AC-derived DC to MAIN J109 over W09 |

## Next board review

1. Check [MAIN and CORE](../../hardware/controller/README.md) against the [600-contact table](../../hardware/controller/contacts.csv). J301 mates with J401 and J302 with J402. Preserve spare, reserved and return contacts. Check connector orientation against the mechanical datums. The [FPGA assignments](../../fpga/contracts/physical-pins.csv) include the [21 GPIF signals](../../fpga/contracts/fx3.csv).
2. Compare the [saved harness](../../hardware/studio/harness.csv) to [sheet 23](../../hardware/system/BETTY-system-C3.pdf#page=23). W01 reverses the TOP J8 to MAIN J101 numbering. W02 runs one-to-one from BOT J8 to J102. Treat [W08](../../hardware/studio/USB/W08.csv), W13 and W15 as separate interfaces. Verify power, pair polarity and returns individually.
3. Confirm W10 from U3 to the front antenna bulkhead. Check the rear access axis of SW1 on MAIN. SW1 reaches U2 PG10 through the arrays. A five-second hold followed by release requests hotspot recovery. A fifteen-second hold requests network defaults. See the [control plan](CONTROL-PLAN.md).

## Power and USB

J109 carries AC-derived DC. D13 and the held D14 path separate that source from W13 via U5, U91 and D14. 20 V / 3 A targets full local operation. At 15 V / 3 A, confirm limited mode for up to four powered FLEX positions total across P48 and mono headphone AUX. Hold all other contracts, including 20 V / 2.25 A. LINK and USB export require local AC. Review [power constraints](../research/POWER.md#what-is-wired-today) and [operating modes](power-modes.html) before release. Keep the prototype unpowered.

| Interface | Data owner | Power and control |
| --- | --- | --- |
| COMPUTER J5 | U98 selects orientation. U96 FX3 exchanges USB 3.0 or high-speed fallback audio with U1 via GPIF II. | U5 and U85 negotiate input on W13. See [sensing and boot](../../hardware/docs/USB-REVIEW.md). |
| HOST J1 | STM32 USB 2.0 High Speed host for accessories. Stereo SAI carries the host audio path. | U86, U103 and U104 target AC-only 5 V at up to 3 A on W15. U107–U109 clear stale grants. See [restart conditions](../../hardware/docs/USB-REVIEW.md#host-restart-interlock). |
| NETWORK | U20 routes RGMII directly to U1. Control messages reach U2 through the FPGA mailbox. | Wired management and network recovery. The Wi-Fi radio provides the other mixer control path. |

COMPUTER carries DAW audio and essential transport management. Use Wi-Fi or NETWORK for the mixer interface on a tablet, phone or computer. See [transport ownership](HOST-TRANSPORT.md).

## Main sheet order

1. **Configuration and inhibit.** Check the local FPGA configuration flash, STM32 boot storage, clocks and watchdog on CORE. Trace the hardware mute veto back to MAIN through the contacts. Verify loss of clocks, rails and supervisor. Check P48 discharge before switching a socket.
2. **Timing and conversion.** Follow U30 and U31 to U1 and U1 back to U32 and U33 over the arrays. U2 SPI4 selects the converters. Check select polarity, inactive outputs, timing, voltage translation and shared MISO.
3. **Audio rows.** For FLEX n, route the selected input pair from the carrier to the preamp and ADC channel n. Route its independent DAC and line driver back on the output pair. The switches on MAIN must isolate both while switching. Channels 7–8 cross to the lower row from converter 0. Converter 1 uses slots 1–4 for FLEX 09–12. DAC1 slots 5–6 carry Main L/R. Use DAC1 slots 7–8 for cue L/R. This table numbers slots from one. Ignore unused input slots. [U33 OUT7/8 feed PHONES](../../fpga/docs/LIVE-C1.md#main-schematic-handoff) through dedicated filters and a separate enable request. Keep Main muted during the independent listening test.
4. **Row control.** U2 SPI2 drives two six-device PGA2500 chains. The left and right selects are independent. U76 selects the return. Check both fault paths and AFE_DISABLE. U82 requests P48 for each channel and U83/U84 control the two groups of headphone outputs. See [sheets 12–15](../../hardware/system/BETTY-system-C3.pdf#page=12).
5. **Supervisor.** U2 drives SPI1 to U1 in mode 0, MSB first. The [CubeMX configuration](../../firmware/stm32/BETTY/BETTY.ioc) specifies 100 MHz divided by 32, or 3.125 Mbit/s. Each eight-byte command takes 20.48 µs on the wire. Keep select active for all eight bytes. The response belongs to the preceding command. Check the [STM32 implementation](../../firmware/stm32/Drivers/FPGA/live_spi.c) against the [RTL interface](../../fpga/projects/vivado/betty_c1_live.v). Keep sample streams off SPI1.
6. **Transport.** Review each PHY, the USB pair map, independent power paths and radio bus. Confirm shields and ESD paths before placement.

## Component decisions

“Candidate” means the stated function or pin was checked. Every condition in the last column remains part of schematic review. No supplier ordering list is released.

| Part and evidence | Decision for the first drawing | Remaining decision |
| --- | --- | --- |
| 2 × [CS5308P-DN](https://statics.cirrus.com/pubs/proDatasheet/CS5308P_Datasheet.pdf#page=13) and 2 × [CS4308P-DN](https://statics.cirrus.com/pubs/proDatasheet/CS4308P_DS1317A3.pdf#page=13) | Candidate at 1.8 V I/O in secondary mode. Two TDM8 lanes each way. SPI software control. | Check common mode, gain and headroom, analog filters, loads, MCLK/PLL mode and clock tolerances. |
| [STM32H7S3L8H6](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf) | Retain U2 for the current [60 assignments](../../firmware/stm32/pins/pin-evidence.csv), HS host, SAI, SDIO and supervisory services. | Verify DMA concurrency, USB enumeration, thermal limits and boot handover. Boot and Appli currently overlap in internal flash. |
| [SN74AXC4T774](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf) | Cross the FPGA and supervisor logic levels on CORE. | Verify each direction, supply sequence, OE state and capacitive load against the actual contact map. |
| 3 × [DP83867IRRGZR](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=6) | RGZ numbers in the FPGA CSV. Separate 1.8 V RGMII, management, reset and interrupt per port. Use the [clock and strap review](../../fpga/docs/FPGA-INTERCONNECT.md#what-surrounds-the-ethernet-phy). | Check rail modes, bias and strap loads. |
| [NE8FBH-M-Gb](https://www.neutrik.com/en/product/ne8fbh-m-gb) and [NE8FDH-M-Gb](https://www.neutrik.com/en/product/ne8fdh-m-gb) | **Hold both jack symbols.** The mechanical drawings establish fit. The integrated magnetics need an internal circuit showing [four isolated PHY centre taps](https://www.ti.com/lit/an/snla246d/snla246d.pdf#page=9). | Verify winding polarity, termination and ninth contact. Otherwise change to a nonmagnetic jack and a separate qualified transformer, then redo fit. Only one magnetics stage. |
| USB front | COMPUTER and HOST use separate receptacles and PD controllers. | Verify both plug orientations, dead-battery startup, AC loss and reverse current. |
| [ESP32-C5-MINI-1U-N4](https://documentation.espressif.com/esp32-c5-mini-1_mini-1u_datasheet_en.pdf#page=14) | U3 uses 3.3 V SDMMC1 with PG6 enable. One W10 pigtail from the fourth-generation ANT1 socket to the front SMA bulkhead. Leave ANT2 pad 49 open. | Verify the W.FL or MHF IV plug, cable bend, approved antenna gain, reset, 3.3 V peaks, straps and SDIO timing. Validate 4 MiB flash and internal RAM budgets. |
| 12 × [NCJ6FA-H](https://www.neutrik.com/en/product/ncj6fa-h) | **P48 on hold.** Supplier specifies below 50 V. The [new MAIN circuit](../research/POWER.md#microphone-supply-in-main) targets 45.88 V nominal. The full [P48 range](https://schoeps.de/fileadmin/user_upload/user_upload/Downloads/Bedienungsanleitungen/Schoeps_Manual_V4_U_DE_1388740809.pdf#page=15) reaches 52 V open circuit. | Require independent overvoltage protection, proof of discharge and a rated path through W01/W02. Check load, plug identification, transients and external phantom. Change the connector or assembly if these limits cannot be guaranteed. |
| [NC3MAH](https://www.neutrik.com/en/product/nc3mah), [NRJ6HF](https://www.neutrik.com/en/product/nrj6hf), [NRJ-NUT-MK](https://www.neutrik.com/en/product/nrj-nut-mk) | Fixed balanced Main sockets and switched stereo phones jack. | Check switch normal contacts, shield policy, hardware retention, plug clearance and orientation. |
| [RK09K1130A5R](https://tech.alpsalpine.com/e/products/detail/RK09K1130A5R/) | Single 10 kΩ 1B control. Filter sense to PA0 and bias an open wiper toward minimum. Ramp stereo gain from the command. | Confirm terminal order, knob travel, sampling impedance and failure response. |
| [PGA2500](https://www.ti.com/product/PGA2500), OPA1652 and [OPA1622](https://www.ti.com/product/OPA1622) | Check the first channel from U113 through the filters and the separate headphone path. | Verify levels, noise, clipping, switching transients, dissipation and the simultaneous load on U61. |

## Timing evidence and clock domains

Start at 48 kHz. Each TDM8 lane uses eight 32-bit slots with 24 significant bits. The bit clock is 12.288 MHz at 48 kHz and 24.576 MHz at 96 kHz. Verify oscillator tolerance against the converter ceiling at 96 kHz. The 192 kHz mode is outside this design.

Use [sheet 9](../../hardware/system/BETTY-system-C3.pdf#page=9) for clock distribution. The FPGA core runs at 125 MHz. Converter and HOST SAI clocks are distinct inputs. FX3 supplies 50.4 MHz PCLK. Verify the [six live constraints and route evidence](../../fpga/docs/LIVE-C1.md) for the exact source revision. Check the remaining LINK domains separately. Do not infer timing closure from an earlier checkpoint.

## Repeat the checks

Run one heavy job at a time. From the repository root, compare the C3 design sources first.

```powershell
python -B scripts/hardware/controller/carrier.py --intent-only
python -B scripts/hardware/controller/check.py --intent-only --front-network
python -B scripts/hardware/controller/test_contacts.py
```

After TraceForge publishes the board projects, run `python -B scripts/hardware/controller/carrier.py` and `python -B scripts/firmware/stm32/pins/check_pins.py`. Review any mismatch against the actual KiCad exports. Rebuild the [system diagrams](../../hardware/system/README.md) once the board netlists agree.
