# Current progress

[Mixer overview](../../README.md) · [Engineering handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**13 December 2026 · Concept and requirements · [Session S005](SESSION-LOG.md#s005)**

The [first public revision](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/commit/b8323841e30d53ea0604445d361b1f3baf2e54362f83bbd6ec4f7b1b42eb9c7c) records the product concept in 13 Markdown files. It contains no schematics, FPGA logic, firmware, application code or bench measurements.

## What changed

The [panel study](../architecture/PRODUCT-CONCEPT.md) now shows a front Wi-Fi antenna and two rear Ethernet ports. The [linked mixer concept](../architecture/LINKED-MIXERS.md) shows how two boxes could share a control screen and give the recording PC one audio interface over wired Ethernet or USB. The layout, 16 + 16 example and lead unit arrangement are for review.

## What comes next

Continue [T02](../ROADMAP.md#first-milestone) by walking a real event through the [example patch list](../architecture/PRODUCT-CONCEPT.md#example-patch-list). Add a second mixer and identify which signals need to reach the PC, main speakers and monitors across the link. Review carrying weight, antenna clearance, rack access, supply placement and simultaneous phantom demand.

## Engineering status

| Area | State | Next evidence |
|---|---|---|
| [Project charter](../../PROJECT.md) | Concept published | Owner review of the scope |
| [Product requirements](../REQUIREMENTS.md) | Initial baseline | Confirm I/O count, priorities and limits |
| Industrial and mechanical design | Lightweight freestanding and rack use confirmed | Carry kit weight limit, rack envelope and full-size panel mock-up with real cables |
| Power supply | External DC example, internal supply still open | Load inventory, transients, thermal limits and comparison of the complete carry kits |
| Analog front end | Candidate concepts | Official source comparison, noise/headroom/fault analysis |
| Local latency | Proposed targets and example budget | Verified converter modes and full-load scheduling |
| FPGA | Leading concept | Workload/resource/timing model |
| USB3 / ASIO | Requirement confirmed; implementation OPEN | Device role, endpoint, driver/license and feasibility prototype |
| Ethernet / Wi-Fi AP | Hotspot required, external antenna proposed | Radio and antenna selection, clearance and coverage in a rack |
| Linked mixers | Unified control and one PC audio interface required | Two-unit timing, Ethernet audio, driver feasibility and disconnect tests |
| Remote listening | Requirement confirmed; architecture OPEN | Tap routing, independent clients, transport and latency test |
| [Verification](../validation/TEST-PLAN.md) | V01–V15 have not run | Agree on operating conditions and acceptance limits |

## Risks and blockers

Channel counts, cost and the first release configuration remain open. Converter delay, FPGA timing, inter-box synchronization and Windows driver licensing could change the design. The first [research priorities](../research/README.md) are R03 (converter timing), R05 (USB audio and ASIO) and R12 (linked audio and control).
