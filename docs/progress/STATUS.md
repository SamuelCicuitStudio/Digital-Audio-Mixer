# Current progress

[Overview](../../README.md) · [Handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**21 December 2026 · C1 engineering review**

[Software](../../software/README.md) has two projects. [BETTY Control](../../software/BETTY-Control/README.md) contains the Flutter app and its optional Windows preview. [BETTY Audio](../../software/BETTY-Audio/README.md) contains the native Windows transport code and tests for channel layouts, USB formats, Ethernet packets and PCIe packets. The [two device firmware projects](../../firmware/README.md) build separately. A live control client and installable Windows audio driver remain open.

[Tablet and computer control](../decisions/ADR-005.md#tablet-and-computer-control) includes an offline browser and planned installed apps for Android, iPhone, iPad, Windows and macOS. The [app plan](../architecture/BETTY-CONTROL.md) packages the same web assets for firmware and one Flutter project. [Portable import and export](../architecture/SESSIONS.md) pass browser tests. On-device persistence is open. The current Windows preview runs in Win32 and WebView2. The demo covers finding a mixer, choosing it by ID and adjusting an AUX. MAIN has a recessed network recovery switch. The [60 STM32 signals](../../firmware/stm32/pins/pin-evidence.csv) include the new PA8 STATUS output. Repeat the published netlist and CubeMX export checks after regeneration. Boot, Appli and the ESP-IDF 5.5.1 radio build independently. Live USB networking alongside UAC2, app packages, pairing and radio recovery are pending.

![Tablet discovery and AUX screen](../../control-ui/assets/previews/tablet-guide.png)

The [enclosure and interior](../../mechanical/board-fit.html#angle) share the seven-board proposal, including the [CORE mezzanine](../../hardware/controller/README.md). The [MAIN design](../architecture/BOARD-HANDOFF.md) adds [8 MiB of HyperRAM](../../fpga/docs/MEMORY-ARCHITECTURE.md#c1-external-memory-on-main). The controller, PCB routing and timing checks remain open. The [power study](../architecture/power-modes.html) explains the intended modes. The USB and 12 AUX circuits are proposals with release holds. See the [current feature matrix](../FEATURES.md), [wireless requirements](../decisions/ADR-005.md#wireless-operating-contract) and [three update paths](../architecture/OFFLINE-UPDATES.md). U3 targets a single ESP32-C5-MINI-1U-N4 with 4 MiB flash, Standalone, Join network, Hybrid and Wired only. The [console](../../control-ui/index.html) simulates these modes. There is no live Wi-Fi or update installer. Keep the hardware unpowered.

## Front panel and host transport

The [front STATUS lens and W14](../../mechanical/BOARD-FIT.md#status-and-w14) are in the enclosure model. [Native Thunderbolt audio](../architecture/HOST-TRANSPORT.md) requires its own device port and local AC. Only the STM32 port supports mixer power from USB. Vivado synthesized the Gen 2 ×1 DMA endpoint. The mixer simulation exercised the selected path, fault recovery and USB restart. The [combined route](../../fpga/docs/LIVE-C1.md#current-combined-build) connected all 131,803 routable nets. The revised EQ passed cycle comparison. The 125 MHz build met setup by 0.021 ns and hold by 0.033 ns. Check the two critical PCIe IP crossings, reset logic and external timing coverage. Physical release stays on hold. JHL8440 is a partial signal study. U2 PA8, U92 and J114 provide the proposed lamp path. Router qualification, power, LED timing, drivers and hardware validation remain open.

## Current engineering milestone

The [MAIN review](../../hardware/REVIEW.md) includes all 62 sheets, individual connectors and a [short channel reference](../../hardware/studio/MAIN/review/channel-reference.pdf). The separate [power walkthrough](../../hardware/MAIN-POWER-REVIEW.md) traces the proposed USB path to all twelve P48 feeds. D14 and U86 stay unpopulated. The harness, peak analog demand, phantom cutoff margin and two converter sites require engineering review.

The [combined FPGA build](../../fpga/docs/LIVE-C1.md#current-combined-build) includes USB, PCIe and the power guard. The 102 routed FPGA contacts match MAIN. LINK, NETWORK and external RAM interfaces remain parked. Keep the prototype unpowered and do not release a bitstream.

The earlier [C1 FPGA pin diagnostic](../../fpga/README.md#c1-package-review) routes 95 fabric ports in Vivado. Six additional connections serve configuration. The routed diagnostic keeps outputs disabled. It does not qualify final audio, timing, RAM or network interfaces. See [the digital simulation record](../../fpga/docs/FPGA-VALIDATION-REPORT.md), [the development log](SESSION-LOG.md) and [the implementation limits](../../control-ui/FEATURES.md) for separate experiments.

## Confirmed scope

- Each input has independent EQ and dynamics. Group edits belong to the controller. Each simulated strip has eight bell bands plus two cut filters.
- Twelve FLEX sockets and fixed MAIN L/R on every unit. The [live profile](../../fpga/docs/LIVE-C1.md) adds private cue to Main listening. MAIN now connects U33 OUT7/8 to PHONES. The output requests, level ramp and hardware tests are pending. The band uses wired AUX sends. One Wi-Fi antenna serves control, metering and maintenance.
- [USB-C](../decisions/ADR-004.md) uses USB 2.0 High-Speed for local audio and service. The proposed charging output remains. In a group with an active PC session, [only the box serving NETWORK offers local USB audio](../architecture/LINKED-MIXERS.md#when-both-cables-are-connected). [Power admission](../architecture/USB-POWER.md) covers both 60 W and limited 45 W. W13 and U91 remain on hold.
- [NETWORK](../decisions/ADR-010.md) combines Gigabit computer audio, control, configuration and discovery. The planned BETTY Virtual Soundcard represents one to six units. The two rear LINK connectors carry intermodule sound and timing. Any unit can be master.
- FPGA audio and platform-independent control. Design for 24-bit sound at 96 kHz and ≤250 µs on the local analog path. These performance targets have not been measured.

## Current dimensional check

The [detailed fit model](../../mechanical/PACKAGING.md) measures 278 × 83 × 177.25 mm with feet, handles and LINK flanges, excluding antenna and cables. The 238 × 80 × 140 mm body keeps the [pressed lid](../../mechanical/lid-view.png). The 142 × 92 mm MAIN PCB carries both LINK ports. Purple in the [plan](../../mechanical/board-plan.svg) marks the service space.

The [panel schedule](../architecture/visuals/panel-centres.csv) covers 20 front and four rear positions, including the [STATUS lamp and W14](../../mechanical/BOARD-FIT.md#status-and-w14). Verify panel seating, lid forming, the PHONES carrier gap, handle strength and tray clearance with cables attached.

## Hardware and integration questions after FPGA validation

| Question | Evidence needed |
| --- | --- |
| Can the STM32H7S3 sustain USB High-Speed audio and management? | UAC2 descriptors, DMA margin and full-duplex traces at 48 and 96 kHz. Evaluate 192 kHz separately. |
| How should the Ethernet port split traffic? | Compare a switch and FPGA packet classification under the [same measured load](../validation/TEST-PLAN.md#v23-network-audio-and-control). |
| How do we keep linked channels aligned? | Two-unit LINK timing and failure tests, followed by an interior master with both branches active. |
| Can the supply support charging? | [P48 and PD margin](../research/POWER.md), noise, thermal headroom and VBUS role tests under full load. |
| What can we build? | Resolve analog protection and the panel contacts. Finalise controlled mechanical drawings before manufacturing. |

Use the [bandwidth planner](../architecture/bandwidth.html) to compare configurations. Hardware operation and measured audio performance remain unverified.
