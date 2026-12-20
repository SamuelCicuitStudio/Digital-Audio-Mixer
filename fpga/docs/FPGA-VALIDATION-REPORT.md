# FPGA development status and validation

**20 December 2026** · [Live C1 results and open physical checks](LIVE-C1.md) cover the 95-pad local mixer. The material below records the separate AE parallel experiment.

**18 December 2026 · Revision AE** · [Reproduce](../README.md) · [Test plan](FPGA-TEST-PLAN.md)

## Engineering dashboard

**Revision AE** · [Final phase evaluation](../reports/audit/vivado-AE-peer.json) · [Build status and next steps](../../docs/progress/FPGA-NEXT.md). All 187 pads are assigned in the prototype. Timing passed with a proposed 2.50 ± 0.10 ns parallel bus phase. The [remaining clock and reset reviews](../constraints/vivado/README.md#clock-crossing-assessment) are required before physical use.

**Revision AB passed routing and timing.** The [routed result](../projects/vivado/README.md#revision-ab-routed-result) covers 79,434 nets with zero errors, +0.087 ns setup and +0.020 ns hold at 125/50/50 MHz. The [34 benches](../reports/audit/regression-AB.json) and [six-board simulations](../reports/audit/full-line-AB.json) match AA. Clock crossings, pin assignments, electrical standards and external delays remain open.

**Revision AA routed successfully.** The [routed result](../projects/vivado/README.md#revision-aa-routed-result) has zero routing errors. Hold passed, but 33,176 setup and recovery checks failed. Worst setup slack is −2.430 ns. The [functional regression](../reports/audit/regression-AA.json) and [six-board runs](../reports/audit/full-line-AA.json) match Z. External timing and PCB assignments remain open.

**Revision Z** matched Y across [34 benches](../reports/audit/regression-Z.json) and [nine six-board scenarios plus an independent repeat](../reports/audit/full-line-Z.json). The [placement comparison](../projects/vivado/README.md#revision-z-placement) shows 8,260 fewer failing core setup endpoints. Worst core hold slack deteriorated by 0.051 ns. The [routing attempt](../projects/vivado/README.md#revision-z-routing-failure) ended with 3,482 nets in conflict. Routed timing remains unknown.

[Architecture review before new RTL](FPGA-ARCHITECTURE-REVIEW.md) links the two historical routes to their source revisions. The fresh [Y replay](../reports/audit/regression-recheck-Y.json) matched 34 benches and 11 traces. The [six-box repeat](../reports/audit/full-line-Y.json) matched X at three rates.

**Windows migration complete.** The [Vivado flow](../projects/vivado/README.md) placed the unchanged Y design. Estimated core setup slack was −1.520 ns. Routing reported congestion and did not produce a completed route. Physical timing, external delays, pin assignment and board qualification remain open.

**Hardware selection is on hold.** Revision T completed routing and failed its 125 MHz core constraint. Revision U changes USB ownership. Revision V holds back old recording samples after a grant. Revision W inhibits new audio on an invalid FLEX state. Revision X rejects NETWORK playback packets that span a permission change. Revision Y reserves zero for an inactive LINK map. U through Y have simulation and independent Yosys results. ISE implementation is pending for these revisions. The [routing retry](../audit/README.md#restart-after-map) reused the verified placement of T. Specifications and capacity calculations are provisional. [Acceptance gates](FPGA-DEVELOPMENT-ROADMAP.md) · [Concern register](FPGA-ENGINEERING-AUDIT.md) · [Machine-readable coverage](../reports/audit/dashboard.json)

| Measure | Observed result | Source and boundary |
| --- | --- | --- |
| FLEX fault on W | The guard held zero level for all 65 ticks after the state 7 injection. The simulated converter still shifted a partial old frame. | [Guard proof](../reports/audit/flex-proof-W.json) · [Fault tests](../reports/audit/flex-containment-W.json) · [Recovery limits](INTEGRATION-INTERFACE.md#if-a-flex-controller-state-is-corrupted). Independent physical mute required. |
| Group Main candidate on W | [Two six-box layouts](../reports/audit/pa-system-W.json) matched the reference at 48, 96 and 192 kHz. A fixed PA pair added 11,063 LUTs, 11,034 flip-flops, 32 DSPs and one RAMB18 in independent synthesis. | [Experimental profile](../experiments/main_pair/README.md#one-main-pair-with-a-fixed-pa-owner). The ordinary system top still mixes Main per box. No live reassignment or route result. |
| Six mixers on W | [Full-line replay](../reports/audit/full-line-W.json) matched [V](../reports/audit/full-line-V.json) in all nine Verilator cases. Icarus repeated the 192 kHz case with PC index 2. Both reported a 616-cycle peak there. | 2,808 Verilator and 312 Icarus checks. Simulated shared timing with no physical adapter. This test uses the existing per-box Main routing. |
| LINK map on Y | Replayed all 65,535 legal map numbers. Y rejects map zero at rollover and refuses activation under epoch zero. A fresh epoch accepts map 1. The [lease invariant](../reports/audit/map-limit-Y.json) passed induction. | [34 Icarus benches](../reports/audit/regression-Y.json) matched X. [Independent synthesis](../reports/audit/structure-Y.json) adds three LUTs. The controller still coordinates the restart across devices. |
| NETWORK playback on X | [Verilator and Icarus](../reports/audit/network-grant-X.json) played 2,214 interrupted packets on W and zero on X in 2,226 cases each. All 2,229 clean follow-ups passed on each revision. | [Receiver induction](../reports/audit/network-grant-proof-X.json) and [scope](FPGA-INTERFACES.md#network-playback-during-a-handoff). The supervisor must invalidate delayed traffic on a new lease. |
| Six mixers on X | [Verilator checked 2,808 unit frames](../reports/audit/full-line-X.json) across nine conditions. Icarus repeated 312 checks at 192 kHz with PC index 2. Both matched the previous 616-clock peak. | Simulated shared timing and per-box Main. Physical LINK, the PC adapter and routed timing remain open. |
| X regression | [34 Icarus benches](../reports/audit/regression-X.json) matched W, including all 11 trace records from four benches. The hashes of the receiver and its parent changed. The remaining 129 simulation inputs matched. | The dedicated interruption sweep above covers a case absent from this regression. Physical Ethernet timing and a PC driver remain untested. |
| Independent synthesis on X | 92,821 LUTs, 90,382 flip-flops, 264 DSPs, 16 RAMB18 and 24 RAMB36. The two edited modules used 16 additional LUTs and two additional flip-flops. | [Mapped costs](../reports/audit/structure-X.json) · [36 logical ports](../reports/audit/port-map-X.json) · [127 warnings](../reports/audit/quality-X.json) · [Mapping differences](FPGA-RESOURCE-BUDGET.md#usb-flex-and-network-changes-after-t). Timing remains open. |
| W regression and cost | [34 Icarus benches](../reports/audit/regression-W.json), [live capture](../reports/audit/live-recording-W.json) and [DAW sends](../reports/audit/daw-sends-W.json) matched V. Independent xc7 synthesis counted 97,902 LUTs, 90,380 flip-flops, 264 DSPs, 16 RAMB18 and 24 RAMB36. | [Hierarchy](../reports/audit/structure-W.json) · [Ports](../reports/audit/port-map-W.json) · [Warnings](../reports/audit/quality-W.json) · [Portability](../reports/audit/portability-W.json). Timing remains open. |
| USB capture on V | The first complete fresh recording frame followed each grant by four sample periods in the handoff fixture. Compared 1,548,288 serial recording bits across six boxes and 12 transfers of control. | [Handoffs](../reports/audit/usb-handoff-V.json) · [Phase and depth sweep](../reports/audit/usb-fresh-V.json) · [Assumptions](FPGA-INTERFACES.md#recording-after-a-new-grant). The host buffers are outside this test. |
| V regression and cost | [34 Icarus benches](../reports/audit/regression-V.json) and [full-line checks](../reports/audit/full-line-V.json) passed. [Dry recording](../reports/audit/live-recording-V.json) and [two AUX sends](../reports/audit/daw-sends-V.json) were repeated. | [Hierarchy](../reports/audit/structure-V.json) · [Ports](../reports/audit/port-map-V.json) · [Warnings](../reports/audit/quality-V.json) · [Portability](../reports/audit/portability-V.json). The independent xc7 synthesis estimate was 97,979 LUTs, 90,380 flip-flops and 264 DSPs. No physical timing result. |
| USB acquisition on U | 34 Icarus benches passed. All 90 single-PC placements, 20 idle lines and 280 damaged or missing report cases passed. No early USB word in the mixed stage. | [Bench report](../reports/audit/regression-U.json) · [Ownership](../reports/audit/idle-scan-U.txt) · [Full systems](../reports/audit/full-line-U.json) · [Stage](../reports/audit/main-stage-U.json). Trusted map and ideal clocks. [B32](FPGA-ENGINEERING-AUDIT.md#b32) excludes live graph changes. |
| U structure and compatibility | Yosys retained all 36 named ports, 187 bits, 35 elaborated module types and 206 instances. The same 128 lint warnings remain by category. | [U hierarchy](../reports/audit/structure-U.json) · [U connections](../reports/audit/port-map-U.json) · [Warning locations](../reports/audit/quality-U.json). The direct hierarchical xc7 estimate totals 97,667 LUTs and 90,371 flip-flops, up 94 and 3 from the [equivalent T estimate](../reports/audit/structure-T.json). Mapping also changed in untouched modules. These figures exclude pads, global clock buffers, placement and timing. |
| Implemented digital behavior | 24 named capabilities across contracts F01–F08. F09 history service is outside the live mixer. | [Inventory and test names](../reports/audit/dashboard.json). Each capability has a module, related tests and an explicit limit. This is a count of functions at specified boundaries, with **zero qualified hardware profiles**. |
| Integrated structure | 31 RTL sources, 35 distinct module types, 206 instances. Ten other types are outside the top. | [Elaborated hierarchy](../reports/audit/structure-T.json). The [technology audit](ASIC-MIGRATION-STRATEGY.md) reviews dependencies. |
| Test levels | 15 unit, 8 integration, 11 system benches. 34/34 passed in both Icarus and ISim 14.7 on the timing revision. All eleven saved traces agree. | [Paired results](../reports/implementation/S028T-regression.json) · [Earlier Icarus run](../reports/audit/regression-T.json) · [Source verification](../audit/README.md#timing-revision-t). Counts use the test directory of each matching bench. Compare the [original 29 benches](../reports/implementation/S028-regression.json) and [intermediate 34-bench dual run](../reports/implementation/S028I-regression.json) separately. |
| Independent arithmetic | Seven live rounding formats proved for binary inputs. 78 mono profiles, 405,441 PCM samples in the repeated Verilator test. | [SAT](../reports/audit/round-sat.json) · [Digital audio](../reports/audio_quality/numeric-T.json). This excludes analog characteristics, timing and other unproved arithmetic. |
| Serial frame queues | Induction on the eight-frame, 384-bit queue covers ordering, occupancy, backpressure and reset across independent clock edges. | [Solver results](../reports/audit/fifo-proof.json) · [Clock assumptions](CLOCK-ARCHITECTURE.md#queue-behavior-with-independent-clocks). Physical crossing timing remains open. |
| Functional coverage | 3/3 scheduled rates. All 4,096 direction masks in the isolated fabric exercise. 26 directed live changes and 4,097 alternating transactions in separate tests. | [Fabric](PHASE-3-RESULTS.md) · [Guard](../reports/audit/regression-T.json) · [Wrap, fault and 414 invalid controller inputs](../reports/audit/flex-proof-U.json). No exhaustive multi-unit scene, state, statement or toggle percentage. |
| Timing revision, synthesis | 96,564 LUTs, 75,523 registers, 252 DSP48E1, 107 RAMB36 and 29 RAMB18. 6.470 ns period estimate. | [XST](../reports/audit/synthesis-T.json) · [Inferred memories](../reports/audit/xst-comparison.json). No clock qualification from synthesis. |
| Timing revision, placement | 79,184 LUTs, 75,687 registers, 25,354 occupied slices (75.346%), 252 DSP48E1 and 121.5 RAMB36 equivalents. | [ISE MAP](../reports/audit/map-T.json) · [Comparison](FPGA-RESOURCE-BUDGET.md#map-comparison-of-the-two-integrated-revisions). The placement saved 5,220 LUTs and occupied 82 additional slices. |
| Original physical resource use | 84,404/134,600 LUTs (62.71%), 68,738/269,200 registers, 238/740 DSPs, 38.5/365 RAMB36 equivalents. Occupied slices 75.10%. | [ISE MAP](../reports/audit/baseline-map.json). Includes only the original prototype interfaces. Never compare this row directly to XST for a saving. |
| Revision T routed timing | All connections routed in 9 h 57 min 34 s. Core setup −5.741 ns and hold −0.214 ns. The 62,299 failing setup endpoints sum to −114,311.628 ns. | [PAR and TRCE](../reports/audit/timing-T.json) · [Endpoints](../reports/audit/route-endpoints-T.json). 15 core hold failures and 238 additional hold findings. The 13.741 ns core setup period is a tool estimate. |
| Original internal timing | 125 MHz core setup −3.517 ns, hold 0.000 ns, [setup TNS −79,451.159 ns](../reports/audit/baseline-endpoints.json). Converter and USB serial clock setup +2.419 / +4.594 ns, hold +0.038 / +0.020 ns. | [Routed PAR and TRCE](../reports/audit/baseline-timing.json). 62,904 failing core endpoints plus 260 unconstrained errors. External I/O timing unverified. |
| [Maximum processing clock](CLOCK-ARCHITECTURE.md#how-fast-can-betty-run) | **TBD**. Original placement suggests 86.828 MHz from 11.517 ns. Even the 100 MHz screen fails on that path. | [100 / 125 / 150 MHz screen](../reports/audit/baseline-timing.json) · [Clock and occupancy](../reports/audit/baseline-limits.json). No Fmax sweep or hardware validation. |
| Per-channel DSP | Twelve independent mono strips, eight parametric points per strip plus cuts. 199 core clocks per strip in parallel. | [Mono regression](../reports/audit/regression-T.json). The [older stereo timing](../reports/audit/legacy-timing.json) is historical only. |
| Main output study | A separate pair produced 768 checked stereo frames. A parallel observer on the full-system test added one sample of delay. | [Standalone pair](../reports/audit/main-pair.json) · [Parallel check](../reports/audit/main-pipeline.json). Original DAC untouched. [Two-way LINK trial](../reports/audit/main-line.json) checked 21 owner placements and 35 negative runs separately. Group master [B31](FPGA-ENGINEERING-AUDIT.md#b31) remains open. |
| [Six-box Main experiment](../experiments/main_pair/README.md#six-boxes-with-processed-audio-at-the-dac) | A separate generated top delivered 1,170 processed pairs across two layouts. Serial Main trails strip launch by eight frames. | [Verilator](../reports/audit/main-stage.json) decoded 129,600 DAC words. Fixed owner per reset. [U corrects T’s startup exposure](../experiments/main_pair/README.md#usb-during-startup). Live transitions still need supervisor inhibition. No integrated ISE result. |
| Experimental schedule | At eight bands, earlier capture reduced the simulated peak from 616 to 592 clocks. All 4,104 linked snapshots matched. Removing two bands alone kept the 616-clock peak. | [Isolated synthesis and simulation](EQ-SCHEDULE-STUDY.md). No change to revision T, no routed result for the experiment. |
| Fabric and deadlines | 180 source IDs, 14 destination rows, 86 weighted terms per pass. 432 clocks steady and 616 peak. At target clock the peak leaves 1,988 / 686 / 35 clocks. | [Steady traces](../reports/audit/latency-T.json) · [Stress traces](../reports/audit/full-line-T.json). The 192-ID fabric experiment is separate. |
| Distinct DSP and longer streaming | 49,248 wet sample and gain checks, 9,360 processed send checks. A separate repeat at 192 kHz delivered 49,008 unit-frame checks, 256 route uploads and 255 strip reloads. | [Different presets](../reports/audit/line-dsp-T.json) · [8,192 frames](../reports/audit/soak-T.json). The latter represents 42.67 ms of audio. |
| Local digital latency | Three sample periods after correcting serial slot offsets, 62.50 / 31.25 / 15.625 µs. | [Impulse data](../reports/audit/latency-T.json). [Analog path and host round trip](../../docs/architecture/LATENCY-BUDGET.md) remain unmeasured. |
| LINK | One sample per forwarding step. Five extra aligned samples in a six-box line. 134 extra byte clocks tolerated at the synchronous test boundary. | [Protocol](BETTY-LINK-PROTOCOL.md) · [Original sweep](../reports/audit/flight.json) · [Shared and independent delays on U](../reports/audit/transport-U.json). Cable and PHY latency TBD. |
| Maximum simulated line | Six integrated boxes. Across sizes 2–6, all 90 ordered leader and PC pairs at each of three rates, 270 scenarios and 14,040 complete packet comparisons. | [Position matrix](#every-leader-and-pc-position). Separate [line results](../reports/audit/full-line-T.json) include one 192 kHz Icarus repetition with 312 checks. |
| [USB loss in a live mix](FPGA-INTERFACES.md#losing-usb-during-a-live-mix) | Two single-box patches at 48 and 96 kHz. Local audio continued through 12 interruptions. V suppressed 168 early recording samples seen on U. | [236 intervals per simulator](../reports/audit/usb-resume-V.json) · [Before and after](../reports/audit/capture-delta-V.json). All tested DAC bits matched. Controller verification remains open under [B34](FPGA-ENGINEERING-AUDIT.md#b34). |
| [Live recording](FPGA-INTERFACES.md#recording-dry-tracks-during-a-live-mix) | With live EQ, compression, separate AUX sends and an output mute, 384 input samples per recording path stayed dry across 48 and 96 kHz. [Local monitoring](FPGA-INTERFACES.md#local-monitors-with-no-recording-computer) matched 49,152 DAC bits with host service absent or lost. | [U simulation](../reports/audit/live-recording-U.json) checked USB serial slots and NETWORK packets. [DAW latency](../../docs/architecture/LATENCY-BUDGET.md#playing-live-through-daw-effects) requires a physical round-trip test. |
| [One DAW return, two musicians](FPGA-INTERFACES.md#one-daw-return-in-two-monitor-mixes) | A USB 03 send at −12 dB stays in the singer’s mix while the drummer’s −24 dB send fades to off. Main, other AUXes and the dry capture stay independent. | [U simulation](../reports/audit/daw-sends-U.json) checked 24,576 bits per serial path in each engine at 48 and 96 kHz combined. No host or board test. |
| [Local stage patch](FPGA-INTERFACES.md#six-inputs-and-six-aux-outputs) | At 48 and 96 kHz, six raw recorded tracks, six different monitor mixes and a separate Main pair. Six USB returns in one scene. All eight local outputs continue through USB detach in another. | [Icarus and Verilator](../reports/audit/local-duplex-U.txt) checked 32 frames per patch and rate at the FPGA pins. Attachment is a logic input. Physical USB, driver latency and analog performance remain untested. |
| Computer paths | NETWORK carries 72 capture and 72 playback slots in the maximum packet test. USB is local, 12 positions per direction on the serving box. | [Duplex and handoff](../reports/audit/regression-T.json) · [USB endpoints](../reports/audit/usb.json). No host soundcard driver or physical USB test. |
| Standalone monitoring | All 360 capture packets matched for six stored block IDs and three rates. The corrected offline policy rejected 432 standalone NETWORK loops and accepted 432 controls without a return cable. | [Wire and policy evidence](../reports/audit/standalone.json) · [Connection example](AUDIO-FABRIC.md#capture-paths-after-leaving-a-chain). The controller must still declare all paths. |
| Scene verification | [Nine controller cases](../reports/audit/scene-authority-B37.json) reproduced on the earlier model and passed after correction. [Two simulators](../reports/audit/scene-ready-B37.json) checked 525 mixer frames each. All twelve missing-strip scenes were rejected and thirteen valid scenes accepted. | [Verifier boundary](AUDIO-FABRIC.md#verifying-a-processed-route). Controller decisions only. No physical mute proof. |
| Crossfade feedback | The [controller model](../reports/audit/scene-rings.json) rejected all 846 changes that could close a declared ring among 5,213 preset pairs. [Two simulators](../reports/audit/scene-loop-W.json) matched 576 sample pairs each. | [Forced switch](AUDIO-FABRIC.md#two-mixers-feeding-each-other) clipped even with both commands delivered. Digital returns only. Physical detection and controller enforcement remain open. |
| Group scene loss | All 64 delivery masks exercised in two engines. All 384 snapshots agree. In 62 cases the mixers ended on different scenes. | [Verilator and Icarus](AUDIO-FABRIC.md#coordinated-scene-changes). Software detects a split after the fade. Independent inhibition is outstanding. |
| Playout | 256 frames × 72 slots × 24 bits = 55,296 data bytes. Nominal span 5.333 / 2.667 / 1.333 ms. | [65,536-sample replay](../reports/audit/regression-T.json) · [Host pacing model](../reports/audit/host-model.json). Capacity is distinct from configured delay. |
| Metering | 50 taps, 64-sample windows, 250 scan clocks. | [Meter exercise](../reports/audit/meters.json). Snapshot polling can miss windows. |
| External memory and optional DSP | Zero external memory for the current mixer. Largest history model 115,906,560 bytes, 76.8 MB/s. Zero integrated optional effects. | [History study](../reports/audit/history.json) · [Phase 8](PHASE-8-RESULTS.md). Controller and wet-path deadlines open. |
| Remaining limits | Physical CDC constraints, sample discipline, output DSP, host drivers, analog interlocks, measured clocks, board and acoustics. | [Priorities](FPGA-CONCERNS-TRACKER.md) · [Hardware requirements](HARDWARE-REQUIREMENTS.md). |

Speeds, periods and margins in three-value lists use 48, 96 and 192 kHz in that order. [The index builder](../audit/dashboard.py) checks the 31 source digests against the hierarchy, proofs, both simulator reports, XST, six-box workloads and ordered role sweep. It checks scenario counts, paired traces, matching bench files and consistency between MAP, TRCE and the endpoint report. The [negative controls](../audit/dashboard_negative.py) deliberately alter eight fields in temporary copies and require each inconsistency to be rejected. Reproduce the [published T inventory](../reports/audit/dashboard.json) from `fpga/` with the exact source tree that produced its implementation results. Supply the archived T source tree after the design has moved to a newer revision.

```sh
mkdir -p build/source-T
git archive 8461e05 rtl simulation | tar -x -C build/source-T
python3 audit/dashboard.py build/dashboard.json --sources build/source-T
python3 audit/dashboard_negative.py --sources build/source-T
cmp build/dashboard.json reports/audit/dashboard.json
```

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

The [fixture](../audit/full_line.v) checks local and remote audio, USB ownership, selected capture bytes and network returns, both Main channels, the sixteen-sample polarity transition, meter completion, and diagnostics during management traffic and control writes. Each mixer executes twelve unity strips and an 86-term scene. The measured peak of 616 clocks leaves 1,988 / 686 / 35 clocks at the shortest respective periods if 125 MHz is achieved. The all-input endpoint has no local FLEX outputs. [A later run](#six-boxes-with-distinct-dsp-parameters) exercised non-unity dynamics. Physical clocks, long-duration impairments and external I/O timing still require separate evidence. See [isolated audio measurements](../reports/audio_quality/README.md).

## Historical timing recheck

Re-reading the [ISE reports for the original isolated strip](../reports/audit/legacy-timing.json) confirms +0.099 ns setup and +0.010 ns hold on an 8 ns core constraint, 1,655,602 constrained paths, zero reported errors and 7.901 ns minimum period. The leading path from `controls/group_105` to parameter RAM takes 7.798 ns with six logic levels, 2.108 ns logic and 5.690 ns routing. Clock skew is −0.068 ns and uncertainty is 0.035 ns. A write-enable net on this path has 76 loads. The two largest individual net delays in that path are 1.883 and 1.344 ns. This suggests localizing configuration checks and registering the memory write enable if this path recurs in the integrated route.

TRCE also reports 12,659,168 unconstrained input paths, 74 output paths and 3,011 general unconstrained paths in this isolated harness. Those categories are reported independently. Its 126.566 MHz estimate cannot qualify the twelve mono strips, PHY endpoints, reset crossings or final I/O. See the [integrated MAP and independent comparison](FPGA-RESOURCE-BUDGET.md#integrated-placement-before-the-audit-repairs).

## Six boxes with distinct DSP parameters

[Verilator trace summary](../reports/audit/line-dsp-T.json) · [Fixture generator and independent trace reader](../audit/line_dsp.py) · [Configuration definitions](../audit/lanes.py)

This repeat runs twelve different mono presets per rate in each box. The first five boxes have six inputs and six sends. The last has twelve inputs. Consequently 42 physical input positions carry stimulus and the other 30 strip positions receive zero. All 72 strips execute. Every rate uses the same three PC placements and 86-term routing load as the earlier line fixture, with processed sends, a route fade, a live parameter reload, simultaneous network traffic, local USB and meter updates. The 72 cancelling terms exercise arithmetic and memory traffic without summing 72 independent voices into one output.

Across 9 × 76 × 6 × 12 strip executions the Python integer model matched every sample and gain. Of 49,248 comparisons, 27,972 inputs were nonzero and 47,340 gains differed from unity. All 20,520 inactive lane checks passed. The test checked 9,360 additional FLEX values from processed local channels after warm-up. The maximum high-water reading remained 616 cycles in every case. This measures a scheduled workload, with specific source patterns. It does not prove every possible routing graph or signal level. The oracle starts at the actual strip input. Independent [serial tests](PHASE-4-RESULTS.md) check transport integrity. Only selected bytes and routes are asserted on the full line.

Rebuild from `fpga/` using Python with the numerical dependencies and Verilator 5.020 on Linux. The two Python steps may run in a different environment if all three commands use the same local build directory.

```bash
python3 scripts/prepare.py
python3 audit/line_dsp.py build/lineDSP
bash audit/line_dsp.sh build/lineDSP
python3 audit/line_dsp.py build/lineDSP build/line-dsp.json
```

Both the simulator and trace reader must pass. Keep the raw Verilog output log, the launch samples and the exact configuration files together.

## Every leader and PC position

[U ownership and packet results](../reports/audit/roster-U.json) · [T position matrix and trace hashes](../reports/audit/roster-T.json) · [Original generator](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/fb7a34a/fpga/audit/roster.py) · [Original negative control](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/fb7a34a/fpga/audit/roster_negative.py) · [Commands](../audit/README.md#all-timing-leaders-and-pc-positions)

For a line of U boxes, fix the timing preference at one of U physical positions and connect the PC to one of U positions, including the same one. Repeat all U² pairs at 48, 96 and 192 kHz. The simulator resets and supplies an agreed roster before each case. When the two zero-based positions sum to an odd number, reverse the mapping between physical position and persistent logical block. This exercises 132 reversed cases. The inactive instances beyond the end of a shorter line remain in reset.

| Boxes | Ordered pairs per rate | Cases | Mixer frame checks | Complete capture packets |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 4 | 12 | 1,248 | 624 |
| 3 | 9 | 27 | 4,212 | 1,404 |
| 4 | 16 | 48 | 9,984 | 2,496 |
| 5 | 25 | 75 | 19,500 | 3,900 |
| 6 | 36 | 108 | 33,696 | 5,616 |
| Total | 90 | 270 | 68,640 | 14,040 |

**What changed on U.** The older check focused on the settled line. The new one also follows control from the first tick, with USB controllers attached to every box. Over 20,520 sample intervals, the simulation checked who served the PC and which USB bridge was enabled on every core clock. On 79,800 checks of FLEX 8, only the serving box could contribute a USB return. Its first expected return occurred two sample ticks after the grant when FLEX 8 was assigned as an output.

The roster took effect in sample 5. All 60 cases with the PC at the timing leader acquired service in sample 6. In the other 210, the leader waited for both sides of the line and the grant traveled back to the PC. The latest grant arrived in sample 16. These sample numbers count from zero. They describe the scripted digital startup with a ready supervisor, excluding network and USB negotiation.

The five capture files match the T hashes byte for byte across all 14,040 packets. The [negative test](../audit/roster_negative.py) separately rejected early ownership, early USB, an incomplete observation and a missing observation at each line length. Those 20 altered logs leave the PCM intact. A separate test alters the PCM and preserves the packet checksums.

Each case sends 76 frames. The last 52 check the timing identity, exactly one serving member, USB enable, packets, Main L/R, a 16-sample polarity transition and selected FLEX sends. The final logical box uses all twelve inputs. Each other box uses six inputs and six outputs. NETWORK fills all reserved return positions. The mixer selects a group return for FLEX 7 and local USB for FLEX 8 where available. The observed peak was 616 clocks in every case. Nonunity strip processing has a [separate experiment](#six-boxes-with-distinct-dsp-parameters).

The Python checker generates an expected 366-byte wire image for each capture tick, from preamble through the frame check sequence. It compares all **1,010,880 channel words** including unused positions, individual input patterns and changing return words. A return in tick N must match playback sequence N−U. The negative control swaps input positions 0 and 60 in a copy of the first six-box packet and regenerates valid checksums. The reader rejects that frame at wire byte offset 74, the first PCM byte.

This test uses Verilator, ideal synchronous links, one stable PC session per scenario and a registered control fixture. It cannot qualify cable detection, hot migration under load, independent clock recovery, all physical permutations, USB descriptors or OS enumeration. It checks the enabled box and selected USB audio at the FPGA boundary.
