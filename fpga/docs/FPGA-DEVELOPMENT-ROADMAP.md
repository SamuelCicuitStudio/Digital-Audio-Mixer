# Development sequence and exit tests

[Status](FPGA-VALIDATION-REPORT.md) · [Test matrix](FPGA-TEST-PLAN.md) · [Product milestones](../../docs/ROADMAP.md)

The FPGA programme precedes selection of the remaining electronics. Preserve a working reference at each step. A phase closes only when its results, limitations and reproduction commands are recorded for the tested revision. Isolated arithmetic may be developed in parallel with the basic tool check. Further integration depends on the earlier gates.

| Phase | Build in order | Exit evidence |
| --- | --- | --- |
| 0 · Environment | Verify AMD part tables, ISE part and project, counter, Python vectors, scripts, resource and latency models | ISim, XST, translate, MAP, PAR and TRCE on the exact part and an internal constraint. Document uncovered paths. |
| 1 · DSP foundations | Signed PCM, rounding, gain, ramps, MAC, wider accumulator, streaming FIR, biquad, peak and RMS meters | Bit-exact regression, precision and stability study, routed resource and timing reports for representative widths. |
| 2 · Channel strip | DC and EQ sections, sidechain, gate, expander, compressor, peak limiting, de-esser, optional AGC/ALC and bypass | Compare impulse, spectra and gain envelopes. Route a representative strip and measure its schedule, resource use and switching behaviour. |
| 3 · Audio fabric | Sample banks, validity, routing compiler, fader, pan, sends, Main/AUX, groups, matrix, insert and atomic scene changes | Verify every local mask, 192-ID stress cases, allocation rejection, fan-out, mute, feedback control and deadline margins. |
| 4 · Audio interfaces | I²S/TDM framing, alignment and CDC, models of the external ADC, DAC and USB controller | Channel integrity and bounded FIFO behaviour at each rate including offset, loss and recovery. No converter dependency. |
| 5 · BETTY-Link | Common frame and CRC, scheduling, insertion, extraction, forwarding, discovery, topology, clock discipline and faults | Simulate two, three and six boxes, every master position and both branches. Demonstrate bounded forwarding and controlled recovery before choosing a PHY. |
| 6 · Computer Ethernet | Python UDP test peer on the PC, FPGA MAC, packet timing and queues, management handoff to the controller and an external PHY | Reproduce duplex patterns with controlled loss, drift, reorder and management contention. Keep host driver work separate. |
| 7 · Mandatory integration | Merge validated profiles into one FPGA. Exercise all mandatory tasks with worst control and audio demand. | Regression, XST, MAP, PAR, constrained timing and resource audit, CDC review and per-rate deadline traces. Identify every remaining I/O assumption. |
| 8 · Advanced algorithms | Qualify one shared engine at a time using the [algorithm matrix](DSP-ENGINE.md) | Document algorithmic latency, state size, bandwidth, audio quality and combinations that pass. Reject overcommitted profiles. |
| 9 · Hardware extraction | Translate measured requirements into [component and PCB criteria](HARDWARE-REQUIREMENTS.md) | Review candidates, bank plan, pin constraints, power, recovery, thermal and timing budgets. Final hardware approval requires separate physical tests. |

## Hardware selection gate

**Hold final part selection.** The original integrated implementation failed its 8 ns core target. The current design adds functionality and changes memory use. Phase 7 supplies implementation and workload evidence. Phase 8 evaluates optional algorithms separately. Phase 9 defines what to ask component vendors. None of these studies authorizes hardware release.

Each row below describes a separate condition for making a hardware decision. A passing experiment covers the indicated boundary only. The [dashboard](FPGA-VALIDATION-REPORT.md#engineering-dashboard) records measured values. The [concerns tracker](FPGA-CONCERNS-TRACKER.md) assigns priorities.

| Gate | Evidence available | Required before approval |
| --- | --- | --- |
| 01 · Integrated functions | [F01–F08](FPGA-ARCHITECTURE.md#what-one-box-runs-today) have exercised paths in the system top. | Close the supervisor, physical adapter and clock contracts. Decide whether output DSP, processed recording and the separate engineer mix are required in the first release. Add and test any that remain mandatory. |
| 02 · Regression | [34 paired ISim and Icarus benches](../reports/implementation/S028T-regression.json) and [independent line tests](../reports/audit/full-line-T.json) on the timing revision. | Require agreement on frozen sources and vectors after every functional change. Include negative controls and reset tests. |
| 03 · Channel processing | [Twelve mono strips](MONO-INPUTS.md), eight parametric bands plus cuts, independently set dynamics. | Specify allowed parameter motion, clipping and noise thresholds. Recheck artifacts and simultaneous detector behavior against those limits. |
| 04 · Precision | [Seven rounding proofs](../reports/audit/round-sat.json) and [measured responses](../reports/audio_quality/README.md). | Restrict or improve high-Q low-frequency profiles and bound live edits. Check all admitted gain and accumulator ranges against a separate floating reference. |
| 05 · Routing | [Scene and crossfade checks](AUDIO-FABRIC.md), fourteen hardware rows, fixed Main pair. | Enforce graph and resource admission before every upload including host monitor loops and both banks. Prove stale or partial commands leave an authorized scene. |
| 06 · Workload | [Six systems with DSP and record/playback](../reports/audit/line-dsp-T.json). | Retest the final set of mandatory jobs with simultaneous control, metering, both links and host contention at each rate. Exclude oversized scenes before committing them. |
| 07 · Deadlines | [616 clocks at peak](../reports/audit/soak-T.json). The shortest 192 kHz period has 651 clocks at the target frequency. | Close physical timing first. Require zero unexplained deadline misses during a sustained run at each admitted rate, including restart and failure recovery. |
| 08 · Capacity | [Logic, memory and multiplier reports](FPGA-RESOURCE-BUDGET.md). | Measure the integrated adapters, debug and protection logic. Review packing, clock regions, RAM placement and spare capacity against the approximately 30% planning target. |
| 09 · Timing | [Baseline missed 125 MHz](../reports/audit/baseline-timing.json). A synthesis estimate cannot settle this gate. | Require setup and hold WNS ≥ 0, TNS = 0, recovery and removal checks, bounded I/O and an explicit disposition for every unconstrained path. No unjustified exceptions. |
| 10 · Crossings | [FIFO and reset exercises](CLOCK-ARCHITECTURE.md). | Review independent clocks, synchronizer placement and reset release. Constrain Gray bus delay and skew. Test loss of each clock on the physical interfaces. |
| 11 · Linked operation | [Every timing-leader and PC pair](FPGA-VALIDATION-REPORT.md#every-leader-and-pc-position) on ideal synchronous lines of two through six. | Measure worst-case per-hop time, jitter and reacquisition with independent adapters. Require fresh leases and aligned audio after splits, merges and host movement. |
| 12 · PC queues | [256-frame receiver and pacing work](FPGA-INTERFACES.md#computer-audio-contract). | Profile real duplex callbacks and adapter delay. Fix the target playout depth per rate and test loss, reconnection, drift, overload and secure control. |
| 13 · USB | [External controller contract](FPGA-INTERFACES.md#local-audio-and-usb) and [packet limits](../reports/audit/usb.json). | Demonstrate local duplex on the serving box with feedback, all target hosts, role changes, fallback and PD power transitions. Keep whole-line audio on NETWORK. |
| 14 · Memory | [Dry mixer needs no external RAM](MEMORY-ARCHITECTURE.md). | Retain that independence. Admit optional memory only after measuring service and timeout behavior with the selected effects workload. |
| 15 · Failures | [Containment tests and gaps](FPGA-TEST-PLAN.md#failure-containment). | Validate independent mute and authorization, stale token rejection, brownout, clock loss, update rollback and recovery without unintended audio or conflicting analog paths. |
| 16 · Interfaces | [Port contracts](INTEGRATION-INTERFACE.md) and [package screen](PHASE-9-RESULTS.md). | Replace provisional interfaces with reviewed bank voltages, clocks, crossings, latency, reset states and I/O constraints for each candidate. |
| 17 · Electrical work | [Board criteria](HARDWARE-REQUIREMENTS.md) and [LINK limits](BETTY-LINK-PROTOCOL.md#record-deadlines-and-cable-direction). | Obtain candidate-specific electrical margins and a protected prototype test plan. Cable reach, BER, isolation, thermal limits and analog performance need physical qualification. |
| 18 · Selection inputs | [Power, configuration and bank requirements](PHASE-9-RESULTS.md) connect measured loads to board decisions. | Compare qualified candidate data against every required interface and workload. Record rejected options and remaining margin before freezing a BOM. |

## Next work package

1. **Protect local operation.** Use the [FLEX guard](INTEGRATION-INTERFACE.md#changing-flex-direction-while-powered) with an independent interlock. Reject unapproved role, direction and feedback changes. Keep the digital scene muted until the board can confirm isolation.
2. **Close the digital timing budget.** Start with the worst placed endpoints and their controlling nets. Compare one change at a time against the same simulator tests and clock periods. Reject a change if it breaks packet authority, sample alignment or deadline accounting. No speed grade or sample rate is qualified by simulation alone.
3. **Exercise the boundaries.** Include the [single Main L/R requirement](FPGA-ENGINEERING-AUDIT.md#b31) in the full-load profile. Integrate production-style wrappers for serial clocks, MAC, cable links and the supervisor. Measure both playback and capture at every hop. Keep USB local to the serving member, with software-only grouping of the twelve mono controls. Re-run gates 01–15 on the complete profile.
4. **Review candidate data.** Use gates 16–18 to narrow choices. Keep [effects](PHASE-8-RESULTS.md) outside the dry mixer until capacity and deadline tests admit them. Preserve the [portable RTL boundaries](ASIC-MIGRATION-STRATEGY.md).

A 96 kHz run cannot qualify another rate or a physical path. After the digital decision, run separate physical qualification for converters, stage cabling, cold boot and loss of power, heat, enclosure, RF coexistence and live use.
