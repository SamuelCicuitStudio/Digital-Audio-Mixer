# Current progress

[Overview](../../README.md) · [Handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**19 December 2026 · C1 engineering review**

[Tablet and computer control](../decisions/ADR-005.md#tablet-and-computer-control) includes an offline browser and planned installed apps for Android, iPhone, iPad, Windows and macOS. The demo covers finding a mixer, choosing it by ID and adjusting an AUX. MAIN has a recessed network recovery switch. The 56-signal CubeMX map matches the schematic. Two CMake targets build independently. Live USB networking alongside UAC2, app packages, pairing and radio recovery are pending.

![Tablet discovery and AUX screen](../../control-ui/assets/previews/tablet-guide.png)

The [enclosure and interior](../../mechanical/board-fit.html#angle) share the same six boards. The [MAIN design](../architecture/BOARD-HANDOFF.md) adds [8 MiB of HyperRAM](../../fpga/docs/MEMORY-ARCHITECTURE.md#c1-external-memory-on-main). The controller, PCB routing and timing checks remain open. The [power study](../architecture/power-modes.html) explains the intended modes. The USB and 12 AUX circuits are proposals with release holds. See the [current feature matrix](../FEATURES.md), [wireless requirements](../decisions/ADR-005.md#wireless-operating-contract) and [three update paths](../architecture/OFFLINE-UPDATES.md). U3 targets a single ESP32-C5-MINI-1U-N4 with 4 MiB flash, Standalone, Join network, Hybrid and Wired only. The [console](../../control-ui/index.html) simulates these modes. There is no live Wi-Fi or update installer. Keep the hardware unpowered.

**14 December 2026 · [S030T](SESSION-LOG.md#s030t) · FPGA validation and hardware decision**

[![BETTY with one Wi-Fi connection and fixed Main outputs](../../mechanical/fit-view.png)](../../mechanical/README.md)

## Current engineering milestone

[Revision T placement](../../fpga/docs/FPGA-RESOURCE-BUDGET.md#map-comparison-of-the-two-integrated-revisions) saves 5,220 LUTs but occupies 82 more slices. An [isolated meter observer](../../fpga/experiments/spectrum/README.md) reproduced 7,168 PCM samples in both simulators. The operator interface still needs a real telemetry service.

[Linked units share one logical Main L/R](../architecture/LINKED-MIXERS.md#one-console-for-the-entire-line). The [isolated output pair](../../fpga/experiments/main_pair/README.md) completed 768 stereo frames at 199 clocks of processing latency in simulation. A [parallel trial](../../fpga/experiments/main_pair/README.md#parallel-timing-experiment) passed with one extra sample of delay. Integrated group summing, DAC changes and routed timing remain open.

[Try the operator console](../../control-ui/README.md). The offline prototype includes monitor sends across units, a spectrum overlay and a preview of stereo Main processing. [Check the implementation boundary](../../control-ui/FEATURES.md) before specifying firmware or hardware. The [controller platform](../decisions/ADR-005.md) remains open.

The [FPGA interface map](../../fpga/board-ui/README.md) links all 36 internal ports to function groups. The v0.1 review baseline covers 187 signal bits. Physical pin assignments remain open. The [schedule experiment](../../fpga/docs/EQ-SCHEDULE-STUDY.md) retained all eight bands and found 24 extra clocks in simulation by collecting the processed samples earlier.

[Every leader and PC position](../../fpga/docs/FPGA-VALIDATION-REPORT.md#every-leader-and-pc-position) passed in 270 stable simulations. The [standalone capture fix](../../fpga/docs/AUDIO-FABRIC.md#capture-paths-after-leaving-a-chain) corrects an offline feedback check for saved LINK blocks. The [Phase 9 board study](../../fpga/docs/PHASE-9-RESULTS.md) is provisional. The board study reserves 112 user positions, or 168 with the optional memory example. Five invalid package assumptions were rejected. [Phase 7 timing](../../fpga/docs/PHASE-7-RESULTS.md) remains open.

[Group scene testing](../../fpga/docs/AUDIO-FABRIC.md#coordinated-scene-changes) confirmed that a missed final command can split the group. The reference controller detects incomplete releases after the fade. Preventing audible disagreement needs independent inhibition.

**Hardware selection remains on hold.** The first full placement failed the internal clock target. The [dashboard](../../fpga/docs/FPGA-VALIDATION-REPORT.md#engineering-dashboard) separates digital simulations from implementation and physical evidence. Follow the [review index](../../fpga/docs/FPGA-ENGINEERING-AUDIT.md#review-index) for measured limits, the [priority list](../../fpga/docs/FPGA-CONCERNS-TRACKER.md) for open findings and the [decision gates](../../fpga/docs/FPGA-DEVELOPMENT-ROADMAP.md#hardware-selection-gate) for release requirements.

## Confirmed scope

- Each input has independent EQ and dynamics. Group edits belong to the controller. Each simulated strip has eight bell bands plus two cut filters.
- Twelve FLEX sockets and fixed MAIN L/R on every unit. The PHONES output carries Main L/R and the band uses wired AUX sends. One Wi-Fi antenna serves control, metering and maintenance.
- [USB-C](../decisions/ADR-004.md) uses USB 2.0 High-Speed for local audio and service. The proposed charging output remains. In a group with an active PC session, [only the box serving NETWORK offers local USB audio](../architecture/LINKED-MIXERS.md#when-both-cables-are-connected).
- [NETWORK](../decisions/ADR-010.md) combines Gigabit computer audio, control, configuration and discovery. The planned BETTY Virtual Soundcard represents one to six units. The two rear LINK connectors carry intermodule sound and timing. Any unit can be master.
- FPGA audio and platform-independent control. Design for 24-bit sound at 96 kHz and ≤250 µs on the local analog path. These performance targets have not been measured.

## Current dimensional check

The [detailed fit model](../../mechanical/PACKAGING.md) measures 278 × 83 × 181.96 mm with feet and handles, excluding antenna and cables. The 238 × 80 × 140 mm body keeps the [pressed lid](../../mechanical/lid-view.png). The 142 × 92 mm MAIN PCB carries both LINK ports. Purple in the [plan](../../mechanical/board-plan.svg) marks the service space.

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
