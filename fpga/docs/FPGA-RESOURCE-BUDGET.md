# Part verification and workload estimates

[Architecture](FPGA-ARCHITECTURE.md) · [Reproduce calculations](../scripts/budget.py) · [Measured tool results](FPGA-VALIDATION-REPORT.md)

## Selected silicon

AMD [DS180, tables 4 and 5](https://docs.amd.com/api/khub/documents/2LByHkO~nSZXcei2D55fTg/content#page=3) lists the XC7A200T die resources and FBG484 package limits. The working part is **XC7A200T-2FBG484I**. [DS180 table 12 and ordering diagram](https://docs.amd.com/api/khub/documents/2LByHkO~nSZXcei2D55fTg/content#page=15) and [DS181](https://docs.amd.com/api/khub/documents/iAkxxTOk96ANLJqYf2hgrQ/content#page=3) identify the standard -2 industrial grade and its −40 to +100 °C junction range. ISE uses `xc7a200t-2-fbg484`. The I suffix belongs on the order code. No procurement, thermal or board sign-off follows from tool recognition.

| Resource | Device or package limit | Approximate 70% planning level |
| --- | ---: | ---: |
| Logic cells | 215,360 | Descriptive only |
| LUTs, 33,650 slices × 4 | 134,600 | 94,220 |
| Flip-flops, 33,650 × 8 | 269,200 | 188,440 |
| DSP48E1 | 740 | 518 |
| RAMB36 equivalents | 365 (730 half blocks) | 255 |
| Clock management tiles | 10, each with MMCM and PLL | 7 |
| User I/O on FBG484 | 285 | 199 |

AMD [UG479](https://docs.amd.com/api/khub/documents/gu4oRPFEh_Pm2uaAlfY6Kg/content#page=9) describes the signed 25 × 18 multiplier and 48-bit accumulator. Multi-precision products may occupy several slices. BRAM totals 13,140 Kibit = 1,681,920 bytes ≈ 1.604 MiB including parity. Port width, bank layout, parity use and duplication reduce effective storage. The package also exposes four GTPs. Pin direction, bank voltage, clock placement and routing still constrain usable counts.

Review each resource separately. Treat 70% as an early review threshold. Check routing congestion, clock buffers and per-bank placement even below it. Keep the XC7A100T-2FGG484I as a future cost study only.

## Scheduled stress case

Exercise 192 candidate source streams, six biquads each at five products per section and 32 fully populated sends per source. This synthetic load costs **11,904 products per frame**. It excludes dynamics, effects, coefficient interpolation, output EQ and communication. Allow 80% of the shortest nominal frame for issuing products, rounding down. The remaining 20% is an unverified scheduling reserve. Each ideal lane starts one complete product per cycle. There is no assumption that one lane equals one DSP48E1.

| Fs | Clock | Nominal cycles, short / long | Issue cycles | Minimum ideal lanes |
| ---: | ---: | ---: | ---: | ---: |
| 48 kHz | 100 MHz | 2083 / 2084 | 1666 | 8 |
| 48 kHz | 125 MHz | 2604 / 2605 | 2083 | 6 |
| 48 kHz | 150 MHz | 3125 / 3125 | 2500 | 5 |
| 96 kHz | 100 MHz | 1041 / 1042 | 832 | 15 |
| 96 kHz | 125 MHz | 1302 / 1303 | 1041 | 12 |
| 96 kHz | 150 MHz | 1562 / 1563 | 1249 | 10 |
| 192 kHz | 100 MHz | 520 / 521 | 416 | 29 |
| 192 kHz | 125 MHz | 651 / 652 | 520 | 23 |
| 192 kHz | 150 MHz | 781 / 782 | 624 | 20 |

At 125 MHz and 96 kHz, 15,625 ticks span 12 nominal audio frames. Eleven intervals have 1,302 cycles and one has 1,303. Use the short interval for admission and subtract further tolerance for asynchronous clocks. Re-evaluate at each rate. The script writes `build/budget.csv`. Validate inferred multiplier sharing, RAM conflicts and actual critical paths before committing to any simultaneous channel count.

## S027D · Twelve independent input strips

The [XST review](../reports/implementation/S027D-xst.json) covers `betty_system` including the [eight-band strips](FEATURES.md), mixer, group, network and serial audio. It reports 106,215 LUTs (78.9%), 68,737 flip-flops (25.5%), 238 DSP48E1s (32.2%), 39 block RAM/FIFO tiles and four global buffers. The 187 test ports include parallel control and byte interfaces. The LUT count exceeds the planning level by 11,995. Of those total LUTs, 18,555 implement storage. Investigate duplicated sample history and buffering before reducing the EQ count. The filter arithmetic already executes one section at a time.

Pre-route timing was estimated at 6.470 ns on a dynamics path. Only the placed and routed report establishes actual internal slack. XST reported zero errors and 4,009 warnings. Most concern trimmed or unconnected nodes and constant inputs. Review truncation in gain interpolation, bounded counters, unused test signals and the KEEP conflict in reset release before board implementation. Check reset synchronizer placement on the final netlist.

To reproduce this estimate after running the system target, use `python fpga/scripts/synthesis_review.py fpga/build/system.XXXXXX fpga/build/xst-summary.json` from the root. Match the source hashes to the synthesis inputs. This exporter checks the project list and reports all warning categories separately from routing.
