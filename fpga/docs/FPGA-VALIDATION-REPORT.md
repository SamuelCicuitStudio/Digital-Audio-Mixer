# FPGA development status and validation

**14 December 2026 · S030** · [Reproduce](../README.md) · [Test plan](FPGA-TEST-PLAN.md)

## Phase 9 · S030

[Board requirements and package checks](PHASE-9-RESULTS.md). [Calculated I/O and interface budgets](../reports/audit/board.json) agree with the [ISE package inventory](../reports/audit/mig-catalog.json) at the capacity level. Board placement, power, physical timing and approval remain open.

## Phase 8 · S029

[Shared effects feasibility](PHASE-8-RESULTS.md). [Three-rate experiments](../reports/audio_quality/S029.json) include an alignment failure in the echo canceller and explicit workload rejections. The [arithmetic trial](../reports/implementation/S029-dot.json) is isolated. Refer to [Phase 7](PHASE-7-RESULTS.md) for the live mixer.

## Phase 7 · S028

[Integrated mixer and timing review](PHASE-7-RESULTS.md). [Full regression](../reports/audit/regression-T.json), [six units](../reports/audit/full-line-T.json) and [independent cost comparison](../reports/audit/changes-T.json) cover the revised design. [The original route](../reports/audit/baseline-timing.json) failed timing. Qualification is open.

## Phase 6 · S027

[Computer Ethernet audio](PHASE-6-RESULTS.md). [Loss and contention](../reports/implementation/S027.json) and [72-channel duplex](../reports/implementation/S027-duplex.json) passed in both simulators. The host ran 768 UDP loopback datagrams. Physical networking and the soundcard driver are open.

## Phase 5 · S026

[BETTY-Link and synchronization](PHASE-5-RESULTS.md). [Codec](../reports/implementation/S026.json), [chain](../reports/implementation/S026-chain.json) and [management](../reports/implementation/S026-lease.json) evidence covers 24,696 aligned slot checks, resets, skew, loss and epoch changes. Cable timing, electrical design and physical clock discipline remain unverified.

## Phase 4 · S025

[Serial audio and clock crossings](PHASE-4-RESULTS.md). [Serial](../reports/implementation/S025.json), [FIFO](../reports/implementation/S025-fifo.json) and [external USB peer](../reports/implementation/S025-usb.json) checks passed in both simulators. CDC placement, converter timing and USB operation on hardware remain untested.

## Phase 3 · S024

[Programmable audio fabric](PHASE-3-RESULTS.md). [S024](../reports/implementation/S024.json) and [the live test](../reports/implementation/S024-live.json) cover 4,096 masks and 57,920 bus results in ISim and Icarus. This phase measures clock counts in simulation. The routing hardware still needs integrated timing validation.

## Phase 2 · S023

[Stereo channel strip](PHASE-2-RESULTS.md). ISim and Icarus matched 4,167 stereo transactions and 70 live frames. ISE routed the strip with 0.099 ns setup and 0.010 ns hold margin. [Implementation and numerical evidence](../reports/implementation/S023.json) · [Live switching](../reports/implementation/S023-live.json). No board or physical audio measurements.

## Phase 1 · S022

The [DSP foundations report](PHASE-1-RESULTS.md) covers the combined test circuit, filter precision and implementation limits. Nine Python tests and nine Verilog benches passed. Both ISim and Icarus checked the same deterministic stimuli.

## Phase 1 evidence at S022

| Category | Evidence or limit |
| --- | --- |
| Confirmed | [ADR-003](../../docs/decisions/ADR-003.md) selects one Artix-7 XC7A200T-2FBG484I per box. The existing fixed Main, local USB, proposed PD and wired monitoring decisions stand. |
| Proposed | 192 internal stream IDs, hybrid scheduling, production precision, clock architecture, packet formats, resource and delay allocations |
| Implemented | Test counter, convergent rounding and saturation, signed gain, ramp, aligned digital bypass, 48/64-bit saturating MAC, FIR, biquad, tagged peak and RMS metering and self-checking benches |
| Simulated | Nine benches passed in both simulators at the tested parameters. See the [precision study](../reports/audio_quality/S022.json). |
| Synthesized and routed | All three tops completed XST, NGDBuild, MAP and PAR. No unrouted signals. |
| Timing validated | TRCE met the 8 ns internal clock constraint for all three tops. No external I/O or board timing qualification. |
| Hardware tested | None. No final pin map, bitstream, measured audio, clock quality, cable length or thermal result. |
| Open | Production accumulator limits, cascades, dynamics, full strip and fabric, serial I/O, LINK, synchronization, network, USB exchange, hardware and supported workloads |

## Phase 0 evidence · S021

[Original machine-readable summary](../reports/implementation/S021.json). The following results apply to the first two probes. See [S022](PHASE-1-RESULTS.md) for the new combined lane.

### Environment and reproduction

PartGen in ISE 14.7 P.20131013 lin64 reported XC7A200T with FBG484 and speed grade -2. Both XST and the routed design report identified `xc7a200t-2-fbg484`. The industrial suffix remains in the order code. See the [AMD source check](FPGA-RESOURCE-BUDGET.md).

An isolated test copy could synthesize, but MAP rejected the different licensed host identity. The final run used the original licensed ISE VM, the full ISim simulator, and [regress.sh](../scripts/regress.sh). All three benches also passed in ISim Lite during setup. Independent simulation used Icarus Verilog 12.0 in Verilog-2001 mode. The Python host used Python 3.11.9, NumPy 2.4.4 and SciPy 1.17.1.

| Check | Observed |
| --- | --- |
| Counter | 70,000 clock edges, reset, hold and wrap passed |
| Quantization | All 4,096 reduced-width inputs passed. This is a rounding test. FLEX masks are still pending. |
| Signed gain, ramp and MAC | 10,618 transactions, 8,321 independent float gain comparisons, 1,205 intentional gain clips and 44 intentional MAC clips. No mismatches. |
| Python | Four regression tests passed. The budget script evaluated three clocks at three sample rates. |

As a negative control, changing the expected MAC clip bit in a temporary vector copy made Icarus report the intended mismatch on row 2. The original vectors remained unchanged.

### Routed internal timing

The UCF specifies an 8 ns period (125 MHz) on `clk`. Both XST runs reported zero errors and zero warnings. The table uses mapped counts and routed TRCE timing.

| Top | LUTs | Registers | DSP48E1 | IOBs | Paths under period | Minimum period | Setup slack | Timing errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| betty_probe | 16 | 16 | 0 | 19 | 136 | 1.963 ns | +6.037 ns | 0 |
| betty_dsp_probe | 207 | 120 | 2 | 158 | 287,309 | 7.294 ns | +0.706 ns | 0 |

Both use one BUFG and no BRAM, MMCM or PLL. The DSP critical path runs from the gain multiplier through quantization to output bit 4. The reported 7.294 ns exceeds a 150 MHz period of about 6.667 ns. Trial another pipeline stage and retest before considering that clock. No separate 100 or 150 MHz implementation was run.

MAP produced 21 warnings for the counter and 160 for the DSP top. The tool reported its update subscription and the missing board LOC and IOSTANDARD constraints. External paths remain unconstrained. The 158 DSP test IOBs expose parallel internal values for this experiment. They do not define a product pin budget. No output of the automatic pin placer is approved for fabrication.

**Phase 0 completed for these probes.** Phase 1 added the combined design. The [phase gates](FPGA-DEVELOPMENT-ROADMAP.md) keep later work separate.

## Six-box integrated run

[Verilator and Icarus](../reports/audit/full-line.json) exercised six complete systems on ideal synchronous digital links. In each of nine scenarios the timing leader stayed at position 2. The PC was at 0, 2 or 5 at each of 48, 96 and 192 kHz. Each run used 76 frames with 52 checked on all six units. All 2,808 unit-frame checks passed. Icarus repeated the 312 checks at 192 kHz with the PC on 2.

The [fixture](../audit/full_line.v) checks local and remote audio, USB ownership, selected capture bytes and network returns, both Main channels, the sixteen-sample polarity transition, meter completion, and diagnostics during management traffic and control writes. Each mixer executes twelve unity strips and an 86-term scene. The measured peak of 616 clocks leaves 1,988 / 686 / 35 clocks at the shortest respective periods if 125 MHz is achieved. The all-input endpoint has no local FLEX outputs. Distinct non-unity dynamics, physical clocks, long-duration impairments and external I/O timing require separate evidence. See [isolated audio measurements](../reports/audio_quality/README.md).

## Historical timing recheck

Re-reading the [ISE reports for the original isolated strip](../reports/audit/legacy-timing.json) confirms +0.099 ns setup and +0.010 ns hold on an 8 ns core constraint, 1,655,602 constrained paths, zero reported errors and 7.901 ns minimum period. The leading path from `controls/group_105` to parameter RAM takes 7.798 ns with six logic levels, 2.108 ns logic and 5.690 ns routing. Clock skew is −0.068 ns and uncertainty is 0.035 ns. A write-enable net on this path has 76 loads. The two largest individual net delays in that path are 1.883 and 1.344 ns. This suggests localizing configuration checks and registering the memory write enable if this path recurs in the integrated route.

TRCE also reports 12,659,168 unconstrained input paths, 74 output paths and 3,011 general unconstrained paths in this isolated harness. Those categories are reported independently. Its 126.566 MHz estimate cannot qualify the twelve mono strips, PHY endpoints, reset crossings or final I/O. See the [integrated MAP and independent comparison](FPGA-RESOURCE-BUDGET.md#integrated-placement-before-the-audit-repairs).
