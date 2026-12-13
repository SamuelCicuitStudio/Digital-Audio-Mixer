# Development roadmap

[Mixer overview](../README.md) · [Engineering handbook](README.md) · [Current progress](progress/STATUS.md) · [Development log](progress/SESSION-LOG.md)

Start with a walkthrough of the [compact mixer and receiver concept](architecture/PRODUCT-CONCEPT.md). Review the panels, external connections and power arrangement for a real event before agreeing on a minimum operating profile. A phase closes when the [status page](progress/STATUS.md) links to evidence for its exit criteria.

| Phase | Work | Exit gate | State |
|---|---|---|---|
| 00 | Project origin and concept capture | Charter, initial requirements, status and research backlog recorded | Baseline published, owner review pending |
| 01 | Requirements and reference research | Confirm priority features, performance targets and reference evidence; identify open constraints | NEXT |
| 02 | Architecture and feasibility | Review enclosure and panel concepts alongside converter timing, FPGA workload, USB, networking and source availability | OPEN |
| 03 | Independent subsystem prototypes | Analog, FPGA, USB and networking demonstrate defined critical functions, including a two-box chain with one PC interface | OPEN |
| 04 | Integrated engineering prototype | Simultaneous live mixing, USB and remote listen; clock/reset/fault isolation validated | OPEN |
| 05 | Electronic and mechanical design | Review enclosure CAD, panels, board fit and cable access together with schematics, parts list, layout, signal and power integrity, cooling and manufacturability | OPEN |
| 06 | Bring-up and verification | Assembled prototype passes mechanical fit, audio, latency, USB, network and safety tests with recorded firmware and software revisions | OPEN |
| 07 | Product readiness | Verify compliance, production tests, service and recovery procedures, and a public release of matching editable sources, build instructions and notices | OPEN |

## First milestone

Walk through the [example patch list](architecture/PRODUCT-CONCEPT.md#example-patch-list) with a sound engineer's actual event in mind. Mark additions, changes and removals. Check freestanding and rack use. Keep example counts provisional until reviewed. Use the same simultaneous workload when estimating converter, power, processing and USB requirements.

| Question for T02 | What to capture in the [requirements](REQUIREMENTS.md) |
| --- | --- |
| What plugs into the mixer? | Record software direction and XLR or jack choice separately for each NCJ6FA-H. Count custom XLR output leads. Identify mic, line and send assignments separately from Main L/R. |
| How does the engineer carry and install it? | Unit and carry kit weight limits, 2U tray retention and loaded depth, stability, cable approach, visibility, cooling and access in both setups |
| How will it get power? | Available venue power, supply location, cable retention, simultaneous phantom demand, startup and behavior after power loss |
| What does each musician hear? | Count wired AUX mixes, stage monitors and in-ear amplifiers. Reserve one numbered output per mono mix and two per stereo mix. Main L/R has its own pair. |
| What must the engine process at once? | Active input channels, playback returns, mix buses and processing per channel |
| What goes to and from the computer? | Separate capture and playback counts for each proposed sample rate and format |
| What changes with linked mixers? | Combined input map, shared outputs, master USB path, independent control LAN, timing limits and link-loss behavior |
| What can the engineer listen to? | Verify Main L/R only on the mixer jack and phone or PC. Check the app-selected cue and range controls on the engineer’s wireless RX while the band uses wired outputs. |

This milestone is complete when one reviewed profile identifies the required minimum in each row, separates optional expansion and links to the affected test IDs. Record unresolved limits explicitly. A candidate value remains a proposal until reviewed.

## Priority feasibility tasks

- T01 — Completed the [repository review](progress/SESSION-LOG.md#s001) against the published concept.
- T02 — Use the [patch planner](architecture/patch-planner.html) for the 6/6 starting map and a mixed-row show. Review the [changeover procedure](architecture/PRODUCT-CONCEPT.md#assign-a-socket) and verify one physical position in both directions on both plug types under V18 before duplicating it. Record the [first operating profile](#first-milestone).
- T03 — Collect ADC and DAC filter and serial timing data from manufacturers. Calculate local latency across rates and modes.
- T04 — Compare a dedicated SuperSpeed USB peripheral with a Linux USB gadget. Check driver compatibility, licensing and isochronous endpoint limits.
- T05 — Derive FPGA operations per frame, data rates, deadlines, numeric precision, memory and pin needs under worst-case load.
- T06 — Test [separate Wi-Fi and RF monitor antennas](architecture/visuals/22-radio.svg) on a table and in a rack. Verify wired Ethernet control, hotspot access and the engineer’s wireless cue while USB-C streams to the PC. Check that the band’s wired mixes continue through RF loss.
- T07 — Complete the [power budget and supply comparison](research/POWER.md). Review clocks, reset behavior, failure handling and the physical separation of analog and digital circuits.
- T08 — Test the [compact UCS case](decisions/ADR-008.md) with the [print sheets](architecture/visuals/mockup-a4.pdf) and real connectors. Check panel grooves, tray retention, loaded depth, cooling and weight. Record V11 before releasing cutouts and V16 for receiver wear.
- T09 — Identify tools, dependencies and redistribution terms for each subsystem. Plan the [source and build check](validation/TEST-PLAN.md) before selecting dependencies that could prevent a public build.
- T10 — Prototype [two linked mixers](architecture/LINKED-MIXERS.md) with one control view and one recording device. Test the master USB path and control LAN separately. Verify clock alignment and link failure before progressing to three and six units. Study the Ethernet PC audio mode separately.

## From requirements to prototypes

Start [R03 and R05](research/README.md) with source comparisons while T02 is open. Use the reviewed profile for final bandwidth and timing estimates in T03–T05. Review T06 and T07 together for failure modes that could interrupt local sound. Record the resulting [architecture decisions](decisions/README.md) and link each proposed prototype to its [tests](validation/TEST-PLAN.md).
