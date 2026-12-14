# Development roadmap

[Mixer overview](../README.md) · [Engineering handbook](README.md) · [Current progress](progress/STATUS.md) · [Development log](progress/SESSION-LOG.md)

Start with a walkthrough of the [standard mixer concept](architecture/PRODUCT-CONCEPT.md). Review the panels, external connections and power arrangement for a real event before agreeing on a minimum operating profile. The initial release needs the empty motherboard slot, its physical and power reservations and full operation without FLEX Monitor. The [optional kit](#optional-flex-monitor) follows the standard mixer. A phase closes when the [status page](progress/STATUS.md) links to evidence for its exit criteria.

| Phase | Work | Exit gate | State |
|---|---|---|---|
| 00 | Project origin and concept capture | Charter, initial requirements, status and research backlog recorded | Baseline published, owner review pending |
| 01 | Requirements and reference research | Confirm priority features, performance targets and reference evidence; identify open constraints | NEXT |
| 02 | Architecture and feasibility | Review enclosure and panel concepts alongside converter timing, FPGA workload, USB, networking and source availability | OPEN |
| 03 | Independent subsystem prototypes | Analog, FPGA, USB and networking demonstrate defined critical functions, including a two-box chain with one PC interface | OPEN |
| 04 | Integrated engineering prototype | Simultaneous live mixing, USB and network Main playback with an empty slot. Verify clock, reset and fault isolation. | OPEN |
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
| What can the engineer listen to? | Verify Main L/R only on the mixer jack and phone or PC. Check network playback without a TX card while the band uses wired outputs. |

This milestone is complete when one reviewed profile identifies the required minimum in each row, separates optional expansion and links to the affected test IDs. Record unresolved limits explicitly. A candidate value remains a proposal until reviewed.

## Priority feasibility tasks

- T01 — Completed the [repository review](progress/SESSION-LOG.md#s001) against the published concept.
- T02 — Use the [patch planner](architecture/patch-planner.html) for the 6/6 starting map and a mixed-row show. Review the [changeover procedure](architecture/PRODUCT-CONCEPT.md#assign-a-socket) and verify one physical position in both directions on both plug types under V18 before duplicating it. Record the [first operating profile](#first-milestone).
- T03 — Collect ADC and DAC filter and serial timing data from manufacturers. Calculate local latency across rates and modes.
- T04 — Compare a dedicated SuperSpeed USB peripheral with a Linux USB gadget. Check native stereo, ASIO licensing and isochronous endpoint limits. Evaluate the [single USB-C port](decisions/ADR-004.md) for simultaneous charging and audio. Verify [power margin](research/POWER.md#usb-charging-budget), both cable orientations and PD role refusal under [V22](validation/TEST-PLAN.md#v22-usb-audio-and-charging).
- T05 — Derive FPGA operations per frame, data rates, deadlines, numeric precision, memory and pin needs under worst-case load.
- T06 — Check wired Ethernet control, hotspot access and network Main L/R playback while USB-C streams to the PC. Run the [empty-slot tests](validation/TEST-PLAN.md#v19-standard-mixer-with-empty-slot) without the optional kit.
- T07 — Complete the [power budget and supply comparison](research/POWER.md). Review clocks, reset behavior, failure handling and the physical separation of analog and digital circuits.
- T08 — Test the [compact UCS case](decisions/ADR-008.md) with the [print sheets](architecture/visuals/mockup-a4.pdf) and real connectors. Check panel grooves, tray retention, loaded depth, cooling and weight. Check the FLEX cover, internal clearance and antenna access with a volume model. Record V11 and V19 before releasing cutouts.
- T09 — Identify tools, dependencies and redistribution terms for each subsystem. Plan the [source and build check](validation/TEST-PLAN.md) before selecting dependencies that could prevent a public build.
- T10 — Prototype [two linked mixers](architecture/LINKED-MIXERS.md) with one control view and one recording device. Test the master USB path and control LAN separately. Verify clock alignment and link failure before progressing to three and six units. Study the Ethernet PC audio mode separately.

## From requirements to prototypes

Start [R03 and R05](research/README.md) with source comparisons while T02 is open. Use the reviewed profile for final bandwidth and timing estimates in T03–T05. Review T06 and T07 together for failure modes that could interrupt local sound. Record the resulting [architecture decisions](decisions/README.md) and link each proposed prototype to its [tests](validation/TEST-PLAN.md).

## Optional FLEX Monitor

The [kit concept](architecture/WIRELESS-MONITORING.md) has a separate release. Only the reservation and empty-slot verification belong to the initial mixer. Stop or revise the accessory if the [feasibility targets](research/WIRELESS-FEASIBILITY.md) cannot be met.

| Stage | Evidence needed before advancing |
| --- | --- |
| 1 · Reserve the interface | Document the motherboard slot, clearance, power headroom, RF separation and front antenna access. |
| 2 · Complete the standard mixer | Verify full wired operation, USB, Wi-Fi, Ethernet, Main playback and linking with all slots empty. |
| 3 · Evaluate two nRF54L15 development kits | Verify clocks, DMA, radio timings and continuous audio handling. |
| 4 · Sustain stereo PCM | Compare 24-bit and dithered 16-bit at 48 kHz with overhead and recovery included. |
| 5 · Evaluate nRF21540 | Compare the bare radio and FEM for signal quality, power, timing and range. |
| 6 · Validate wireless transport | Measure latency, synchronization and losses under interference. Prioritize continuity. |
| 7 · Evaluate DAC and headphones | Check TAD5212 delay, load performance, noise, limiter and mute behaviour. |
| 8 · Validate receiver power | Measure runtime, charging, temperature and power states with candidate cells. |
| 9 · Develop the removable TX | Review part selection, keyed connector, shielding, antenna and power-off installation. |
| 10 · Develop the wearable RX | Check fit, controls, clip, battery, range feedback and comfort. |
| 11 · Qualify the kit | Complete [V16, V20 and V21](validation/TEST-PLAN.md#flex-monitor-validation), RF, EMC, battery, audio quality and applicable compliance reviews. |
| 12 · Release the option | Publish measured limits, supported regions, installation guide, matching sources and compatibility information separately. |
