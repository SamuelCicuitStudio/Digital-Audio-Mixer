# Current progress

[Mixer overview](../../README.md) · [Engineering handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**13 December 2026 · Concept and requirements · [Session S003](SESSION-LOG.md#s003)**

The [first public revision](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/commit/b8323841e30d53ea0604445d361b1f3baf2e54362f83bbd6ec4f7b1b42eb9c7c) records the product concept in 13 Markdown files. It contains no schematics, FPGA logic, firmware, application code or bench measurements.

## What changed

The [project charter](../../PROJECT.md#from-design-to-a-finished-unit) now follows the mixer from its exterior shape and panel layout through assembly, programming and testing. The [license guide](../../README.md#license) covers the original designs, FPGA logic, firmware, software and documentation. Commercial reuse is permitted. The repository currently contains documentation and license texts. Buildable design files and verified results are still ahead.

## What comes next

Begin [T02](../ROADMAP.md#first-milestone) by counting the microphone and line inputs and independent stage mixes for one show. Record where the mixer will sit and how cables will reach each panel. Count mixes and physical outputs separately because a stereo monitor mix uses two output channels.

The next step is to add processing channels, USB recording and playback counts, and remote listening to the same profile. The proposed 32×32 USB configuration does not determine how many physical inputs to build.

## Engineering status

| Area | State | Next evidence |
|---|---|---|
| [Project charter](../../PROJECT.md) | Concept published | Owner review of the scope |
| [Product requirements](../REQUIREMENTS.md) | Initial baseline | Confirm I/O count, priorities and limits |
| Industrial and mechanical design | In scope, shape and dimensions open | Installation constraints, panel mock-up and board fit review |
| Analog front end | Candidate concepts | Official source comparison, noise/headroom/fault analysis |
| Local latency | Proposed targets and example budget | Verified converter modes and full-load scheduling |
| FPGA | Leading concept | Workload/resource/timing model |
| USB3 / ASIO | Requirement confirmed; implementation OPEN | Device role, endpoint, driver/license and feasibility prototype |
| Ethernet / Wi-Fi AP | Requirement confirmed; architecture OPEN | Chipset/driver and topology checks |
| Remote listening | Requirement confirmed; architecture OPEN | Tap routing, independent clients, transport and latency test |
| [Verification](../validation/TEST-PLAN.md) | V01–V13 have not run | Agree on operating conditions and acceptance limits |

## Risks and blockers

Channel counts, cost and the first release configuration remain open. Converter delay, FPGA timing and Windows driver licensing could change the design. The first [research priorities](../research/README.md) are R03 (converter timing) and R05 (USB audio and ASIO).
