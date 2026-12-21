# Memory and isolation

[Resource limits](FPGA-RESOURCE-BUDGET.md) · [Fabric](AUDIO-FABRIC.md) · [Hardware gates](HARDWARE-REQUIREMENTS.md)

## C1 external memory on MAIN

U6 is the [Infineon S27KS0642GABHI020](https://www.infineon.com/part/S27KS0642GABHI020), a 64 Mbit, 8 MiB volatile HyperRAM. The [Fabric sheet](../../hardware/studio/MAIN/Fabric_Detail.kicad_sch) connects it directly to U1 in bank 34. The physical pin map allocates 102 of 285 user positions including six configuration pads, leaving 183 held including E22. The [board contract](../contracts/physical-pins.csv) is separate from the earlier 187-port FPGA implementation study. No released bitstream uses U6. The dry mixer stays in on-chip memory.

| Function | FPGA balls in bit order | U6 balls in bit order | Proposed direction at U1 |
| --- | --- | --- | --- |
| RAM_DQ0…7 | T1, U1, U2, V2, W1, Y1, W2, Y2 | D3, D2, C4, D4, D5, E3, E2, E1 | Bidirectional DDR |
| RAM_RWDS | R3, T0 DQS_P | C3 | Read strobe, latency indication and write mask |
| RAM_CK | T3 | B2 | Forwarded clock |
| RAM_CS_N | U3 | A3 | Active-low transaction select |
| RAM_RESET_N | AA1 | A4 | Active-low reset |

Use 1.8 V on VCC, both VCCQ balls and bank 34. C589, C590 and C591 are 100 nF proposals for B4, D1 and E4. C592 adds 1 µF at B4. With single-ended CK, B1 (CK#) is tied to VSSQ. Leave A2, A5, B5, C2 and C5 open. See [Infineon pin definitions, note 2 and figure 34](https://www.mouser.com/datasheet/2/196/CYPR_S_A0011114918_1-3004828.pdf#page=44). R287/R288 pull CS# and RESET# high, and R289 pulls CK low. Check the FPGA configuration pulls and post-configuration unused-pin policy before fitting U6. The inactive state must keep CS# high, CK low and DQ/RWDS released. Leave U6 unpopulated in a prototype that cannot guarantee these conditions.

**Capacity example.** With 32-bit samples at 48 kHz, the raw maximum is 21.85 s for stereo or 3.64 s for 12 channels. Buffers, metadata and headroom reduce those times. Reserve the space for optional delays, effect history, capture windows or diagnostics. Contents disappear on power loss. The 64–256 MiB workloads later in this document remain sizing studies.

The [controller tests](../experiments/hyperram/check.ps1) exercise a word and aligned 64-byte and 128-byte transfers. See the [live delay budget](LIVE-SOUND.md#external-memory-under-load) for service time and fault cases. This is a prototype behind the future physical interface. U6 loses its contents at power-off. Use [separate update flash](../../docs/architecture/OFFLINE-UPDATES.md) for retained images.

**Controller work remaining.** Create a dedicated source-synchronous HyperBus interface. Check the proposed clock and strobe resources, I/O standard, bank and return placement before routing. Select an achievable clock from board flight times and I/O timing. The part speed grade is not a sign-off frequency. Constrain forwarded CK, bidirectional DQ and RWDS separately, including read capture centring, write setup/hold and output enable turnaround. Cross into the audio domain using bounded request and completion FIFOs. Verify reset, identification, latency changes, refresh, burst limits, masks, address walking and timeout recovery before enabling optional clients. No external stall may delay the dry path.

## First sizing exercise

Size BRAM by depth, ports and clock domains after calculating raw bytes. These examples use one 32-bit word per sample and provide lower bounds.

| Allocation | Example | Raw bytes |
| --- | --- | ---: |
| Tagged signal banks, samples only | 192 × 2 frames × 4 | 1,536 |
| Two dense routing gain tables | 192 × 32 × 2 × 4 | 49,152 |
| Six biquads per stream | 192 × 6 × (5 × 4 coefficient bytes + 2 × 8 state bytes) | 41,472 |
| 1 ms sample alignment at 96 kHz | 192 × 96 × 4 | 73,728 |
| 100 ms delay on 12 channels at 96 kHz | 12 × 9,600 × 4 | 460,800 |
| One second on 12 channels at 96 kHz | 12 × 96,000 × 4 | 4,608,000 |

The last example exceeds the entire device BRAM. Keep real-time states, short delays, routing, coefficients, dynamics, metering, control registers, packet FIFOs and alignment local. Still budget validity bits, shadow states, timestamps, history, meter snapshots, network burst depth and memory duplication. Measure post-map RAM use and read/write conflicts under the worst graph.

## Proposed simulation interface

For optional history, model a clocked request with `valid, ready, write, address, length, tag, data, last` and a return channel with `valid, ready, tag, data, last, error`. Hold payload stable until accepted. Define byte addresses and whole 32-bit words initially. Require ordering within a tag, bound outstanding requests per client and reject ranges outside that client's allocation. The model must vary service latency, refresh gaps, backpressure and faults. Verify reset cancellation and stale response rejection by generation.

Use a deadline-aware arbiter with bounded bursts. Late data invalidates the wet return. Preserve an aligned dry path. Long delay, echo, reverb, extended FIR, adaptive filters, FFT history and large host buffers must justify bandwidth and capacity independently. Read plus write of 12 delay lines alone uses 9.216 MB/s at 96 kHz before overhead. The earlier 256 MB DDR3 comparison is separate from the C1 8 MiB HyperRAM candidate. The physical controller remains open.

## Optional storage experiment

The mandatory digital mix requires **zero external history bytes**. The [behavioral adapter](../audit/history.py) detaches storage-dependent work from the local path. It accepts 1–16 words per atomic burst, with a byte address, client, generation, request ID and absolute completion deadline. An absent payload requests a read. A write supplies the complete tuple of words. A producer retains the transaction while admission is refused. The return stays stable until accepted. The model uses two tags per client, earliest deadline first and rotating priority on ties. Wait for a write response before submitting a dependent read. Reset cancels pending work and changes generation.

[Results](../reports/audit/history.json) cover four concurrent clients over 1,024 frame intervals of 651 clocks. Service costs 6–26 setup clocks plus one per word, subject to 30 refresh slots per 975 clocks, other busy periods and output stalls. The mix of 1, 4, 8 and 16-word transfers completed in 353–464 clocks per interval. The model accepted 8,192 writes and 8,192 reads and held replies for 1,811 cycles. It rejected malformed allocations, duplicate IDs, unavailable storage and stale generations. Simulated timeouts and read errors returned the dry path. The ASIC or FPGA adapter still needs a real beat protocol, buffers, calibration, ordering guarantees and bounded isolation. A stalled resource has unbounded physical latency. The dry return has a finite deadline regardless of the stall.

## History capacity

Raw bytes count one 32-bit word per stored sample. For each workload the right column gives the smallest of 64, 128 and 256 MiB with at least 20% of capacity left. See the [model and individual reads and writes](../audit/history_test.py). The examples describe one box.

| Workload | 48 kHz bytes | 96 kHz bytes | 192 kHz bytes | MiB at the three rates |
| --- | ---: | ---: | ---: | --- |
| Live routing and mandatory DSP | 0 | 0 | 0 | 0 / 0 / 0 |
| Time effects | 5,936,640 | 11,873,280 | 23,746,560 | 64 / 64 / 64 |
| Time effects plus a 30 s stereo loop | 17,456,640 | 34,913,280 | 69,826,560 | 64 / 64 / 128 |
| Both plus 5 s of twelve-channel history | 28,976,640 | 57,953,280 | 115,906,560 | 64 / 128 / 256 |

Time effects include a second on each of twelve inputs and fourteen outputs, two seconds of stereo echo, eight 100 ms reverb lines, stereo 50 ms chorus and 10 ms flanging. At 192 kHz the largest bundle transfers 76.8 MB/s, 6.74% of the modeled sequential budget or 20.21% of the scattered budget. These use hypothetical x16 at 800 MT/s, 5% maintenance loss and 75% or 25% useful transfer efficiency. The [per-effect estimates](../reports/audit/history.json) count streamed FFT traffic separately and assume cached FIR and adaptive taps. Re-reading every long echo-canceller tap per sample would exceed this budget. Use partitions and measure access traces before admitting that workload. Audio bandwidth, compute time, allocator overhead and worst-case completion require separate checks.

## ISE memory controller boundary

The installed ISE 14.7 Core Generator contains MIG 7 Series versions 1.7, 1.8, 1.9 and 2.0. The [v2.0 catalog check](../reports/audit/mig-catalog.json) verifies the XC7A200T FBG484 package entries and two 128M × 16 component examples at 1.5 and 1.35 V. Catalog data-width choices run in increments of 8 from 8 to 144. These are library menus across possible designs. Limit the current study to one x16, one rank. The example capacity is 2 Gbit or 256 MiB. Smaller densities need their own compatibility check.

- [AMD DS181 table 16](https://docs.amd.com/api/khub/documents/iAkxxTOk96ANLJqYf2hgrQ/content#page=15) limits the standard −2 grade to 800 Mb/s per data line for 4:1 DDR3 and DDR3L, and 700 Mb/s for 2:1. At 800 MT/s, CK is 400 MHz. The 4:1 application interface would operate at 100 MHz with 128 data bits. Keep a separate request crossing from the 125 MHz mixer. Check the actual generated ratio.
- [UG586 v2.0](https://docs.amd.com/api/khub/documents/sKvGp2ja~vkGVCzeiSqtSA/content#page=198) describes the system clock and delay reference. Reserve a supported system clock in the memory column and a 200 MHz delay reference. Reuse of one source is conditional on the generator accepting it. Wait for calibration completion and a synchronized reset release before accepting requests. Fault or timeout disables optional wet returns.
- [DDR3 bank rules](https://docs.amd.com/r/en-US/ug586_7Series_MIS/Bank-and-Pin-Selection-Guides-for-DDR3-Designs) require DQS pairs in distinct data byte groups. Keep address and control out of those groups and place CK on an allowed differential pair. The 16-bit interface needs two data groups. Plan a separate adjacent address/control bank pending exact generator validation.
- [UG471](https://docs.amd.com/api/khub/documents/IbGcnPFe6eF19RHma_Y~IA/content#page=75) describes SSTL15 and SSTL135. Budget VCCO and DRAM core/I/O rails of 1.5 V or 1.35 V, with half-rail reference of 0.75 V or 0.675 V respectively. Validate termination supply, ODT, drive, HR-bank external termination, reference filtering, return paths and impedance against the generated interface and chosen topology. Do not infer HP-bank DCI support from generic component metadata.

The archived guide and newer bank rules support the screening exercise. No MIG core has been generated, calibrated or timed. Before choosing parts, run the exact legacy generator with the proposed density, clock, bank combination and signaling standard. Review its example simulation, calibration behavior, generated constraints, power and layout requirements. No final pin allocation is included.
