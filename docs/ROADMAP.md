# Development roadmap

[Mixer overview](../README.md) · [Engineering handbook](README.md) · [Current progress](progress/STATUS.md) · [Development log](progress/SESSION-LOG.md)

The concept is public. The next step is to agree on a minimum operating profile for a live show. Research for phase 02 can begin while the requirements are taking shape. A phase closes when the [status page](progress/STATUS.md) links to evidence for its exit criteria.

| Phase | Work | Exit gate | State |
|---|---|---|---|
| 00 | Project origin and concept capture | Charter, initial requirements, status and research backlog recorded | Baseline published, owner review pending |
| 01 | Requirements and reference research | Confirm priority features, performance targets and reference evidence; identify open constraints | NEXT |
| 02 | Architecture and feasibility | Converter/latency budget, FPGA workload, USB/ASIO path and network architecture assessed; ADRs reviewed | OPEN |
| 03 | Independent subsystem prototypes | Analog, FPGA, USB and networking demonstrate defined critical functions with recorded measurements | OPEN |
| 04 | Integrated engineering prototype | Simultaneous live mixing, USB and remote listen; clock/reset/fault isolation validated | OPEN |
| 05 | Custom hardware design | Reviewed KiCad schematics, BOM, layout, SI/PI, thermal and manufacturing checks | OPEN |
| 06 | Hardware bring-up and verification | Physical prototype passes agreed audio, latency, USB, network and safety tests | OPEN |
| 07 | Product readiness | Enclosure, compliance, release documents, production testing, service/recovery workflow | OPEN |

## First milestone

Start with a show in which the engineer mixes for the audience, provides independent monitor mixes, listens to a selected channel remotely and records to a computer. Define which functions must operate simultaneously. Use the same scenario when estimating converter, processing and USB requirements.

| Question for T02 | What to capture in the [requirements](REQUIREMENTS.md) |
| --- | --- |
| What plugs into the mixer? | Microphone and line input counts, including any shared connectors |
| What does each musician hear? | Number of independent mono and stereo mixes, then the physical outputs needed for those mixes and the main speakers |
| What must the engine process at once? | Active input channels, playback returns, mix buses and processing per channel |
| What goes to and from the computer? | Separate capture and playback counts for each proposed sample rate and format |
| What can the engineer listen to? | Required signal selection points, simultaneous listeners and effects on the main and monitor mixes |

This milestone is complete when one reviewed profile identifies the required minimum in each row, separates optional expansion and links to the affected test IDs. Record unresolved limits explicitly. A candidate value remains a proposal until reviewed.

## Priority feasibility tasks

- T01 — Completed the [repository review](progress/SESSION-LOG.md#s001) against the published concept.
- T02 — Define the [first operating profile](#first-milestone) and separate required performance from expansion options.
- T03 — Collect ADC and DAC filter and serial timing data from manufacturers. Calculate local latency across rates and modes.
- T04 — Compare a dedicated SuperSpeed USB peripheral with a Linux USB gadget. Check driver compatibility, licensing and isochronous endpoint limits.
- T05 — Derive FPGA operations per frame, data rates, deadlines, numeric precision, memory and pin needs under worst-case load.
- T06 — Compare processors and Wi-Fi modules for access point support. Prototype independent monitor streaming and reconnection.
- T07 — Review clocks, power, reset behavior, failure handling and the physical separation of analog and digital circuits.

## From requirements to prototypes

Start [R03 and R05](research/README.md) with source comparisons while T02 is open. Use the reviewed profile for final bandwidth and timing estimates in T03–T05. Review T06 and T07 together for failure modes that could interrupt local sound. Record the resulting [architecture decisions](decisions/README.md) and link each proposed prototype to its [tests](validation/TEST-PLAN.md).
