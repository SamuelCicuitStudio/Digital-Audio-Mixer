# Current progress

[Mixer overview](../../README.md) · [Engineering handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**13 December 2026 · Concept and requirements · [Session S001](SESSION-LOG.md#s001)**

The [first public revision](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/commit/b8323841e30d53ea0604445d361b1f3baf2e54362f83bbd6ec4f7b1b42eb9c7c) records the product concept in 13 Markdown files. It contains no schematics, FPGA logic, firmware, application code or bench measurements.

## What changed

The [handbook index](../README.md#find-a-subsystem) now connects each subsystem to its requirements, open research questions, pending decisions and planned tests. The [roadmap](../ROADMAP.md#first-milestone) now describes the first operating profile to specify.

## What comes next

Begin T02 by counting the microphone and line inputs needed for one show and the independent mixes required on stage. A stereo monitor mix uses two output channels. Counting mixes and physical outputs separately will make the hardware requirements clearer.

The next step is to add processing channels, USB recording and playback counts, and remote listening to the same profile. The proposed 32×32 USB configuration does not determine how many physical inputs to build.

## Engineering status

| Area | State | Next evidence |
|---|---|---|
| [Project charter](../../PROJECT.md) | Concept published | Owner review of the scope |
| [Product requirements](../REQUIREMENTS.md) | Initial baseline | Confirm I/O count, priorities and limits |
| Analog front end | Candidate concepts | Official source comparison, noise/headroom/fault analysis |
| Local latency | Proposed targets and example budget | Verified converter modes and full-load scheduling |
| FPGA | Leading concept | Workload/resource/timing model |
| USB3 / ASIO | Requirement confirmed; implementation OPEN | Device role, endpoint, driver/license and feasibility prototype |
| Ethernet / Wi-Fi AP | Requirement confirmed; architecture OPEN | Chipset/driver and topology checks |
| Remote listening | Requirement confirmed; architecture OPEN | Tap routing, independent clients, transport and latency test |
| [Verification](../validation/TEST-PLAN.md) | V01–V10 have not run | Agree on operating conditions and acceptance limits |

## Risks and blockers

Channel counts, cost and the first release configuration remain open. Converter delay, FPGA timing and Windows driver licensing could change the design. The first [research priorities](../research/README.md) are R03 (converter timing) and R05 (USB audio and ASIO).
