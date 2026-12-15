# Phase 7 · Integrated mixer

[Project](../projects/ise/system.xise) · [Clock and register map](INTEGRATION-INTERFACE.md) · [Timing revision regression](../reports/implementation/S028T-regression.json) · [Baseline timing](../reports/audit/baseline-timing.json) · [Commands](../README.md#reproduce-the-integrated-console)

**Integration exercised in simulation. Implementation timing failed.** No hardware clock or shipping rate is approved. The first [resource and timing review](FPGA-RESOURCE-BUDGET.md#integrated-timing-before-the-audit-repairs) pairs the pre-audit design with its own 29-bench regression. The [screening budget](../reports/audit/baseline-limits.json) requires matching RTL digests. The revised queue, metering and direction guard change resource use and require another implementation.

## Capture and fault replays on V and W

[Revision V](FPGA-INTERFACES.md#recording-after-a-new-grant) suppresses old USB samples after a new grant. [Revision W](INTEGRATION-INTERFACE.md#if-a-flex-controller-state-is-corrupted) adds containment for an unused FLEX state. In the [six-mixer line test](../reports/audit/full-line-W.json) only the system top hash changed from [the V run](../reports/audit/full-line-V.json). The Verilator replay used PC indices 0, 2 and 5 at 48, 96 and 192 kHz. All nine cases completed 312 checks apiece with an observed peak of 616 cycles. Icarus repeated index 2 at 192 kHz. This fixture uses idealized shared clocks. It exercises ordinary operation with the guard present. The separate [injection tests](../reports/audit/flex-containment-W.json) exercise the fault itself.

## USB acquisition on revision U

[U simulation](../audit/README.md#usb-acquisition-on-u) preserves the 34 bench results and eleven traces from T. The six-box [line test](../reports/audit/full-line-U.json) still peaks at 616 cycles across nine rate and PC combinations. The separate [stage test](../experiments/main_pair/README.md#usb-during-startup) verifies startup ownership with playback already active. A complete empty scan is required before fallback USB. No implementation or clock result for T applies to this change.

## What the engineer can test

The simulator models one box with twelve independent mono strips and fourteen physical output positions. The first twelve positions follow the FLEX direction mask. The last two serve Main L/R. Each [input strip](MONO-INPUTS.md) has separate coefficients, eight parametric bands, cut filters and dynamics state. The mono bench checks independent settings, live updates and gain reduction. The integration stress test uses unity processing to expose sample and channel mistakes. The user interface must generate bounded steps for continuous movement. The hardware accepts a complete bank per live step.

A [two-box run](../simulation/system/tb_linked.v) instantiates two complete systems. A supplies the timing identity. B serves the computer. Each Main L receives A's microphone and each Main R receives B's. A host sample arriving at B crosses the link to FLEX 7 on A. FLEX 8 plays local USB only at B. The test checks both Main records, the network return sample, USB ownership, selected Ethernet capture bytes and packet length over the final six frames per rate. The two simulated boards use an ideal shared tick with behavioral serial clocks. The [forwarding-only test](../simulation/system/tb_chain.v) covers two directions and every leader position using the forwarding paths. The [complete six-box simulation](../reports/audit/full-line-Q.json) exercises three PC locations at three rates with a constant clock leader at block 2. It ran on the later revision with LINK grants at phase 472. That study includes the 50-point observer in every mixer and concurrent USB, control, audio and scene updates. One case was repeated in Icarus.

## Scope by revision

| Reference | Verified scope | Remaining work |
| --- | --- | --- |
| [Initial integration](../reports/implementation/S028-regression.json) | ISim and Icarus agree on 29 benches. XST, translation, MAP and routing completed. | [62,904 setup failures and 260 additional hold findings](../reports/audit/baseline-timing.json). |
| [Repair checkpoint I](../reports/implementation/S028I-regression.json) | ISim 14.7 and Icarus agreed on all 34 benches including FLEX, meters, larger playout storage and the management deadline fix. All 151 source digests match [961d8b9](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/961d8b9/fpga). | Predates persistent bridge counters, the phase-472 LINK grant and history prefetch. Simulation only. |
| [After functional repairs](../reports/audit/regression-Q.json) | 34 Icarus benches, including interrupted frames, guarded FLEX changes, 256-deep network reordering and meter readback. | Full implementation and physical tests still required for these changes. |
| [Timing revision T](../reports/implementation/S028T-regression.json) | Both simulators agree across 34 benches and 11 traces. The counters, phase-472 grant, prefetch and queue validity changes are included. | [Frozen sources](../audit/README.md#timing-revision-t) differ from the current offline policy. Logical agreement does not qualify the FPGA clock. |
| [Extended run](../reports/audit/soak.json) | 8,192 simulated samples and 49,008 mixer checks on an earlier guarded revision. | The test duration at 192 kHz is about 43 ms. Sustained stage operation remains untested. |

The general-purpose fabric can represent more sources and buses than the issued top. In the integrated map, Main L/R and enabled FLEX outputs can carry different sends. The issued system has no separate output EQ or dynamics chain and no processed multichannel record return. A [separate Main L/R experiment](../experiments/main_pair/README.md) passed 768 stereo frames in two simulators. It does not implement the requested [single group master](../../docs/architecture/LINKED-MIXERS.md#one-console-for-the-entire-line) inside the system. NETWORK recording uses aligned raw FLEX positions. USB carries only the local raw channels. The optional wireless engineer receiver and Main-only monitoring endpoints need their own external implementation. No group bus, insert, processed recorder or high-rate USB endpoint can be inferred from spare IDs alone.

## Rate and load

A [separate six-versus-eight-band experiment](EQ-SCHEDULE-STUDY.md) recovered 24 clocks at the mixer by capturing results earlier with all eight bands. Its trace matched across six boxes. The table below remains the schedule of the actual implementation.

The [system bench](../simulation/system/tb_system.v) compares every published DAC frame to a Python oracle and verifies the serial words available after pipeline fill. A 6/6 mask exercises input muting, six enabled output positions and two Main feeds. All twelve mono engines start each frame. A pair of 72-channel streams shares NETWORK with one minimum management frame per sample. This stress rate tests scheduling. A real supervisor need not generate that traffic. USB input, capture and the routed return play concurrently. There are 20 frames per rate. During the second frame a complete second route table is uploaded. The left Main changes polarity, and FLEX 7/8 switch from USB to NETWORK over 16 samples. The two streams use different data so summing or bypassing either one would fail.

| Rate | Short interval at 125 MHz | Steady completion | Peak completion | Remaining clocks in transition | Peak share |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 48 kHz | 2,604 | 432 | 616 | 1,988 | 23.7% |
| 96 kHz | 1,302 | 432 | 616 | 686 | 47.3% |
| 192 kHz | 651 | 432 | 616 | 35 | 94.6% |

The issued graph limit is 184 clocks per pass. Fourteen buses use 98 clocks of overhead, leaving **86 weighted terms**. The 180 input IDs are source addresses. They are independent of this term count. The same cap applies at each rate. Supplying more terms requires a different admitted schedule and verification. The peak includes both passes. At 125 MHz, completing in 616 clocks would take 4.928 µs. Publication waits for the next sample tick and for serial output buffering. This time excludes conversion, link alignment and host buffers. See the [latency ledger](../../docs/architecture/LATENCY-BUDGET.md). A 192 kHz frame has little scheduling reserve even at the target clock.

## Failure and ownership checks

- [Fresh recording after permission changes](FPGA-INTERFACES.md#recording-after-a-new-grant) covers an idealized digital boundary. V passed the six-box handoff test at 48 and 96 kHz with all USB controllers connected. Real USB endpoints and host-side queue retirement remain open.
- [Gateway](../reports/implementation/S027B-gateway.json) exercises eleven PC locations across two, three and six units. With a competing PC, damaged grant, disconnect and reconnect, no two grants were in use at once. The longest waits observed in the three test arrangements were 10, 10 and 14 rounds. These counts start with a live session signal. They exclude link negotiation, discovery and computer driver startup.
- [Group](../simulation/system/tb_group.v) moves the connection between two units during local audio, changes the return data, checks both attached USB gates, retains the same elected timing ID and then times out on heartbeat loss. A separate [MAC check](../simulation/system/tb_network.v) verifies management receive and transmit while network audio is disabled.
- [Guard](../simulation/system/tb_guard.v) forces an early tick during processing, checks that incomplete frames cannot publish and verifies the 64-valid-sample meter tag. The [history guard](../simulation/unit/tb_history.v) checks a separate optional memory adapter against starvation, stale generations, invalid addresses and late returns. It falls back to dry data. It is outside the integrated resource count.
- The [topology monitor](../rtl/betty_link/management/line_map.v) scans one neighbour per clock. The gateway receives a [separate grant window](BETTY-LINK-PROTOCOL.md#measured-transport-window) on the existing LINK byte lanes.
- The [direction test](INTEGRATION-INTERFACE.md#changing-flex-direction-while-powered) changes the FLEX map during a running 96 kHz stream. It checks each assignment and both Main sends. It covers only digital gates. The independent controller and analog approval are still required.

## Clock-domain review

| Crossing | Mechanism in this design | Still required |
| --- | --- | --- |
| Converter and USB serial domains to and from core | Four dual-clock FIFOs, eight complete frames each, Gray pointers, two register synchronizers, common asynchronous clear with per-domain synchronous release | Constrain Gray skew and data settling, review post-route synchronizer placement and clock-stop recovery |
| Serial fault events | Sticky flags and [synchronized event toggles](CLOCK-ARCHITECTURE.md#cumulative-event-crossing) for cumulative counts | Prove clear behaviour and worst reset sequence on real clocks |
| System clock and host control | Register writes, tick and heartbeat are synchronous in the fixture | Add a real CPU adapter and a coherent multiword mailbox |
| Ethernet and two LINK directions | Synchronous byte interfaces | Add PHY adapters, independent clock recovery, elastic buffering, timestamp offsets and external delays |
| Optional memory | Isolated tagged transaction test only | Verify arbitration, refresh and burst deadlines if fitted |

There are no timing exceptions hiding cross-domain paths here. Independent PERIOD checks do not bound asynchronous paths, clock jitter, board I/O, metastability or analog switch safety. The group assumes valid, consistently assigned block numbers, common epoch, decoded topology and PC session status. The control supervisor must implement those services. No real connector, computer driver, six-box acoustical test or bitstream was involved.

## Revision T implementation

The [complete Icarus run](../reports/audit/regression-T.json) passes all 34 benches on the timing-focused changes. [Six full systems](../reports/audit/full-line-T.json) passed 2,808 Verilator checks plus 312 Icarus checks for the highest-rate middle-gateway case. All nine scenarios retain the 616-clock peak. The [targeted checks](../reports/audit/changes-T.json) include two simulators, 126 rank and slot combinations, 344,736 forwarded and presented word comparisons, two history wraps per configuration and 256 reset writes. The repeated flight sweep retained all three rate limits.

| Routed baseline observation | Change | Invariant |
| --- | --- | --- |
| Broad combinational LINK address and history write | Register reverse rank. Fetch historical host and local words two clocks before dispatch. Write history from the outgoing record one clock after dispatch. | Topology must be stable before map release. The tick latches the frame tag and dispatch is three clocks later. Current rank-zero samples bypass storage. Same-frame delivery bypasses the delayed history write. |
| Strip parameter bank in gain logic | Load all thirteen words into a shadow shift register and transfer the complete image on bank activation. Form upper and lower gain choices in phase 5, compare the measured level in phase 7 and select in phase 8. | A bad address invalidates the transaction. Pending freezes its shadow. No parameter change is visible before activation. Gain timing and the detector equation are unchanged. |
| Session and role chain in the RAM enable | Clear the validity bitmap and playback state on loss of service. Permit speculative memory writes while invalid. | No previous slot is readable until a fresh accepted packet replaces both data and timestamp. Memory contents are not erased. |

The [paired cost comparison](FPGA-RESOURCE-BUDGET.md#timing-focused-revision) measures generic synthesis changes. ISE is configured to permit placement-driven register duplication on the system target and to retain the timing interaction report. The [three clock periods](../constraints/ise/system.ucf) are unchanged. The [revised MAP](FPGA-RESOURCE-BUDGET.md#map-comparison-of-the-two-integrated-revisions) occupies 25,354 slices with 79,184 LUTs. The completed run routed every connection. Core setup worsened from −3.517 ns to −5.741 ns and the route has 15 core hold failures. Review the clock constraints and largest path groups before the next RTL trial. The result reflects both the RTL edits and the placement options. [Completed timing review](FPGA-RESOURCE-BUDGET.md#completed-route-on-revision-t).
