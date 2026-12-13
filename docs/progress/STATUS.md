# Current progress

[Mixer overview](../../README.md) · [Engineering handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**13 December 2026 · Concept and requirements · [Session S006](SESSION-LOG.md#s006)**

The [first public revision](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/commit/b8323841e30d53ea0604445d361b1f3baf2e54362f83bbd6ec4f7b1b42eb9c7c) records the product concept in 13 Markdown files. It contains no schematics, FPGA logic, firmware, application code or bench measurements.

## What changed

The [eight-view guide](../architecture/PRODUCT-CONCEPT.md) replaces the 16-input example with one complete six-channel module. Each unit has six AUX outputs, stereo mains, two antenna connectors, one control LAN and two separate audio expansion ports. The control app shows input levels. The faceplate has only four status LEDs. The [six-unit chain](../architecture/LINKED-MIXERS.md) proposes 36 mic/line inputs through one master USB connection.

## What comes next

Continue [T02](../ROADMAP.md#first-milestone) by walking a real event through the [example patch list](../architecture/PRODUCT-CONCEPT.md#example-patch-list). Check the front and rear drawings with real cables. Map the first two modules to channels 1–12. Decide which mixes and signals need to traverse the expansion link before extending to six. Review carrying weight, antenna clearance, rack access, supply placement and simultaneous phantom demand.

## Engineering status

| Area | State | Next evidence |
|---|---|---|
| [Project charter](../../PROJECT.md) | Concept published | Owner review of the scope |
| [Product requirements](../REQUIREMENTS.md) | Initial baseline | Review processing load, mix capacity and limits |
| Industrial and mechanical design | Lightweight freestanding and rack use confirmed | Carry kit weight limit, rack envelope and full-size panel mock-up with real cables |
| Power supply | External DC example, internal supply still open | Load inventory, transients, thermal limits and comparison of the complete carry kits |
| Analog front end | Candidate concepts | Official source comparison, noise/headroom/fault analysis |
| Local latency | Proposed targets and example budget | Verified converter modes and full-load scheduling |
| FPGA | Leading concept | Workload/resource/timing model |
| USB3 / ASIO | Requirement confirmed; implementation OPEN | Device role, endpoint, driver/license and feasibility prototype |
| Ethernet / Wi-Fi AP | Dual-band hotspot and two antenna connectors requested | Radio and antenna selection, clearance and coverage in a rack |
| Linked mixers | Unified control and one PC audio interface required | LINK timing, group USB driver, Ethernet audio feasibility and disconnect tests |
| Remote listening | Requirement confirmed; architecture OPEN | Tap routing, independent clients, transport and latency test |
| [Verification](../validation/TEST-PLAN.md) | V01–V15 have not run | Agree on operating conditions and acceptance limits |

## Risks and blockers

Group size limits, mix capacity, cost and the first release configuration remain open. Converter delay, FPGA timing, inter-box synchronization and Windows driver licensing could change the design. The first [research priorities](../research/README.md) are R03 (converter timing), R05 (USB audio and ASIO) and R12 (linked audio and control).
