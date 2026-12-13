# Current progress

[Mixer overview](../../README.md) · [Engineering handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**13 December 2026 · Concept and requirements · [Session S004](SESSION-LOG.md#s004)**

The [first public revision](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/commit/b8323841e30d53ea0604445d361b1f3baf2e54362f83bbd6ec4f7b1b42eb9c7c) records the product concept in 13 Markdown files. It contains no schematics, FPGA logic, firmware, application code or bench measurements.

## What changed

The [product concept](../architecture/PRODUCT-CONCEPT.md) shows a lightweight box for a sound engineer running an event, usable freestanding or in a rack. It includes front and rear views, a connection drawing, an example patch list and a power distribution sketch. The [power study](../research/POWER.md) compares supply locations and estimates one load. No port count, panel arrangement, power rating or component has been approved.

## What comes next

Continue [T02](../ROADMAP.md#first-milestone) by walking a real event through the [example patch list](../architecture/PRODUCT-CONCEPT.md#example-patch-list). Identify missing connections and unnecessary ones. Review carrying weight, rack access, supply placement and simultaneous phantom demand before setting limits for the first operating profile.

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
| Ethernet / Wi-Fi AP | Requirement confirmed; architecture OPEN | Chipset/driver and topology checks |
| Remote listening | Requirement confirmed; architecture OPEN | Tap routing, independent clients, transport and latency test |
| [Verification](../validation/TEST-PLAN.md) | V01–V13 have not run | Agree on operating conditions and acceptance limits |

## Risks and blockers

Channel counts, cost and the first release configuration remain open. Converter delay, FPGA timing and Windows driver licensing could change the design. The first [research priorities](../research/README.md) are R03 (converter timing) and R05 (USB audio and ASIO).
