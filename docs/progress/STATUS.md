# Current progress

[Overview](../../README.md) · [Handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**14 December 2026 · [S027T](SESSION-LOG.md#s027t) · Integrated FPGA timing**

[![BETTY with one Wi-Fi connection and fixed Main outputs](../../mechanical/fit-view.png)](../../mechanical/README.md)

## Current engineering milestone

**Hardware selection remains open.** ISE routed the original integration. [The core missed its 125 MHz target by 3.517 ns](../../fpga/docs/FPGA-RESOURCE-BUDGET.md#integrated-timing-before-the-audit-repairs). The paths between clocks also need more review.

[34 Icarus benches](../../fpga/reports/audit/regression-Q.json) passed after the LINK timing change. The [six-mixer system](../../fpga/reports/audit/full-line-Q.json) passed nine Verilator cases and an independent Icarus case at 192 kHz. See the [USB transport limits](../../fpga/docs/FPGA-INTERFACES.md#local-usb-admission).

[Digital delay sweep](../../fpga/docs/BETTY-LINK-PROTOCOL.md#measured-transport-window) increased tolerance from 176 ns to 1.072 µs per direction under a common tick. Physical transport remains open.

[Serial impulses](../architecture/LATENCY-BUDGET.md#serial-impulse-and-mixer-scheduling) measured three sample periods after slot correction. The [six-unit stress run](../../fpga/reports/audit/soak.json) passed 49,008 frame checks.

[EQ changes](../../fpga/docs/MONO-INPUTS.md#live-edit-limits) now have a tested control planner for small moves and preset replacement.

[ISE MAP](../../fpga/docs/FPGA-RESOURCE-BUDGET.md#integrated-placement-before-the-audit-repairs) occupied 75.10% of the slices in the baseline. The guarded revision also has an independent synthesis comparison.

[Memory sizing](../../fpga/docs/MEMORY-ARCHITECTURE.md#history-capacity) separates the live mix from optional history and loops.

[Clock drift tests](../../fpga/docs/CLOCK-ARCHITECTURE.md#frequency-offset-experiment) identified loss of lock with slow updates. The linked system still needs a disciplined audio clock.

[Six linked mixers](../../fpga/docs/FPGA-VALIDATION-REPORT.md#six-box-integrated-run) passed all nine rate and gateway scenarios. The [digital strip comparison](../../fpga/reports/audio_quality/README.md) includes a response plot and downloadable WAV.

[Engineering audit](../../fpga/docs/FPGA-ENGINEERING-AUDIT.md) · [Prioritized issues](../../fpga/docs/FPGA-CONCERNS-TRACKER.md). The fresh baseline passed 29 benches. [Eight targeted Icarus benches](../../fpga/reports/audit/repairs.json) now pass with the interrupted-load and route-map fixes. A digital guard coordinates direction changes with the future MCU. The [PC contract](../../fpga/docs/FPGA-INTERFACES.md#computer-audio-contract) documents the 256-sample playback window. The [50-point meter](../../fpga/docs/INTEGRATION-INTERFACE.md#meter-readout) passed the integration checks. Physical behavior and revised timing remain open.

[Phase 6 · Computer Ethernet audio](../../fpga/docs/PHASE-6-RESULTS.md). Two HDL simulators verified 72-channel duplex traffic and management at three rates. A Python UDP peer ran on local loopback.

ISim and Icarus agree on [29 digital testbenches](../../fpga/reports/implementation/S028-regression.json), including the original direct mask. The new guard replaces that test with [a staged FLEX change without a reset](../../fpga/docs/INTEGRATION-INTERFACE.md#changing-flex-direction-while-powered). Phase 7 still requires placement, routing and timing review. See the [FPGA phase gates](../../fpga/docs/FPGA-DEVELOPMENT-ROADMAP.md). Physical I/O timing and audio performance remain unverified.

[Hear the mixer](../../fpga/docs/HEAR-THE-MIXER.md) in a 3.2-second stereo routing demo. Icarus rendered 153,600 sample pairs and an independent reference matched every one. This is an offline simulation.

[Try the offline graph](../architecture/channel-eq.html) or read the [independent mono design](../../fpga/docs/MONO-INPUTS.md). [XST estimates](../../fpga/reports/implementation/S027D-xst.json) for all twelve independent eight-band strips and the integrated system exceed the preliminary LUT guideline. The [baseline MAP report](../../fpga/reports/audit/baseline-map.json) places 62.71% of LUTs and 75.10% of slices. Timing failed on that route. See [controls per input](../../fpga/docs/FEATURES.md).

## Confirmed scope

- Each input has independent EQ and dynamics. Group edits belong to the controller. The target is eight bell bands plus two cut filters per input.
- Twelve FLEX sockets and fixed MAIN L/R on every unit. The PHONES output carries Main L/R and the band uses wired AUX sends. One Wi-Fi antenna serves remote control only.
- [USB-C](../decisions/ADR-004.md) uses USB 2.0 High-Speed for local audio and service. The proposed charging output remains. In a group with an active PC session, [only the box serving NETWORK offers local USB audio](../architecture/LINKED-MIXERS.md#when-both-cables-are-connected).
- [NETWORK](../decisions/ADR-010.md) combines Gigabit computer audio, control, configuration and discovery. The planned BETTY Virtual Soundcard represents one to six units. The two rear LINK connectors carry intermodule sound and timing. Any unit can be master.
- FPGA audio and Linux management. Design for 24-bit sound at 96 kHz and ≤250 µs on the local analog path. These performance targets have not been measured.

## Current dimensional check

The [detailed fit model](../../mechanical/PACKAGING.md) measures 278 × 83 × 177.35 mm with feet and handles, excluding antenna and cables. The 238 × 80 × 140 mm body keeps the [pressed lid](../../mechanical/lid-view.png). The 142 × 90 mm main PCB has no wireless expansion reservation. Purple in the [plan](../../mechanical/board-plan.svg) shows space for USB and charging electronics.

Both mixer assemblies and the blank case have passed CAD reimport. The [front schedule](../architecture/visuals/panel-centres.csv) and rear schedule together cover 22 positions. The known [analog and NETWORK panel contacts](../../mechanical/README.md#connector-checks) require physical review before machining. Check the lid forming process, the 0.50 mm PHONES carrier gap, handle strength and 2U tray clearance.

## Hardware and integration questions after FPGA validation

| Question | Evidence needed |
| --- | --- |
| Which High-Speed controller fits? | UAC2 descriptors, DMA margin and full-duplex traces at 48 and 96 kHz. Evaluate 192 kHz separately. |
| How should the Ethernet port split traffic? | Compare a switch and FPGA packet classification under the [same measured load](../validation/TEST-PLAN.md#v23-network-audio-and-control). |
| How do we keep linked channels aligned? | Two-unit LINK timing and failure tests, followed by an interior master with both branches active. |
| Can the supply support charging? | [P48 and PD margin](../research/POWER.md), noise, thermal headroom and VBUS role tests under full load. |
| What can we build? | Resolve analog protection and the panel contacts. Finalise controlled mechanical drawings before manufacturing. |

Use the [bandwidth planner](../architecture/bandwidth.html) to compare configurations. No assembled prototype, driver, firmware or audio performance is claimed.
