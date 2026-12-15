# Part verification and workload estimates

[Architecture](FPGA-ARCHITECTURE.md) · [Reproduce calculations](../scripts/budget.py) · [Measured tool results](FPGA-VALIDATION-REPORT.md)

## USB, FLEX and NETWORK changes after T

The independent hierarchical xc7 runs below exclude pads and global clock buffers. Each module entry already includes all its instances. Sum each entry once. Comparisons apply to the same Yosys flow. Placement, timing and the external interfaces remain separate gates.

| Revision | LUT | Flip-flops | DSP48 | RAMB18 | RAMB36 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [U · USB ownership](../reports/audit/structure-U.json) | 97,667 | 90,371 | 264 | 16 | 24 |
| [V · Fresh capture](../reports/audit/structure-V.json) | 97,979 | 90,380 | 264 | 16 | 24 |
| [W · FLEX fault containment](../reports/audit/structure-W.json) | 97,902 | 90,380 | 264 | 16 | 24 |
| [X · NETWORK permission](../reports/audit/structure-X.json) | 92,821 | 90,382 | 264 | 16 | 24 |
| [Y · LINK map numbering](../reports/audit/structure-Y.json) | 92,824 | 90,382 | 264 | 16 | 24 |

The V build used 312 more LUTs and nine more flip-flops than U. W used 77 fewer LUTs than V. Synthesis can change how surrounding logic is mapped, so the difference does not measure the isolated area of a guard.

Between W and X only the NETWORK receiver and its parent changed in the integrated RTL. Their combined direct costs went from 547 to 563 LUTs and 4,973 to 4,975 flip-flops. The unchanged LINK receiver mapped to 6,042 LUTs across two instances, down from 11,158. This accounts for most of the difference in the total. The [separate generic-cell study](../reports/audit/portability-X.json) produced the same result as W for all six isolated blocks. Retain the higher resource estimate for planning until the ISE implementation is measured.

Y adds three LUTs in the map lease. Its [logical port map](../reports/audit/port-map-Y.json) and six [generic synthesis blocks](../reports/audit/portability-Y.json) retain the same results. The [lint inventory](../reports/audit/quality-Y.json) records 127 warnings. These checks leave routed timing pending.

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

## Integrated placement before the audit repairs

The [completed ISE MAP](../reports/audit/baseline-map.json) is tied to the 32 inputs of the `a8a760f` implementation. It includes physical packing changes made after the initial mapping estimate. [AMD DS180 tables 4 and 5](https://docs.amd.com/api/khub/documents/2LByHkO~nSZXcei2D55fTg/content#page=3) and the installed part report agree on die and package capacities.

| Resource | Used | Available | Used % |
| --- | ---: | ---: | ---: |
| LUTs | 84,404 | 134,600 | 62.71 |
| Occupied slices | 25,272 | 33,650 | 75.10 |
| Slice register sites | 68,738 | 269,200 | 25.53 |
| Memory LUTs | 12,323 | 46,200 | 26.67 |
| DSP48E1 | 238 | 740 | 32.16 |
| BRAM, 36 Kb equivalent | 38.5 | 365 | 10.55 |
| Global buffers | 4 | 32 | 12.50 |
| MMCM / PLL | 0 / 0 | 10 / 10 | 0 |
| Bonded I/O | 187 | 285 | 65.61 |

Of the register sites, 68,737 are flip-flops and one is used for logic. There are zero inferred latches. The memory LUTs include 10,268 dual-port, 1,908 single-port and 147 shift-register sites. BRAM comprises 25 full blocks and 27 halves. No serializer or deserializer was used. There are 878 distinct control sets, 49,457 fully occupied LUT/FF pairs and 1,811 LUTs used exclusively for routing. Slice occupancy misses the 30% spare guideline by 1,717 slices. Planning by LUT count alone overstates the room for growth. No routing track utilization percentage is available.

The MAP warning groups include 1,838 signals with unloaded destinations, including unused RAM outputs, and 187 I/O sites with incomplete constraints. NGDBuild 478 concerns a buffered LINK reset/control signal with no clock sinks. The fourth BUFG is a control distribution resource. Review physical reset fanout and clock buffer use before adding clock managers. Leave real I/O standards and locations open until the electrical interface is qualified.

## Independent subsystem costs

The [Yosys comparison](../reports/audit/structure-costs.json) groups direct costs from [the original top](../reports/audit/baseline-structure.json) and [the guarded top](../reports/audit/guarded-structure.json) through `961d8b9`. Both are hierarchical `synth_xilinx` runs with pads and global buffers omitted. Each row includes all instances of its assigned module types. Shared definitions are counted just once across the table. Different packing, pruning and inference rules explain why these figures must stay separate from ISE MAP.

| Subsystem | LUT | FF | DSP | RAMB18 | RAMB36 | LUT change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Input strips | 36,504 | 33,912 | 204 | 12 | 0 | +228 |
| Meters and peak/RMS detectors | 6,250 | 6,484 | 41 | 0 | 0 | +1,452 |
| LINK | 36,251 | 20,892 | 0 | 0 | 0 | −5 |
| NETWORK | 9,172 | 12,755 | 0 | 0 | 24 | +1,012 |
| Serial bridges | 2,485 | 2,908 | 0 | 0 | 0 | 0 |
| Mixer and control | 12,228 | 8,428 | 19 | 4 | 0 | +1,694 |
| CRC and rounding | 3,687 | 0 | 0 | 0 | 0 | 0 |
| **Total** | **106,577** | **85,379** | **264** | **16** | **24** | **+4,381** |

The 256-sample playback queue accounts for the new large RAMs. The FLEX guard itself costs 103 LUTs. Twelve ramp multiplies maintain concurrent channel changes, while the added observer scans 50 taps with two DSPs. Two `link_path` instances consume 15,150 LUTs and 7,488 mux primitives. Packet receive and transmit add 11,158 and 5,352 LUTs respectively. Measure the benefit of indexed word memories in place of wide selectors while retaining the forwarding deadline. Twelve `strip_bank` instances use 12,924 LUTs and 12,168 FFs for independent validation and parameter banks. Consider sharing upload validation before sharing live channel arithmetic. Avoid reducing the eight-band specification without measurements. Review Yosys warnings on RAM primitive data/parity port resizing before using a mapped netlist in equivalence tests.

## Integrated timing before the audit repairs

**Release blocked.** The [baseline route](../reports/audit/baseline-timing.json) is the same [source set and placement](../reports/audit/baseline-map.json) as the pre-audit integration at `a8a760f`. ISE 14.7 for `xc7a200t-2-fbg484` routed every signal and failed the timing check. Keep the nonzero return from [the implementation script](../scripts/ise.sh). The [legacy strip](../reports/audit/legacy-timing.json) passed with +0.099 ns setup and +0.010 ns hold under one 8 ns constraint. That measurement covers a different top and cannot qualify the integrated console.

| Internal group | Required period | Paths / endpoints | Setup slack | Hold slack | Failing endpoints |
| --- | ---: | ---: | ---: | ---: | ---: |
| Core | 8 ns | 64,313,454 / 421,076 | −3.517 ns | 0.000 ns | 62,904 |
| Converter BCLK | 20 ns | 10,103 / 4,316 | +2.419 ns | +0.038 ns | 0 |
| USB peer BCLK | 20 ns | 10,103 / 4,316 | +4.594 ns | +0.020 ns | 0 |

Setup and hold values come from PAR. TRCE reports minimum periods of 11.517, 15.162 and 12.409 ns respectively. A half-cycle constraint can make the minimum period and the period minus setup slack differ. The 6.470 ns XST estimate was optimistic. The 86.828 MHz reciprocal of the routed core period is a frequency estimate for this placement. No hardware frequency is qualified.

| Candidate core | Period minus reported minimum | Clocks left after peak at 48 / 96 / 192 kHz |
| --- | ---: | ---: |
| 100 MHz | −1.517 ns | 1,467 / 425 / −96 |
| 125 MHz | −3.517 ns | 1,988 / 686 / 35 |
| 150 MHz | −4.8503 ns | 2,509 / 946 / 165 |

The table screens one route and the [616-clock workload](../reports/audit/full-line.json). Only the middle frequency was actually constrained. 100 MHz cannot serve the schedule at 192 kHz, and would need a separate 125 MHz byte interface for gigabit operation. Retain 125 MHz as the engineering target. None of the candidates clears timing on this route.

### Worst examples

| Start to destination | Setup slack | Interpretation |
| --- | ---: | --- |
| Topology size to reverse LINK history | −3.517 ns | A change of size drives reverse rank, historical read selection, validity, PCM choice and a second memory. |
| Strip 2 parameter bank to automatic gain multiplier | −3.494 ns | Active control selection, bounded step arithmetic and comparison reach the multiplier input. |
| Group mode to network sample storage | −3.490 ns | Ownership through session qualification drives a large write-enable network. |

The worst path has seven logic levels. Logic contributes 1.807 ns and interconnect 9.598 ns, including one 3.277 ns net. Skew is −0.077 ns with 0.035 ns uncertainty. The reported reverse rank bit fans out to 2,019 loads. On the queue path the service gate has 2,530 loads. Inspect placement and reduce broad enables before increasing frequency. Routing dominates these examples. There is no independent congestion map.

### Unconstrained coverage

TRCE with `-u 10` adds 260 hold findings outside the PERIOD groups for a total of **63,164 errors**. The ten worst reported examples cross the converter FIFO Gray pointers to their first synchronizer stages. The worst runs from `converters/to_core/rgray_2` to `r1_2` with 0.179 ns data delay, 0.555 ns skew and 0.035 ns uncertainty, giving −0.411 ns in the reported analysis. The phase relationship of independent clocks is unknown. This does not establish a synchronous hold failure within either clock. It is also insufficient evidence to accept a real CDC. Review all crossings including bundled data, constrain maximum delay and skew according to the source update interval, verify synchronizer placement and reset recovery/removal, then inspect the new exceptions and their coverage. The [clock audit](CLOCK-ARCHITECTURE.md) defines the remaining tests.

TRCE enumerates 150,582,653 core input paths, 885 core output paths, 896 / 4 converter and 950 / 4 peer input / output paths without external offsets. The separate unconstrained group contains 95,529 paths and a 19.168 ns maximum from PC session to USB enable. The wrapper exposes synchronization assumptions as ports. Supply real capture edges, generated clocks, duty cycles, source jitter and per-interface setup/hold budgets before evaluating the final top. ISE reported resolved constraint intersections. Review the TSI report with the actual clock relationships. [The current UCF](../constraints/ise/system.ucf) contains no multicycle or false-path exceptions. Neither a relaxed PERIOD nor a blanket exclusion of clock crossings proves timing.

## Timing-focused revision

[Matched Yosys comparison](../reports/audit/changes-T.json) between the [diagnostic and delayed-grant revision](../reports/audit/structure-Q.json) and the [timing-focused implementation](../reports/audit/structure-T.json). Both use the same Artix-7 mapping flow, no I/O pads or automatic clock buffers. The same 35 module types elaborate into 206 instances. The [revision notes](PHASE-7-RESULTS.md#revision-t-implementation) explain the conditions needed for equivalence.

| Resource | Before | After | Change |
| --- | ---: | ---: | ---: |
| LUT primitives | 107,049 | 97,573 | −9,476 |
| Flip-flops | 85,727 | 90,368 | +4,641 |
| DSP48 | 264 | 264 | 0 |
| RAMB36 / RAMB18 | 24 / 16 | 24 / 16 | 0 / 0 |

Input processing saves 9,456 LUTs and uses 432 additional flip-flops. LINK adds 4,209 flip-flops to prepare the historical words. The two delay sweeps and full-system runs retain the same clock counts. The revised estimate still exceeds the preliminary 70% LUT review threshold by 3,353 LUTs. The hierarchical estimate cannot be subtracted from an ISE MAP count. A same-tool implementation comparison must also cover distributed RAM occupancy, routing, control sets, register duplication and timing.

## XST comparison of the two integrated revisions

[Original estimate](../reports/implementation/S027D-xst.json) · [Revised estimate](../reports/audit/synthesis-T.json) · [Memory shapes and warnings](../reports/audit/xst-comparison.json)

| XST count | Baseline | Timing revision | Difference |
| --- | ---: | ---: | ---: |
| Slice LUTs | 106,215 | 96,564 | −9,651 |
| LUTs used as logic | 87,660 | 89,562 | +1,902 |
| LUTs used as memory | 18,555 | 7,002 | −11,553 |
| Slice registers | 68,737 | 75,523 | +6,786 |
| DSP48E1 | 238 | 252 | +14 |
| RAMB36E1 plus RAMB18E1 | 25 + 27 | 107 + 29 | +83 RAMB36 equivalents |
| IOB / global buffers | 187 / 4 | 187 / 4 | 0 / 0 |
| Pre-route period estimate | 6.470 ns | 6.470 ns | 0 ns |

The comparison includes the added meters, queue expansion, FLEX guard, diagnostics and timing changes together. Reduced LUT memory explains the total decrease even though logic LUTs grew. XST placed the four-deep playout array in distributed RAM. The 256 × 1,728 replacement uses block memory. Two of the four 8 × 1,800 arrays and both 8 × 300 arrays also moved into block memory. These shallow, wide transfers waste physical capacity but avoid large distributed reads. Validate both placement and timing before changing the tradeoff. The revised estimate uses 121.5 of 365 RAMB36 equivalents. The optional effect study used the smaller baseline and must be recalculated for any real admission decision.

XST reported zero errors and 6,162 warnings. Of 4,896 unconnected sequential nodes, 2,124 match the wide settings vectors and 612 match staging vectors. Constant fields and unused sides of mono lanes permit trimming. The [numerical replay](../reports/audio_quality/numeric-T.json) exercised the modified parameter banks. Preserve the 41 width diagnostics and the reset chain KEEP conflict for further review. A source attribute cannot establish correct synchronizer placement or delay. The estimated longest path still starts at a dynamics target gain. The earlier physical critical path was different. Only the integrated implementation can decide whether the revised design is faster.

Regenerate from the two completed XST directories using `python3 scripts/synthesis_review.py build/revised build/synthesis.json` and `python3 audit/xst_compare.py build/original build/revised build/comparison.json`. The second script checks warning populations and DSP counts against the published estimates before comparing memory shapes. Each implementation needs its own frozen source and project list.

## MAP comparison of the two integrated revisions

[Original MAP](../reports/audit/baseline-map.json) · [Revision T MAP](../reports/audit/map-T.json) · [Report extraction](../audit/map_review.py)

| ISE 14.7 MAP measure | Baseline | Revision T | Difference |
| --- | ---: | ---: | ---: |
| Slice LUTs | 84,404 | 79,184 | −5,220 |
| Occupied slices | 25,272 | 25,354 | +82 |
| Slice registers | 68,738 | 75,687 | +6,949 |
| Inferred latches | 0 | 0 | 0 |
| Unique control sets | 878 | 1,470 | +592 |
| DSP48E1 | 238 | 252 | +14 |
| 36 Kbit block RAM equivalents | 38.5 | 121.5 | +83 |
| Bonded IOBs / global buffers | 187 / 4 | 187 / 4 | 0 / 0 |

The revised placement uses 58.829% of the LUTs but occupies 75.346% of the slices. More registers and control sets accompany the LUT reduction. Occupancy increased by 0.244 percentage points before rounding. Budgeting new processing solely from spare LUTs would overstate the headroom. The two revisions also differ in placement options.

The revised MAP includes 972 PhysDesignRules 367 diagnostics and 187 PhysDesignRules 2452 diagnostics. Review the unloaded destinations and incomplete I/O constraints before selecting hardware. Only the routed timing report can evaluate whether these changes meet the clocks. MAP does not qualify any rate.

Recreate the JSON from a completed build with `python3 audit/map_review.py build/system-run build/source-manifest build/source-snapshot build/map-T.json` from `fpga/`. Supply the archived RTL, constraints and script versions used by ISE. The report records source hashes and the digest of the original MAP report.

## Completed route on revision T

ISE 14.7 routed every connection in 9 h 57 min 34 s on the original one-CPU VM. The completed run used the saved placement and constraints. Core timing failed. [Routed timing and source hashes](../reports/audit/timing-T.json) · [Run reproduction](../audit/README.md#restart-after-map).

| Core timing at the 8 ns target | Original integrated route | Revision T |
| --- | ---: | ---: |
| Worst setup slack | −3.517 ns | −5.741 ns |
| Total negative setup slack | −79,451.159 ns | −114,311.628 ns |
| Failing setup endpoints | 62,904 | 62,299 |
| Worst hold slack | 0.000 ns | −0.214 ns |
| Failing hold endpoints | 0 | 15 |
| Minimum reported core period | 11.517 ns | 13.741 ns |
| Additional hold findings outside the stated PERIOD groups | 260 | 238 |

The core's 13.741 ns minimum setup period corresponds to about 72.775 MHz for this placement. TRCE's overall 68.606 MHz figure comes from the 14.576 ns minimum on the USB serial clock group, which has a 20 ns constraint. The converter clock group also meets its 20 ns constraint. Hold failures and open I/O timing prevent qualification of an operating frequency. [Clock details](../reports/audit/timing-T.json).

The endpoint scan finds more routing delay than logic delay on every reported failing core setup path. The worst path from the LINK map lease to the Ethernet frame register uses 11.972 ns of routing and 1.479 ns of logic. The map-change comparison alone drives 286 loads with 7.422 ns of net delay on that path. Packet construction and transmission together account for about 36% of total negative setup slack. High fan-out sample dispatch and LINK history control are the next large contributors. [All failing endpoints by destination](../reports/audit/route-endpoints-T.json).

The next timing experiment can register stable map-change and service decisions nearer their consumers, then localize dispatch signals at the LINK history banks. Withdrawal must still clear queued playback and LINK validity before the next relevant launch. Recheck the 616-clock audio schedule, startup and lease recovery with every boundary change. Retain the 8 ns target for the next implementation comparison.

## Where the original route missed setup

[Endpoint counts and worst paths](../reports/audit/baseline-endpoints.json) · [Primary timing report](../reports/audit/baseline-timing.json) · [Reader](../audit/endpoints.py)

A second TRCE analysis on the original routed design exported one worst setup path per failing endpoint. The 125 MHz core has 7,270,112 failing paths and **62,904 distinct failing endpoints** among 421,076 analyzed. At the reported picosecond precision the sum of worst negative endpoint slacks is **−79,451.159 ns**. The two serial PERIOD groups have zero setup TNS. The sum excludes unconstrained paths. The primary report's TNS field remains null because its bounded text alone cannot establish this result.

| Destination hierarchy | Failing endpoints | Setup TNS (ns) |
| --- | ---: | ---: |
| Group and LINK | 35,756 | −36,511.889 |
| NETWORK | 14,131 | −28,746.613 |
| Mixer | 12,251 | −13,204.607 |
| USB bridge | 661 | −952.774 |
| Top-level state | 76 | −24.877 |
| Converter bridge | 29 | −10.399 |

The reader checks the distinct destination name and site together because multiple logic functions can use the same site input. It matches the primary endpoint counts and worst slack before summing integer picoseconds. The result independently matches the magnitude of the original setup score in ps. Summing every failing path would count a shared destination multiple times. Do not add the separate hold score to setup TNS.

For 62,903 of 62,904 worst paths, route delay exceeded logic delay. Three launch names dominate. `join_group_1` feeds the worst path at 26,781 failing endpoints, `group/lease/active_7` at 13,244 and `group/map/units_0` at 5,117. These are timing-path counts, not direct fanout. The worst LINK path takes 9.598 ns in routing and 1.807 ns in logic. NETWORK queue, transmitter and packet construction paths from group mode have 9.350, 9.792 and 9.795 ns routing on their respective worst examples. A faster multiplier alone cannot close this placement.

Compare the revised build under the same clocks. If distribution remains dominant, register qualification once near each consumer, contain reset trees and stage high-width data validity. Validate simultaneous loss of authority, queue flush, LINK epoch, capture timing and grant handover before adding even one cycle to a control path. Retest with assertions and a fresh physical implementation. Keep emergency mute independent of any added delay. Static configuration does not justify a false path.

With ISE 14.7 enabled, run `trce -e 1 -n 120000 -nodatasheet routed.ncd design.pcf -o failures.twr` in a scratch copy of the original route. Preserve the companion `failures.twx` XML. From `fpga/` run `python3 audit/endpoints.py build/original/failures.twx reports/audit/baseline-timing.json build/endpoints.json` using Python 3.11+. Gzip input is supported. The original XML was complete and independently hashed at source and after transfer. The optional process was stopped during subsequent formatting of the redundant text file to release the VM for the revised MAP. No results use that partial text. The primary implementation and its separate bounded TRCE report completed normally with timing errors.
