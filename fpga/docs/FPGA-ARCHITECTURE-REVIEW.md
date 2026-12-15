# BETTY FPGA architecture review

**15 December 2026 · Decision proposed for review** · [Clock and memory budgets](FPGA-CLOCK-MEMORY-REVIEW.md) · [Interface contracts](FPGA-BOUNDARY-REVIEW.md) · [Validation dashboard](FPGA-VALIDATION-REPORT.md) · [Reproduce](../audit/README.md#architecture-review-on-y)

**Keep the single FPGA and all eight EQ bands as the comparison baseline.** First measure unchanged revision Y at 125 MHz. If the control paths still dominate, compare a design in which NETWORK and LINK each hold small local authorization registers. Require identical samples, packet order and loss behavior before judging speed. Investigate a separate DSP clock only if measured paths and a full transfer schedule justify it.

No board or clock source has been approved. This review ends before implementation. Physical adapters, controller integration and one group Main remain open.

## 1. What we have verified

### A show on revision Y

A clean snapshot of `0175849` passed 75 Python tests. The [Icarus replay](../reports/audit/regression-recheck-Y.json) matched all 131 hashed inputs, 34 benches and 11 timing or queue traces of the [Y reference](../reports/audit/regression-Y.json). The following observations come from digital tests.

| Operator question | Observed result | Limit |
| --- | --- | --- |
| Can I edit eight EQ bands independently? | Twelve mono strips, 3,456 checked samples, twelve live edits, three rates and 199 clocks per strip in parallel. | No analog response or full-board timing measurement. |
| Can the PC move along a six-box chain? | [Y full-line replay](../reports/audit/full-line-Y.json) passed 2,808 checks with Verilator across PC boxes 1, 3 and 6 at three rates. Icarus independently passed 312 checks on box 3 at 192 kHz. | Separate fixed placements, common simulated clocks and no physical adapters. Dynamic grants have a separate bench. |
| Can the controller restore a patch? | Icarus and Verilator each passed all 24,576 mask and profile combinations in the [cold-boot fixture](../audit/boot_profile.v). Six cold 8-in / 4-out cases passed. | FPGA reset alone sets 6-in / 6-out. The MCU must write the profile before the first tick. No flash or analog switching was exercised. |
| Can we mix locally and record dry? | Earlier [dry recording](../reports/audit/live-recording-W.json) and [DAW send](../reports/audit/daw-sends-W.json) tests exercise specific routes. Y passed the integrated mixer, local USB and NETWORK benches. | The earlier dedicated tests retain their original revision labels. USB enumeration and DAW round trip remain open. |
| Can every box stay synchronized? | Both simulators repeated [72 drift cases](../reports/audit/clocks.json). The existing controller lost lock in 8 of 24 continuous-feedback trials and all 24 sparse-feedback trials. | The successful 24-case external pre-lock model assumes an ideal actuator. Hardware clock discipline remains unresolved. |
| Is there a single Main L/R? | [A separate fixed-owner study](../reports/audit/pa-system-W.json) demonstrated one PA pair in two six-box layouts. | The normal Y top still mixes Main per unit. Keep the group feature experimental. |

The X and Y six-box reports differ only in the hash of `map_lease.v`. This comparison covers the recorded traces. A short test cannot establish endurance or every failure mode.

### Which design was actually routed?

The [review extractor](../audit/architecture_review.py) checked each recorded input against its Git blob, the MAP digest against the timing summary and the two decompressed endpoint archives against their recorded SHA-256 hashes. [Machine-readable comparison](../reports/audit/route-endpoints-review.json).

| Revision | Change or measurement | Evidence available |
| --- | --- | --- |
| Original · `a8a760f` | Integrated baseline. 32 MAP inputs. | [Routed](../reports/audit/baseline-timing.json). Failed setup. |
| T · `8461e05` | LINK history, control and memory changes. 33 MAP inputs. | [Routed](../reports/audit/timing-T.json). Failed setup and hold. |
| U · `580d2b4` | Complete branch reports before idle USB fallback. | [Startup](../reports/audit/idle-scan-U.txt) |
| V · `2a7e5d3` | Suppress pre-grant converter samples after reconnection. | [USB handoff](../reports/audit/usb-handoff-V.json) |
| W · `5fafad5` | Inhibit new audio on an invalid FLEX state. | [Fault containment](../reports/audit/flex-containment-W.json) |
| X · `51d2077` | Reject NETWORK playback that spans a loss of permission. | [Receiver check](../reports/audit/network-grant-proof-X.json) |
| Y · `0175849` | Reserve zero and restart map numbering under a new epoch. | [Rollover check](../reports/audit/map-limit-Y.json) |

U through Y have simulation and independent synthesis evidence. None of those revisions has a routed result in this comparison. The separate pre-review scratch experiment changed only LINK clearing and Ethernet TX loading relative to Y. Its logged 34-bench pass and generic mapping are exploratory. Its deliberately broken serializer produced the expected counterexamples. The experiment is outside the published Y design and carries no timing credit.

### Why shrinking the logic did not settle timing

| ISE measure | Original | T |
| --- | ---: | ---: |
| LUTs after MAP | 84,404 | 79,184 |
| Occupied slices | 25,272 | 25,354 |
| Unique control sets | 878 | 1,470 |
| Core setup endpoints failing | 62,904 | 62,299 |
| Worst setup slack | −3.517 ns | −5.741 ns |
| Total negative setup slack | −79,451.159 ns | −114,311.628 ns |
| Hold failures inside the core | 0 | 15 |

T removed 5,220 mapped LUTs while adding 82 occupied slices and 592 control sets. Placement settings and source changed together. Neither the change in control sets nor any individual edit can be assigned the entire timing regression. [MAP and route comparison](FPGA-RESOURCE-BUDGET.md#completed-route-on-revision-t).

### From a LINK change to the Ethernet transmitter

**Routed T** · The worst setup path spends 11.972 ns in wires and 1.479 ns in logic. Clock effects bring the required period to 13.741 ns against 8 ns available.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Active LINK map"] --> B["Compare with previous map"]
    B --> C["Gateway permission"]
    C --> D["Transmit decision"]
    D --> E["Ethernet frame register"]
```

Grouping one worst setup path per failing endpoint gives the following breakdown for T. Total negative slack is the sum of misses at these endpoints. It does not represent elapsed audio delay.

| Launch signal family | Failing endpoints | Share of negative setup slack |
| --- | ---: | ---: |
| Active map bits | 15,390 | 46.89% |
| Elected ID bits | 10,620 | 15.08% |
| Slot ID bits | 10,857 | 11.46% |
| Dispatch pulse `delay_2` | 1,635 | 2.55% |
| All remaining origins | 23,797 | 24.02% |

The first four account for 38,502 endpoints and 75.98% of the shortfall. The baseline instead had 46.58% from `join_group_1` alone. Placement changes can move the dominant origin. In a second grouping by longest individual wire, the map-change comparison accounts for 11,331 endpoints and 40.53% on T. This overlaps the first table. Adding the percentages would count paths twice.

Even outside those four origins, a receive-position path to the NETWORK frame register misses by 5.250 ns. The worst core hold miss is 0.214 ns on a transmit sample to LINK history. The [238 additional findings outside the period groups](../reports/audit/timing-T.json) need their own crossing review. A slower clock cannot establish hold safety or verify the asynchronous paths.

## 2. What to borrow from other designs

| Reference | Useful design choice | BETTY evaluation |
| --- | --- | --- |
| [Brockbyte FPGA mixer](https://github.com/brockbyte/fpga-audio-mixer) | 125 MHz network side, 50 MHz mixing and control, asynchronous queues and a separate output clock. The documented stream runs at 48 kHz. | Adopt explicit boundaries as a design principle. At 50 MHz our 616-cycle peak would miss 96 and 192 kHz. The other project's rates cannot establish BETTY capacity. |
| [LiteEth MAC](../../third_party/liteeth/liteeth/mac/core.py) · [upstream](https://github.com/enjoy-digital/liteeth/blob/2530a2e31fcf79269d2abed1b3888d3ab5413b3a/liteeth/mac/core.py) | Separate width conversion, clock crossings, packet FIFO, CRC and gap stages. | Test a staged transmitter for front NETWORK. A whole extra packet of buffering breaks the current rear LINK budget. Verify which stage owns the CRC and gap before joining two interfaces. |
| [Verilog Ethernet UDP checksum](https://github.com/alexforencich/verilog-ethernet/blob/master/rtl/udp_checksum_gen.v) and [1G MAC](https://github.com/alexforencich/verilog-ethernet/blob/master/rtl/eth_mac_1g_fifo.v) | Separate header and payload storage and independently buffered RX and TX streams. | Evaluate a bank descriptor containing epoch, tag, length and validity. Check invalidation during a grant change. Preserve the current audio priority and end-of-frame checks. |
| [AMD UG949](https://docs.amd.com/r/2024.1-English/ug949-vivado-design-methodology/Replicate-High-Fanout-Net-Drivers) | Replicate selected controls by hierarchy where they actually drive timed loads. | Inspect placement and the number of control sets. Keep first-stage synchronizers intact. A design-wide fanout cap could add unnecessary replicas. |

The [vendored sources](../../third_party/README.md) stay outside the build. No third-party module was imported. USB3-PIPE addresses a separate future device question. The current local USB controller contract is sufficient for this comparison.

## 3. Clocks and signal timing

[Compare 125, 122.88, 100 and 62.5 MHz](FPGA-CLOCK-MEMORY-REVIEW.md#cycles-available-to-the-audio-engine). Keep the 125 MHz core, separate serial bridges and current 48, 96 and 192 kHz test profiles as the control case. Verify 48 and 96 kHz first on hardware. Keep 192 kHz as a stress and qualification target. No operating rate has passed board validation.

## 4. Buffers and bandwidth

[Compare the proposed memory schedule](FPGA-CLOCK-MEMORY-REVIEW.md#front-network-memory-schedule). At 192 kHz the mixer has 35 nominal cycles left. The NETWORK transmitter has only nine nominal cycles after a maximum admitted management frame. The rear LINK permits 134 extra byte clocks under the earlier shared-delay experiment. These are three different limits. A packet FIFO appropriate for a PC can consume the entire LINK allowance.

## 5. Authority at each boundary

[Review the six transfer contracts](FPGA-BOUNDARY-REVIEW.md#six-interfaces-to-preserve) before introducing a pipeline stage. For each handoff, name which unit is eligible, which sample owns the data, which edge makes it visible and how withdrawal invalidates queued work. Preserve independent monitoring, dry recording, the operator's 8/4 default and one logical Main.

## 6. Choose the next comparison

| Option | Timing and resource implications | Effect on the operator | Recommendation |
| --- | --- | --- | --- |
| A · Unchanged Y on the same Artix-7 | Establishes the current physical baseline. Yosys counted 92,824 LUTs, 90,382 flip-flops and 264 DSPs. Actual packing is unknown. | Preserves the verified behavior and known limitations. | Measure first. |
| B · Same clock with local grant and dispatch decisions | May shorten the dominant paths. Local registers can add control sets. A speculative load can increase switching. | Preserve every currently visible packet, mute and withdrawal edge. | First proposed RTL comparison if Y confirms the bottleneck. |
| C · B plus banked front NETWORK | Trades wide shifts for memory ports, output registers and pointer bookkeeping. Test TX and RX separately. | Preserve timestamps and latency. A new cutoff could reject a formerly valid DAW packet. | Evaluate if NETWORK remains dominant. |
| D · Separate processing and transport clocks | Adds synchronization, buffers, timestamp tracking and reset sequencing. At 122.88 MHz only 24 DSP cycles remain at 192 kHz. | A missed crossing could repeat or lose a sample or lengthen monitoring delay. | Require a measured reason and a bounded crossing schedule. |
| E · Second FPGA or different part | Adds chip interfaces, clocks, power, board area, startup coordination and cost. Measured resource demand is still incomplete. | Additional boot and fault modes must be observable and recoverable. | Revisit if physical results rule out A–D with all required features. |

### Stop and review before implementation

1. **Reproduce the control case.** With approval, freeze the Y source list, part, clock constraints, options and tool version. A same-tool comparison against T is valuable. For a Windows Vivado move, first measure unchanged Y in Vivado, then use the same Vivado flow for each candidate. Compare setup, hold, failed endpoints, occupied slices, control sets, fanout, clock crossings and unconstrained coverage.
2. **Change one boundary per trial.** Separate the map comparison, election distribution, LINK launch, TX loading and RX storage. Check equivalent outputs and deliberate failing variants. Require no unauthorized sample, no new underrun, unchanged dry capture, correct recovery and the same accepted frame ordering. A local improvement that moves the dominant failure elsewhere needs another review.
3. **Integrate only an accepted candidate.** Replay the 34 benches, six boxes, handoffs, rollover, drift, startup, malformed packets, grant interruption and live scene edits. Extend to all leader, PC and PA arrangements. Check the maximum management size at every boundary. Document any new latency in samples and microseconds.
4. **Qualify physical timing separately.** Require nonnegative setup and hold slack for every required clock, zero failing endpoints, reviewed exceptions and coverage of all board interfaces. Add real PHY latency and drift tests, actual USB duplex service and a physical failover demonstration. Verify shared Main resources in the integrated design before selecting hardware.

For the [Vivado import study](../projects/vivado/README.md), AMD supports [Windows Tcl batch operation](https://docs.amd.com/r/2025.2-English/ug910-vivado-getting-started/Launching-the-Vivado-Tools-Using-a-Batch-Tcl-Script) and [XC7A200T in 2025.2 Standard](https://docs.amd.com/r/2025.2-English/ug973-vivado-release-notes-install-license/Supported-Devices). Review UCF intent against [AMD's XDC migration guide](https://docs.amd.com/api/khub/documents/MPtgBzXr5OlTJWipEkRdIA/content#page=25). The current constraint file covers three periods alone. Leave the ISE reference intact and isolate any future Tcl, XDC and implementation outputs.

**Follow-up** · The [native Vivado migration](../projects/vivado/README.md) measured unchanged Y through placement. Use those results as the control for optimization. The interrupted route produced no final timing result.
