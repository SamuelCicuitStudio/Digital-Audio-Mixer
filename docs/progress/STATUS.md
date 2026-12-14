# Current progress

[Overview](../../README.md) · [Handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**14 December 2026 · [S021](SESSION-LOG.md#s021) · FPGA foundations**

[![BETTY with one Wi-Fi connection and fixed Main outputs](../../mechanical/fit-view.png)](../../mechanical/README.md)

## Current engineering milestone

One [XC7A200T-2FBG484I](../decisions/ADR-003.md) per BETTY will handle real-time audio and communication. [The ISE workspace](../../fpga/README.md) now includes two routed tests. The signed gain, ramp, rounding, saturation and MAC circuit passed 10,618 simulated transactions and met the 125 MHz internal timing constraint with 0.706 ns slack. [Review evidence and limits](../../fpga/docs/FPGA-VALIDATION-REPORT.md).

Next compare 48-bit and wider accumulation, implement FIR and biquad primitives, and verify metering. Complete the [FPGA phase gates](../../fpga/docs/FPGA-DEVELOPMENT-ROADMAP.md) before choosing the remaining components. The full mixer, physical I/O timing and audio performance remain unverified.

## Confirmed scope

- Twelve FLEX sockets and fixed MAIN L/R on every unit. The PHONES output carries Main L/R and the band uses wired AUX sends. One Wi-Fi antenna serves remote control only.
- [USB-C](../decisions/ADR-004.md) uses USB 2.0 High-Speed for local audio and service. The proposed charging output remains. In a group the master exposes only local audio over USB and secondary USB audio is disabled.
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
