# BETTY FPGA engineering audit

[Review index](#review-index) · [Priority list](FPGA-CONCERNS-TRACKER.md) · [Validation](FPGA-VALIDATION-REPORT.md) · [Implementation](../rtl/top/betty_system.v)

## Baseline and method

The review starts at [a8a760f](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/a8a760f), after S027E and before closing Phase 7. The release gate remains open. Existing [dual-simulator evidence](../reports/implementation/S028-regression.json) includes the role test recorded separately on the same design. The [fresh Icarus run](../reports/audit/baseline-recheck.json) checks the unmodified checkout against those records. Every PASS line, vector digest and exported queue or timing trace must agree. The directed interruption test below was added after establishing the existing test set.

## What reaches the chip study

The [hierarchy and source digests](../reports/audit/baseline-structure.json) cover every Verilog module in the baseline RTL tree. The 30 source files in the implementation manifest match the ISE project. Yosys found 43 module types in the tree and elaborated 33 types with 202 instances including the top. Counts below come from that elaboration and the [regression](../reports/implementation/S028-regression.json). System XST completed on the common design. A leaf in the elaborated tree can still lose unused logic during synthesis. Physical testing and production approval are outstanding for **every** row.

| Subsystem | Highest demonstrated scope at intake | Boundary or discrepancy |
| --- | --- | --- |
| Twelve mono strips | Unit and integrated simulation, XST | Each has a bank, twelve biquad jobs, one dynamics path and one output stage. The unused right leg and external key are tied low. No shared stereo detector. |
| Fabric and Main | Unit and integrated simulation, XST | One MAC, fourteen published rows, two-pass fades. The isolated example scene with extra buses and taps exceeds the top-level map. |
| Timing and metering | Integrated simulation, XST | Thirteen peak/RMS instances include twelve internal detectors. Only one outputs display statistics. |
| Serial interfaces | Unit and integrated simulation, XST | Two serial ports and four dual-clock FIFOs. Converter attached and master inputs are fixed. USB uses local slots 0–11. Last four input slots are discarded on each port. |
| Link | Unit and integrated simulation, XST | Two directional paths with two TX and two RX codecs. Eleven gateway positions across three line lengths. Two complete mixers share an ideal test clock. Neighbor advertisements are supplied by a fixture. |
| PC network | Unit, integration and local UDP simulation, XST | One MAC pair, packet encoder and playback queue. The byte bus ends before RGMII. No independent receive clock, ARP responder, management transport or ASIO driver in this design. |
| External memory | Isolated test | The history guard is outside the system. No controller instantiated. |
| Alternative DSP | Isolated studies | Probes, foundations, standalone sample gain, gain ramp, mix MAC, FIR, biquad and filter wrapper are outside this top. The mono pipeline instantiates the shared dot-product implementation directly. |
| Physical supervision | Proposed | Power-up muting, voltage detection, watchdogs and converter clock control depend on independent board circuitry. |

### Independent structural checks

Yosys 0.33 passed hierarchy and structural checks after deferring parameter elaboration. Verilator 5.020 reported 128 warnings. The [machine inventory](../reports/audit/baseline-structure.json) includes categories, grounded ports and omitted outputs. Six mixed reset warnings concern asynchronous assertion with synchronous local gating. The nine narrowing diagnostics include logical tests of vectors, bounded interpolation sums and the management length after its 256-byte limit. Inspect extensions at arithmetic boundaries against the signed model. An empty lint error list cannot establish metastability safety. No latch was reported in the interim ISE map.

Independent Yosys xc7 mapping retains hierarchy. The following counts sum direct primitives across the indicated instances, excluding children. They help locate expensive logic. Yosys does not reproduce XST packing.

| Block | Instances | LUT primitives | FF primitives | DSP48 | Principal cost |
| --- | ---: | ---: | ---: | ---: | --- |
| Link forwarding | 2 | 15,150 | 7,468 | 0 | Wide history, injection and selection |
| Link receive | 2 | 11,160 | 5,506 | 0 | Frame storage, validation and zero gating |
| Strip control | 12 | 12,924 | 12,168 | 0 | Independent parameter banks and range checks |
| Dynamics | 12 | 12,120 | 7,476 | 60 | Detector, table interpolation and ceiling |
| Mixer control | 1 | 7,120 | 5,439 | 1 | Parallel-to-serial source walk and publication |
| EQ dot product | 12 | 6,528 | 5,544 | 48 | Four partial products per lane |
| Strip output | 12 | 216 | 804 | 72 | Gain and wet/dry blends |

First optimize the wide LINK capture and duplicated control decode if final resource measurements warrant it. Reducing the band count would preserve most of those costs. The complete direct-cell breakdown, including LUT RAM, carry chains and block RAM, is in the [structure report](../reports/audit/baseline-structure.json).

## Reproduced failures

The [interruption test](../simulation/system/tb_interrupted.v) sends a single nonzero source to both Mains and every FLEX row, then withdraws that source on an early tick. The original design failed 235 of 245 offsets. The first failure occurred after eight intervening cycles. Main returned hex 123456 with ready asserted. A separate reset and 13-row upload added one failure for a total of 236. The earlier guard test interrupted a busy mixer after launch, leaving a gap before launch. [Reproduction instructions](../audit/README.md).

## Issue register

P0 covers potential unsafe operation, feedback or audio corruption. P1 can prevent the required workload or reliability. P2 affects quality, diagnostics or maintenance. P3 identifies future improvements. Effort estimates refer to engineering work before board qualification. S means up to two engineering days, M means three to ten, L means more than ten. Link targets pin the original source lines.

### B01

**P0 · Frame loader · An interrupted load can replay missing audio**

Confirmed defect at [betty_fabric.v L91](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/top/betty_fabric.v#L91). Valid bits survive until normal end of pass. Clock 8 was the first stale Main sample in 245 replacement trials. The new input was absent.

- Clear source validity and suppress coincident launches at each sample boundary.
- Sweep all load edges, lose the ADC and check the first replacement frame.
- Effort S · Depends on Fabric, scheduler.
- Resolved · The [revised test](../reports/audit/repairs.json) passed all 245 offsets on Icarus. The sample boundary clears validity during loading and suppresses a simultaneous launch. A busy graph drains with publication inhibited.

### B02

**P0 · FLEX · Direction writes bypass any mute handshake**

Architectural risk at [betty_system.v L90](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/top/betty_system.v#L90). Writing control word zero changes digital masks at once. The old 26-change bench expects immediate enable. Queued samples, phantom discharge and physical isolation can outlast that write.

- Use a muted boundary transaction with explicit independent controller approval. Keep analog switches fail-safe.
- Exercise reject, delayed acknowledgment, clock loss and recovery. Measure actual voltage and mute externally before release.
- Effort L · Depends on MCU, board interlocks.
- Missing validation · The [guarded transaction](INTEGRATION-INTERFACE.md#changing-flex-direction-while-powered) now requires two acknowledgments and applies the new mask on a sample boundary. [Simulation](../reports/audit/repairs.json) covers ramps, stalls and invalid replies. Physical sense, switch control and a trusted adapter remain open.

### B33

**P0 · FLEX supervisor · Malformed local observations could authorize a change**

The [original offline policy](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/580d2b4/fpga/reference_models/flex_policy.py#L90-L111) treated nonempty strings as true. At the first isolation checkpoint, a receipt containing `inhibited="false"` produced the write word `0x5100103e`. A missing idle status also raised a type error without latching the inhibit request. A controller following that example could advance a direction change without evidence that the output was muted.

- Require exact boolean observations, integer identity fields, two matching 32-bit transaction reads, a 32-bit status and finite integer watchdog times. Reject malformed startup data before arming.
- [Change one field at a time](../tests/regression/test_flex_policy.py) across startup, idle, request and all approval stages. Attempt a valid retry after each runtime fault and require a persistent inhibit. Replay valid and stale records across token wrap.
- Effort S · Depends on B02, a trusted local source and a monotonic watchdog.
- Resolved · The [controller model replay](../reports/audit/flex-proof-U.json) rejects all 414 malformed examples. The 12,291 RTL snapshots and the previous 12,506 rejection trials still agree. This correction covers the reference policy. A real supervisor must default to mute before initialization and enforce independent readback. Physical switching remains open under B02.

### B10

**P0 · Feedback · Local ordering cannot see loops through a PC or another device**

Architectural risk at [route_table.v L28](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/routing/route_table.v#L28). Rows can only reference earlier buses. A controller could still send a recorded return back into its source and cause runaway gain.

- Validate the complete graph, owners and returns before uploading. Isolate deliberate delay feedback.
- Reject cross-unit, host and effects cycles, test valid mix-minus and bounded gain.
- Effort M · Depends on Global map, session service.
- Architectural risk · The [offline compiler](../reference_models/control.py) now rejects declared external cycles, endpoint collisions and unsafe headroom. [Control cases](../tests/regression/test_control.py) cover USB, Ethernet, send/return and multi-box paths. Actual controller enforcement and undeclared signals remain open.

### B37

**P0 · Scene supervisor · False confirmation could authorize the wrong routing graph**

The [previous reference model](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/5fafad5/fpga/reference_models/scene_session.py#L81-L200) copied the direction masks, then read the original object a second time to obtain recipients. A consumed iterator produced an empty release and an empty readback could advance generation. Invalidation during receipt or report collection could be overwritten, and matching numeric aliases could pass receipt comparison. An interrupted read could leave the session released. A later edit could therefore be checked against a graph the mixers never applied.

A separate [mixer test](../audit/scene_ready.v) found the expected generation, completed scheduling and zero misses on all twelve missing-strip cases. The [mixer status](../rtl/mixer/system_mixer.v#L163) also reported which strips had actually loaded. The old reader ignored those bits and accepted every silent Main L.

- Keep one validated roster. Check exact integer writes, bound the receipt count and serialize the final state change with watchdog invalidation. Require all nonzero processed sources in the compiled graph to have loaded.
- [Nine controller tests](../reports/audit/scene-authority-B37.json) failed against the old model and passed with the [updated controller](../reference_models/scene_session.py). [Both HDL simulators](../reports/audit/scene-ready-B37.json) agreed on 25 post-fade cases. See the [test procedure](../audit/README.md#scene-authority-and-strip-readiness).
- Effort M · Depends on trustworthy device observations, an exclusive writer, bounded transport and B30.
- Resolved for the reference model. The check detects missing configuration after delivery. It cannot prove preset identity, prevent exposure during the fade or withdraw an in-flight commit. A real controller must hold affected outputs inhibited until verified.

### B36

**P0 · Feedback · A return ID could describe two different graph nodes**

Confirmed defect in the [original controller model](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/42270d9/fpga/reference_models/control.py#L181-L218). Python accepted `66.0` in the set of available integer slots. Formatting that value generated `record/66.0`, so monitoring `record/66` back to `net/66` escaped cycle detection. A misspelled socket could similarly disconnect the model from the declared wiring.

- Require integer slot IDs and validate the direction, spelling and range of every structured endpoint before building either scene graph.
- [Compare both compilers](../audit/route_endpoints.py) on all 72 positions, including physical cables, DAW returns and live fades. [Check rejected staging](../tests/regression/test_scene_session.py) and verify that valid mixes retain both contributions.
- Effort S · Depends on B10, B25 and accurate external path declarations.
- Resolved · The [reference model comparison](../reports/audit/route-endpoints.json) rejected 724 malformed declarations formerly accepted, with the same words for all 144 valid cases. Undeclared wiring, ambiguous external equipment names and enforcement by real firmware remain open under B10.

### B03

**P1 · Routing · An incomplete scene can permanently silence the mixer**

Confirmed defect at [route_table.v L31](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/routing/route_table.v#L31). A 13-row first scene was accepted although the DAC publisher requires all 14 rows. Future uploads must preserve the first length. Reserved sources are also addressable.

- Enforce integrated dimensions and valid source IDs before accepting the bank.
- Reject incomplete and oversized uploads, preserve the active bank, retain generic fabric capacity.
- Effort S · Depends on Scene compiler.
- Resolved · The integrated map now requires exactly fourteen closed rows at commit and rejects reserved source IDs. The [directed test](../reports/audit/repairs.json) rejects thirteen rows and the generic 64-row fixture still passes.

### B35

**P1 · Verification · A conflicting TRCE summary could report zero total negative slack**

The [earlier reader](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/9ed1daf/fpga/audit/timing.py#L120-L174) accepted a synthetic zero-error summary pasted into a copy of the failed system report. The detailed groups still counted 62,904 core and 260 unconstrained errors. The reader returned zero total negative slack alongside a failed internal period flag. The stored historical reports were unchanged.

- Compare the XST, MAP and PAR design names and the target part across all four reports. Match each PAR row pair to its TRCE period. Require one consistent summary and add the error counts across all reported groups.
- Exercise a clean internal result, an unconstrained hold failure and conflicting or missing data. Recheck the original integrated failure and strip pass. Keep the external timing gate open.
- Effort S · Depends on the ISE 14.7 text format. Same-part reports still require source and run provenance.
- Resolved · [Regression cases](../tests/regression/test_timing_consistency.py) challenge the [reader](../audit/timing.py). The original integrated result reproduces [63,164 errors](../reports/audit/baseline-timing.json). An incomplete run cannot supply a timing result. Physical timing remains under B04.

### B04

**P1 · Timing · Integrated clock closure and timing coverage**

Missing validation at [system.ucf L3](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/constraints/ise/system.ucf#L3). The 8 ns core and two 20 ns serial periods cover internal paths only. XST predicts 6.470 ns. Historical +0.099/+0.010 ns belongs to a different top.

- Analyze placed routing, worst setup and hold, CDC, load, reset and external delays.
- Review TRCE and PAR at each implemented revision. Check schedule at 100, 125 and 150 MHz separately.
- Effort L · Depends on ISE, board delays.
- Confirmed limitation · [Revision T](FPGA-RESOURCE-BUDGET.md#completed-route-on-revision-t) routes every connection and fails 125 MHz setup and hold. The setup deficit is dominated by routing delay, led by map service and sample dispatch. External timing and CDC remain open.

### B05

**P1 · Domain crossings · Asynchronous queues lack physical skew bounds**

Missing validation at [frame_fifo.v L19](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/synchronization/frame_fifo.v#L19). Gray pointers use two-stage synchronizers. Storage data is read in the other domain. A behavioral pass cannot bound pointer or bundled-data delay, recovery or metastability.

- Constrain and inspect implemented crossings with valid clock sources and external timing.
- Post-route Gray skew, synchronizer placement, reset release, clock loss and soak checks.
- Effort L · Depends on Clock plan, PCB.
- Missing validation · [Timing coverage](FPGA-RESOURCE-BUDGET.md#unconstrained-coverage) found 260 unconstrained hold findings. The worst sampled paths terminate at FIFO pointer synchronizers. The [digital queue proof](CLOCK-ARCHITECTURE.md#queue-behavior-with-independent-clocks) covers ordering, occupancy, stalls and reset. Real domain relationships, maximum delays, skew and reset release remain open.

### B06

**P1 · Link timing · Physical sample clock discipline is external**

Missing implementation at [link_sync.v L32](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/synchronization/link_sync.v#L32). A bounded trim command and heartbeat lease exist. A common tick drives linked fixtures. Independent converters would drift without feedback.

- Model both offset signs and require an adjustable clock, holdover and resynchronization.
- Measure rate, phase and slips after leader loss and across five hops.
- Effort L · Depends on Oscillator, link time stamps.
- Missing implementation · [Dual simulation](CLOCK-ARCHITECTURE.md#frequency-offset-experiment) shows loss of lock in 24/24 stale-feedback cases. A modeled pre-lock enables sustained operation in the same grid. Physical clock control and delay compensation remain external.

### B07

**P1 · Configuration · Profile and role fields are direct writes**

Confirmed limitation at [betty_system.v L89](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/top/betty_system.v#L89). A multiword address, rate or epoch change can straddle live traffic. Code 3 is outside the supported rate set. The top accepts it.

- Guard active profiles, reject reserved fields and specify a muted reset and re-arm sequence.
- Switch every rate pair, repeat or interrupt commands, verify owner and epoch isolation.
- Effort M · Depends on Supervisor.
- Confirmed limitation · [Cold restart model](CLOCK-ARCHITECTURE.md#restart-across-sample-rates) tests 24 complete and 192 interrupted changes. The integrated rate is locked while live. Actual PLL, USB, lease and multiword supervision still need implementation.

### B08

**P1 · Endpoint · Playback reorders four device samples**

Confirmed limitation at [playout.v L17](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/ethernet/playout.v#L17). Only tags zero through three ahead of cursor are admissible. A PC cannot use that as a deep jitter buffer. Late packets cause zero output.

- Separate host scheduling from device playout, test deeper admission and pacing.
- Sweep queue depth, loss, reordering and positive and negative clock drift.
- Effort L · Depends on Host peer, BRAM.
- Missing validation · [The 256-frame integrated window](FPGA-INTERFACES.md#queue-sizing-and-pacing) passed the direct reorder and rollover test. A scheduled host model sweeps six ring sizes and six frequency offsets. A real network, paced driver, recovery fade and ASRC remain open.

### B09

**P1 · Management · One management frame up to 256 bytes**

Confirmed limitation at [mac_tx.v L20](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/ethernet/mac_tx.v#L20). The MAC reserves audio time. Longer or concurrent management frames are discarded or refused. Management handoff, neighbor resolution and update transport remain external.

- Define admission, backpressure and a bounded transport, then stress management bursts.
- Check both directions under full audio, long frames and blocked consumers.
- Effort M · Depends on management bus, MAC.
- Confirmed limitation · [Priority and mailbox test](../reports/audit/network.json) prevents a stuck 192 kHz TX mailbox by rejecting oversize bodies. Full-size management packets, authentication, update service and the management transport are still outside the design.

### B11

**P1 · Link topology · Supervisor must authorize unique logical slots and leases**

Confirmed limitation at [system_group.v L43](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/betty_link/management/system_group.v#L43). Hardware checks neighbor IDs. Slot and output ownership are supplied independently. OR combining branches requires distinct or identical contributions.

- Reject conflicting claims and stale epochs, withdraw on unsafe topology.
- Exercise duplicate IDs, slot conflict, mid-chain removal, reconnect and grants at every position.
- Effort M · Depends on Discovery service, link adapter.
- Confirmed limitation · [Controller tests](BETTY-LINK-PROTOCOL.md#admission-before-map-activation) reject split rosters and conflicting ownership. The live hardware still trusts its supervisor and discovery is external. [Startup with active USB sources](../experiments/main_pair/README.md#usb-during-startup) exposed one or two idle-leader words before a remote PC grant in T. [B32](#b32) addresses that cold start. Keep host returns inhibited through acquisition and check for fresh data before release.

### B32

**P1 · USB ownership · Timing leader can pass local audio before a remote PC request arrives**

In revision T, [gateway.v L110](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/7b3ffe8/fpga/rtl/betty_link/management/gateway.v#L110-L113) used an empty grant to authorize idle USB immediately. The leader could therefore send another machine's audio to a live monitor. In the [six-unit stage](../experiments/main_pair/README.md#usb-during-startup), the PC had requested service from the start. Box 3 still drove nine unintended FLEX 8 words across three rates.

- Require valid reports from every configured branch before accepting an empty request set. Preserve the message format. A relay with missing evidence withholds its report toward the opposite end.
- [Exercise every leader and PC position](../audit/idle_scan.v), no PC, lost messages, damaged CRCs and reconnect. Check serial audio with USB active on all boxes.
- Effort S · Depends on B11, synchronized sample ticks, trusted neighbor counts and consistent relay behavior.
- Resolved · Revision U passes the [cold-start matrix](../reports/audit/idle-scan-U.txt), [270 complete-system startups](FPGA-VALIDATION-REPORT.md#every-leader-and-pc-position) and [combined stage](../reports/audit/main-stage-U.json) in simulation. No unintended USB word appeared. Scope excludes a PC joining an active show, stale samples downstream, mixed relay versions and physical mute. [U hierarchy](../reports/audit/structure-U.json) shows 123 LUTs and 79 flip-flops directly in the gateway, against 85 and 76 for [T](../reports/audit/structure-T.json) with the same Yosys flow. Timing is unverified for U.

### B34

**P1 · USB capture · Freshness across controller reconnection**

The [earlier design](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/9ed1daf/fpga/rtl/top/betty_system.v#L80-L84) fed the latest converter read directly to the USB bridge. The converter continued through disconnect. At the tested phase, [reconnecting at tick 20](../reports/audit/usb-resume-U.json) put ADC frame 19 into recording frame 22. The next recording frame carried a sample acquired across the boundary.

- Revision V withholds recording until converter backlog and the frame in progress have passed. The [formal check](../reports/audit/capture-proof-V.json) assumes the sampled FIFO depth includes all old writes and at most one additional serial frame is in progress.
- Verify actual USB endpoint data after permission loss, clock drift, rate changes, short attachment pulses, host queue retention and reset. A controller session change must be visible to the FPGA. No previous-session audio may reach a new recording.
- Effort M · Depends on controller firmware, converter and host timing.
- Missing validation · [Pin simulations](FPGA-INTERFACES.md#recording-after-a-new-grant) include phase and FIFO depth sweeps and six-box handoffs. Actual endpoint and driver queues remain unverified.

### B38

**P1 · NETWORK playback · A packet could cross a service interruption**

On [W](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/06087d49f23e81b50af06e9ade1f926a68b6a16cba7b24b4fa02664507322a10/fpga/rtl/top/betty_network.v#L47-L51), an inactive session cleared the queue while the parser continued assembling audio. Reopening service before the queue write could admit that packet to the new session, including into a musician's monitor send. The [comparison](FPGA-INTERFACES.md#network-playback-during-a-handoff) reproduced this at every preamble, payload, FCS and validation position before the write.

- Keep the [frame and validation permissions](../rtl/ethernet/mac_rx.v) separate. Continue accepting management while audio is withdrawn. Require service for arrival timestamp publication and retain the existing queue reset.
- Check withdrawal and acquisition at every edge, clean recovery, management contents, playback data, status and the [acceptance invariant](../reports/audit/network-grant-proof-X.json). Repeat against physical session changes when a controller exists.
- Effort S · Depends on sampled carrier, gateway grant and host session. The supervisor must also change generation for a different session.
- Resolved · X rejects the interrupted frame at the synchronous receive boundary. An old packet delivered wholly within a later grant still requires generation control. Capture, physical timing and host queue behaviour are outside this result.

### B39

**P1 · LINK map · Generation rollover could acknowledge an inactive map**

The [previous lease](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/51d2077/fpga/rtl/betty_link/management/map_lease.v#L17-L35) accepted a staged map before a session was assigned. After 65,535 orderly installations the next 16-bit number was zero. The lease acknowledged both commands and reported application. The [group controller](../rtl/betty_link/management/system_group.v#L43-L49) treats zero as inactive, so the line could lose service on an apparently successful change.

- Reject zero epoch and generation on stage and activation. Preserve the previous map on rejection and require coordinated epoch renewal at the limit.
- Repeat the [full sequence](../audit/map_limit.v), reject the old epoch after renewal, restart at map 1 and withdraw service on lost topology. Prove that application cannot publish zero after reset.
- Effort S · Depends on stable roster, unique session allocation, clock alignment and controller coordination.
- Resolved · [Y simulation and induction](../reports/audit/map-limit-Y.json) cover the local lease. Group restart and actual discovery authority still depend on [B11](#b11).

### B12

**P1 · Computer I/O · Synchronous byte and serial interfaces end before the connectors**

Missing implementation at [betty_system.v L61](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/top/betty_system.v#L61). No RGMII, MDIO, PHY driver, UAC2 controller firmware or host soundcard driver is present. PC service is a synchronous input.

- Derive interfaces, buffer limits and device ownership before component selection.
- Use physical traffic and USB traces, clock offsets and real DAWs for qualification.
- Effort L · Depends on PHY, MCU, host.
- Missing implementation · [Phase 9](HARDWARE-REQUIREMENTS.md) budgets DMA, controller reservoirs and clock domains. The physical adapters and host driver remain absent.

### B13

**P1 · Scheduling · Heaviest workloads have separate fixtures**

Missing validation at [system_mixer.v L50](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/mixer/system_mixer.v#L50). The 616-cycle peak combines two route passes with active serial and Ethernet. A separate fixture covers two linked systems. Combined worst-case margin is unknown.

- Add observability and a full-load system stress test including concurrent writes and faults.
- Measure processing high-water mark and verify every emitted sample or diagnosed loss.
- Effort L · Depends on Full top, independent oracle.
- Missing validation · [Six-box results](../reports/audit/line-dsp-T.json) match all 49,248 strip results at 616 peak clocks across three rates and three gateway positions. The [sustained run](../reports/audit/soak-T.json) and [all PC and leader positions](../reports/audit/roster-T.json) are separate. Physical timing, independent clocks and optional memory effects remain open.

### B14

**P2 · Precision · Low frequency high-Q error at 192 kHz**

Confirmed limitation at [strip_eq.v L30](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/dsp/filters/strip_eq.v#L30). A narrow 23.1 Hz cut produced 0.13107 dB worst grid error at the feasibility rate. A stable pole pair alone does not guarantee fidelity.

- Verify quantized poles and response, bound the permitted profile and measure live edits.
- Compare floating, fixed and HDL, check long tails, clipping and impulse behavior.
- Effort M · Depends on EQ compiler.
- Confirmed limitation · [Impulse and noise](../reports/audio_quality/README.md) quantify a representative chain. The [continuous response check](FIXED-POINT-STRATEGY.md#checking-a-whole-eq-curve) flags eight individual 192 kHz cases at 0.05 dB. Repeated narrow cuts exceed that target at all three rates. The optional screen does not improve the coefficient precision.

### B15

**P2 · Dynamics · Several detectors share one attenuation envelope**

Confirmed limitation at [linked_dynamics.v L156](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/dsp/dynamics/linked_dynamics.v#L156). Gate, dual curves and de-esser share timing. RMS AGC and peak ALC select a mode. The key input is tied low. The ceiling only limits processed samples.

- Measure combined transfer and time constants, prohibit unavailable controls.
- Sweep rate, level and attack, release and hold. Test silence, transients and bypass.
- Effort M · Depends on Control model.
- Confirmed limitation · [Dynamics tests](DSP-ENGINE.md#mono-dynamics-measurements) confirm detector timing and a reconstructed peak above the ceiling. Expose the shared timing explicitly.

### B16

**P2 · Metering · Only Main L has an integrated peak and RMS display**

Missing implementation at [system_mixer.v L74](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/mixer/system_mixer.v#L74). The strip exposes applied gain. There is no complete per-stage meter bank, and FIFO faults are sticky bits. Operators cannot localize overloads.

- Measure independent stages with decimated readout and add fault counters.
- Compare known amplitudes, negative full scale, clipping and reset under load.
- Effort M · Depends on Mixer readout, control budget.
- Confirmed limitation · [Meter-bank tests](../reports/audit/meters.json) and the [readout](INTEGRATION-INTERFACE.md#meter-readout) now cover 50 points, applied gain and gate, automatic-gain and limiter status. The observer finishes in 250 clocks. Display polling may skip windows. No dedicated raw ADC overrange or compressor-only gain measurement.

### B17

**P2 · Memory · Optional history guard is separate from the live datapath**

Missing validation at [history_guard.v L4](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/memory/history_guard.v#L4). A tagged fallback test exists. It does not include a DDR PHY, arbitration, refresh or concurrent bursts.

- Model latency, capacity and contention before sizing a controller.
- Inject failed initialization, stale replies, refresh, read errors and timeouts.
- Effort M · Depends on Effects profiles, MIG.
- Confirmed limitation · [Storage experiments](MEMORY-ARCHITECTURE.md#optional-storage-experiment) now cover concurrent tagged reads and writes, stalls and fallbacks. The model is separate from the integrated core. Exact MIG validation and physical calibration remain open.

### B18

**P2 · Coverage · Validation index stops at Phase 6**

Documentation inconsistency at [FPGA-VALIDATION-REPORT.md L3](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/docs/FPGA-VALIDATION-REPORT.md#L3). The repository also contains mono, group, role and full-system results. Counting the old stereo test as a production strip would misstate capability.

- Publish a source-indexed dashboard and separate evidence layers.
- Reproduce the regression, cross-check manifests and review evidence against each claim.
- Effort S · Depends on Revision hashes.
- Resolved · The [dashboard](FPGA-VALIDATION-REPORT.md#engineering-dashboard) and [coverage matrix](FPGA-TEST-PLAN.md#functional-coverage-and-remaining-cases) now index the actual revisions and missing cases. This closes the documentation gap only.

### B19

**P3 · Effects · No optional insert engine at the integrated top**

Future improvement at [system_mixer.v L50](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/mixer/system_mixer.v#L50). Returning optional signals consumes stream IDs, routes, arithmetic and storage. Static capacity alone does not demonstrate real-time operation.

- Measure isolated effects and admit combinations against explicit limits.
- Compare quality, bandwidth, delay and overcommit rejection for each rate.
- Effort L · Depends on Mandatory gate.
- Future improvement · [Phase 8](PHASE-8-RESULTS.md) exercised 57 reference trials, nine patch checks and a separate 264-job integer engine. Whole effects, routing ports and complete cost and timing are open.

### B20

**P3 · Portability · Vendor and ASIC signoff boundaries need definition**

Future improvement at [frame_fifo.v L4](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/a8a760f31d58fa4fc52d79d57e768100fdf1a9ef3ec54454872bae06faedf435/fpga/rtl/synchronization/frame_fifo.v#L4). Generic RTL contains FPGA placement hints and inferred memories. Device-fit results cannot predict standard-cell layout.

- Inventory licenses, perform generic synthesis and isolate technology wrappers.
- Review inferred state, memory contracts and future library and timing requirements.
- Effort M · Depends on IP review, technology libraries.
- Future improvement · [Portability study](ASIC-MIGRATION-STRATEGY.md) measured six generic tops and reviewed the license boundary. Macro integration, timing, manufacturing tests and silicon IP rights are open.

### B21

**P1 · Management · An admitted frame can never launch**

Confirmed defect at the [original MAC guard](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/d91ee1e0cf19509130cb0cd19bb14df513cf90f728893e98f9ed470457fda3fc/fpga/rtl/ethernet/mac_tx.v#L31). A 256-byte body remained queued across twelve 192 kHz frames, blocking later messages. The 72-slot audio packet still began at index 160 each time. This issue is distinct from the larger missing management transport in B09.

- Bound admitted management length by the guaranteed remaining time. Drop through the end of an excess frame, increment one counter and retain audio priority.
- Re-run with a 256-byte first frame followed by eight minimum bodies at each rate and check exact launch, progress and counts.
- Effort S · Depends on the BP1 packet cost and core frequency.
- Resolved · [Priority test](../simulation/unit/tb_priority.v) delivered 36 audio and 26 management frames with one diagnosed rejection in [Icarus](../reports/audit/network.json). Fixed bounds require requalification for any new format or clock.

### B22

**P1 · Live EQ updates · Stable presets can create a large transient**

Confirmed limitation at the [retained-state swap](../rtl/dsp/dynamics/strip_bank.v#L101). In [Verilator](../reports/audio_quality/edits.json), an immediate large coefficient jump drove a 0.06 FS signal to 14.96 FS internally at 192 kHz and engaged output limiting. The register checks validate the destination poles and cannot infer the previous filter energy.

- Use the [control planner](../reference_models/eq_update.py) for small, serialized gestures. Clear state under fade for preset changes and recover a known active bank after a failed transaction.
- Validate coefficient range, retained histories, peak levels and limiter activity on cascades with asynchronous control and program material.
- Effort M · Depends on controller integration and listening tests.
- Confirmed limitation · [Three-rate tests](MONO-INPUTS.md#live-edit-limits) show both mitigations in isolation. Direct low-level writes are still possible.

### B23

**P2 · Audio interface · Sticky flags hide repeated losses**

Confirmed limitation at [the earlier bridge](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/08768f2392c09a7d31341a9cd2b179dc0ee58484b923d3c9f9a0299388938596/fpga/rtl/audio_interfaces/audio_bridge.v#L51). A single overflow and a prolonged burst produced the same flag. Disconnecting also erased the history. Service diagnostics could miss a recurring fault.

- Keep saturating counts for individual queue transactions and malformed framing across detaches.
- Compare to independent event counts, exercise register reads and check each event crossing structurally. Verify the real serial clock bounds and synchronizer implementation separately.
- Effort S · Depends on clock rates and control readback.
- Resolved · [Seven digital tests](../reports/audit/diagnostics.json) passed and [the new crossing review](CLOCK-ARCHITECTURE.md#cumulative-event-crossing) found all six event pairs. B05 still applies to physical timing.

### B24

**P1 · LINK framing · Adjacent windows restrict propagation time**

Confirmed limitation at the [gateway phase comparison](../rtl/betty_link/management/gateway.v#L106). The [original simultaneous audio and grant test](../reports/audit/flight.json) lost audio past 22 cycles of inserted delay. A valid delayed audio tail can be decoded in the control window, interrupting monitoring or routing.

- Move the grant later while reserving time before the shortest tick. Budget the entire physical adapter path.
- Sweep both directions at every rate, include six-box traffic and measure actual skew and delay over cables.
- Effort M · Depends on physical adapters and common clock alignment.
- Missing validation · [Measured window](BETTY-LINK-PROTOCOL.md#measured-transport-window) improved to 134 cycles in synchronous simulation. Variable and asymmetric physical delay remain open.

### B25

**P0 · Crossfade · Two individually valid presets can close an external loop**

Confirmed limitation in [static admission](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/4201bbf/fpga/reference_models/control.py#L84). The original checker saw only one preset. Both halves of a declared feedback loop can conduct during a fade and drive the outputs into clipping. This is a demonstrated graph error. No acoustic or electrical experiment was performed.

- Model distinct old and new row dependencies plus common output interpolation, and reject the combined cycle.
- Verify independent static acceptance, rejection of the live pair, disconnection, legal host handoff and private earlier rows.
- Effort M · Depends on the supervisor knowing actual wiring and the active preset.
- Missing validation · The [three transition tests](AUDIO-FABRIC.md#check-the-fade-as-a-separate-graph) pass. The [reference session](../reference_models/scene_session.py) blocked all 846 risky changes in a [sweep of 5,213 pairs](AUDIO-FABRIC.md#checking-a-live-preset-change). Forcing a blocked change into [two simulated mixers](AUDIO-FABRIC.md#two-mixers-feeding-each-other) clipped five samples even with both commits delivered. Actual controller enforcement remains open, with B10 covering unknown external connections.

### B26

**P1 · Board fit · A count of pad sites cannot qualify the board**

The [prototype interface](../rtl/top/betty_system.v#L5) exposes internal control and byte buses. Using auto-placed I/O as a board plan risks incompatible rails, unavailable byte lanes, lost recovery access or insufficient power during boot.

- Validate interface adapters, shared banks, boot, rails and cooling before selection.
- Run package, memory, clock-region and switching checks with actual adapters. Test startup, interrupted updates, worst activity and thermal corners.
- Effort L · Depends on B04, B05, B12, selected interface profiles and the board team.
- Missing validation · [Phase 9](PHASE-9-RESULTS.md) tests reservations and five conflict cases. Real layout, peak current and system timing remain open.

### B27

**P2 · Fault recovery · Invalid FLEX encoding and queued audio**

The [earlier guard](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/2a7e5d3/fpga/rtl/top/betty_system.v#L207) used seven states. [Injection at idle](../reports/audit/flex-proof-U.json) left gain at 32 for 65 ticks in the unused eighth encoding. That state is unreachable after a legal reset in the proved binary transition model. Under corruption it could leave the previous route audible indefinitely.

- W [inhibits new local samples](../rtl/top/betty_system.v#L62-L79) and [latches a fault](../rtl/top/betty_system.v#L231-L238). Direction stays fixed. Reset is required. A frame already on the serial pins may still finish. The supervisor must inhibit independently and verify the hardware state before recovery.
- [Proof](../reports/audit/flex-proof-W.json) and [RTL and independent xc7 injection](../reports/audit/flex-containment-W.json) cover encoding 7. Verify licensed mapping, token freshness, controller timeouts and physical mute with nonempty queues. Exercise upsets into valid states and the separate [meter scan](../rtl/dsp/analysis/meter_bank.v#L48).
- Effort M · Depends on B02, converter timing and a supervisor independent of this logic.
- Missing validation · [Test boundary](INTEGRATION-INTERFACE.md#if-a-flex-controller-state-is-corrupted). No board or placed fault test.

### B28

**P1 · LINK admission · A record can arrive late even when the average rate fits**

The [former compiler](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/2eeeb8eb830c9129f44cbc5a8ebb0dfb17774f01ef2fcf962ef0f75e1b1a8b79/fpga/reference_models/control.py#L133) accepted 614.4 Mbit/s raw at every sample rate. Audio takes 4,231.771 ns on that wire. The nominal record takes 2,600 ns and the [measured timing revision](../reports/audit/transport.json) permits only 1,072 ns extra. A late record can erase remote audio or invalidate the lease.

- Check both receive windows and the average budget in the offline compiler.
- [Compiler tests](../tests/regression/test_control.py) exercise a one-nanosecond step around each limiting record. Repeat [transport admission](../audit/transport.py) if lengths or clock phase change.
- Effort S · Depends on B24 and the timing revision.
- Resolved · Scope is the offline calculation. The on-device supervisor, physical adapter measurements and jitter margin remain open.

### B29

**P0 · Feedback · Standalone recording was assigned to the remembered LINK block**

The [original admission code](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/dff75cf38203e9e2e6dde041449f66a48211cd5b1a2ae775da2eb28f985dd9b5/fpga/reference_models/control.py#L211) used the logical socket number as the NETWORK capture position in every configuration. [The mixer](../rtl/top/betty_system.v#L123) puts standalone inputs in the first twelve words. A mixer retaining block 5 could monitor NETWORK capture 0 through Main L back into its own first input. The offline validator saw a connection from that input to capture 60, leaving the actual loop undetected.

- Preserve socket identity and derive the wire index from the active topology. Recompile after a change between standalone and group operation.
- Reproduce with all six saved blocks. Compare actual transmitted words, both scene modes, linked mapping, USB and an open cable control.
- Effort S · Depends on B10 and a current topology description.
- Resolved · The [before and after cases](../reports/audit/standalone.json) check the offline calculation. A controller must still supply correct connections and apply the policy before writing a scene. Physical and undeclared feedback remain within B10 and B25.

### B31

**P1 · Group Main · The operator has one master but hardware still sums per unit**

The [linked mixer requirement](../../docs/architecture/LINKED-MIXERS.md#one-console-for-the-entire-line) calls for one stereo master with independent input controls across units. The [mixer](../rtl/mixer/system_mixer.v#L74) schedules fourteen local rows in 184 clocks per pass. Each full stereo input needs up to two terms. Seventy-two panned inputs plus twelve silent rows would cost 156 terms against the limit of 86. LINK carries raw inputs and assigned playback slots. A receiver cannot infer another mixer's processed output from their raw sample and meter values.

- Compare aligned stereo contributions from each box with sending independently processed sources. Allocate headroom before summing, a common frame identifier and clock, a unique owner for final dynamics, and a transport budget for Main-only monitoring. Avoid mixing a source twice during reconfiguration.
- Exercise asymmetric patches, equal socket numbers, 72 inputs, antiphase, silent boxes, clock loss, missing members, delayed packets, PA failover, PC movement and staggered commits. Require independent inhibition for output reassignment. Check gain and propagation delay against a reference for every output.
- Effort L · Depends on LINK capacity, the [Main pair](../experiments/main_pair/README.md), scene coordination and routed timing.
- Missing implementation · The [experimental two-way links](../experiments/main_pair/README.md#one-to-six-boxes-on-two-byte-links) deliver aligned partial sums for all 21 owner placements in simulation. An [experimental six-box top](../experiments/main_pair/README.md#six-boxes-with-processed-audio-at-the-dac) also delivers a processed pair to the selected DAC with 42 or 72 live inputs under ideal clocks. The [W candidate](../experiments/main_pair/README.md#one-main-pair-with-a-fixed-pa-owner) adds an upload path and an independent synthesis comparison. The existing top still lacks group Main, coordinated scene and PA handoff, and PHONES distribution.

### B30

**P1 · Scene activation · A shared target time cannot ensure that every unit commits**

Each [route table](../rtl/routing/route_table.v#L68) can arm a local bank. At the [activation edge](../rtl/routing/route_table.v#L79), a mixer with a pending request switches. A peer that missed its commit has no request and continues the previous scene. In the [six-mixer simulation](../reports/audit/scene-commit.json), 62 nonempty proper subsets of the six command recipients produced mixed generations. All six old generations persisted in the all-lost case. No local deadline fault was necessary. Mismatched routing and polarity can continue after a fade.

- Use a single authority. Validate all old and new paths simultaneously before issuing any stage write. Require every adapter to acknowledge the complete ordered upload before releasing any commits. If simultaneous switching is necessary, keep the affected paths inhibited independently through verification.
- Exercise each delivery subset, stale approvals, frame and generation wrap, interrupted control, bad readback and recovery. Test a real supervisor and check the physical outputs before releasing inhibit.
- Effort L · Depends on B02, B10, B25, a bounded command path and independent watchdogs.
- Confirmed limitation · The [reference session](../reference_models/scene_session.py) detects every incomplete release in the [test](../audit/scene_commit.v). It cannot revoke a delivered commit or drive an independent mute. No atomic multi-box activation guarantee is available.

## RTL quality on the timing revision

[Source inventory and warning locations](../reports/audit/quality.json) · [Elaboration](../reports/audit/structure-T.json) · [Seven rounding proofs](../reports/audit/round-sat.json) · [Portability and licensing](ASIC-MIGRATION-STRATEGY.md)

The reviewed timing revision has 40 RTL files, 45 module declarations and 35 module types instantiated under `betty_system`. The remaining ten are three probes, filter_dot, gain_ramp, history_guard, mix_mac, sample_gain, stream_biquad and stream_fir. These are retained for narrower tests or optional experiments. Do not count them as live features. The twelve repeated strips intentionally hold separate state. Constant right and external-key inputs on the instantiated mono variants allow unused stereo logic to be optimized away. Do not use the historical stereo regression to claim shared detectors on the current part.

| Check | Finding and disposition |
| --- | --- |
| Synthesis discipline | [Structural checks](../audit/structure.sh) lower processes, optimize and require Yosys check to pass. No latch type, unresolved module or conflicting driver was reported in that elaboration. [The scanner](../audit/quality.py) records 55 edge-triggered blocks and one combinational block. The CRC loop and helper functions use blocking temporaries. Clocked state updates use nonblocking assignments. No BLKSEQ or BLKANDNBLK diagnostic appeared. Review races at the interfaces again if strobes move. |
| Width growth | 74 WIDTHEXPAND warnings include unsized address and loop constants, packet sums, shifts and signed threshold comparisons. Rounding sign extension is covered exhaustively for all seven live formats. Retain signed casts and explicit range checks on gain products. The remaining extensions need reviewed bounds for any change in channel count, width or rate. A lint count alone cannot rule out a signedness error. |
| Width loss | Six of ten WIDTHTRUNC sites use logical negation of a vector to mean zero. Two in [dynamics](../rtl/dsp/dynamics/linked_dynamics.v#L160) interpolate between 16-bit table values using an eight-bit fraction. The low 16 bits preserve the bounded integer result, including a negative delta. [MAC length](../rtl/ethernet/mac_rx.v#L95) subtracts 12 only for positions 72–268 on the accepted management path, giving 60–256 in nine bits. [Output indexing](../rtl/mixer/system_mixer.v#L136) uses a six-bit destination gated below 14. Preserve all guards. |
| Ports and dead code | Nine PINMISSING are unused outputs, including two filter clip flags and five converter bridge observations. The one empty positional pin is the unused right output of the mono strip. 21 unused-signal, five declaration-name and one shadowed-name warnings remain. Prefer named connections and expose the missing clip diagnostics before promising complete metering. No global warning suppression belongs in the build. |
| Reset and unknown state | Seven SYNCASYNCNET warnings are reset and clear nets. Follow the [CDC review](CLOCK-ARCHITECTURE.md). No initial block or readmem preload was detected. Coefficient RAM, history and statistics are deliberately not globally cleared. Require completed bank writes, fresh validity and first-window initialization. Test interrupted reset and arbitrary RAM contents. Two-state simulation cannot discharge this obligation. |
| State control | Twelve case statements include address decoders, held configuration states and scheduled pipeline slots. The MAC transmitter has a default return. Sparse cycle cases in the strip use the phase counter. State upset recovery remains B27. Numeric phase, frame size, marker and slot constants are coupled to tests. Consolidate the encodings in a generated interface description with assertions before adding profiles. |
| Cost and portability | Review [the routed critical paths](../reports/audit/baseline-timing.json) independently of the [ABC depth and load study](ASIC-MIGRATION-STRATEGY.md). The core clock failed at baseline. Keep inferred memory collision behaviour, falling-edge transmit timing, synchronizer attributes and reset semantics under simulation and post-map checks. No production netlist equivalence result exists. |

The 128 warnings above are from Verilator 5.020 in 1364-2001 mode. Its reserved-word handling required substituting the identifier `mailbox` only in disposable lint copies. The Yosys, Icarus and ISE builds use the original names. See [reproduction commands](ASIC-MIGRATION-STRATEGY.md#experiment). The inventory records static Python imports and filename extensions in the FPGA tree. It does not audit the unrelated mechanical toolchain.

## Review index

This index links each engineering question to the evidence closest to it. The [implementation contracts](FPGA-ARCHITECTURE.md), [issue register](#issue-register) and [selection gate](FPGA-DEVELOPMENT-ROADMAP.md#hardware-selection-gate) have different purposes. A reviewed topic can still have an open implementation or validation requirement. Use the [dashboard](FPGA-VALIDATION-REPORT.md#engineering-dashboard) for the latest measured values.

### Design and audio

| ID | Evidence | Finding and remaining boundary |
| --- | --- | --- |
| 01 | [Device scope](FPGA-RESOURCE-BUDGET.md#selected-silicon) | ISE 14.7, Verilog-2001 and the industrial Artix-7 study target. No production pinout or programming image. |
| 02 | [Unmodified recheck](../reports/audit/baseline-recheck.json) | Preserve the original result and source identity before crediting a repair. |
| 03 | [Current hierarchy](../reports/audit/structure-T.json) and [integration](PHASE-7-RESULTS.md) | 206 instances under the top. Ten RTL module types are outside it. Physical endpoint wrappers remain open. |
| 04 | [Timing analysis](FPGA-RESOURCE-BUDGET.md) and [original endpoint totals](../reports/audit/baseline-endpoints.json) | Separate the old strip, integrated route, frequency screens and constraint coverage. B04 and B05 remain release gates. |
| 05 | [Subsystem counts](FPGA-RESOURCE-BUDGET.md#independent-subsystem-costs) and [XST comparison](../reports/audit/xst-comparison.json) | The memory change trades RAM blocks for distributed logic. Compare implementation stages separately. |
| 06 | [Control map](FEATURES.md) and [channel scope](MONO-INPUTS.md) | Twelve independent mono banks and eight adjustable bells plus cuts. Group edits in software. Several detector requests share one attenuation path within a strip. |
| 07 | [Widths and growth](FIXED-POINT-STRATEGY.md) and [rounding proofs](../reports/audit/round-sat.json) | Seven binary formats checked. These proofs do not guarantee unclipped peaks on arbitrary summed routes. |
| 08 | [Pole grid](../reports/audio_quality/stability.json), [cascade bounds](../reports/audio_quality/bell-bounds.json) and [edits](../reports/audio_quality/edits.json) | Reject unstable or unrepresentable coefficients. Static accuracy and retained filter energy need separate checks. B14 and B22. |
| 09 | [Dynamics measurements](DSP-ENGINE.md#mono-dynamics-measurements) | Test detector interactions, gate, envelope and automatic controls at each rate. A sample limiter does not measure intersample peaks. |
| 10 | [Digital audio measurements](../reports/audio_quality/README.md) and [repeat](../reports/audio_quality/numeric-T.json) | 405,441 integer comparisons plus independent floating and spectral tests. No converter, acoustic or analog noise claim. |
| 11 | [Live workload](../reports/audit/line-dsp-T.json) | 616 clocks at the observed peak. The 35-cycle 192 kHz remainder depends on actual 125 MHz operation. |
| 12 | [Matrix and job limits](AUDIO-FABRIC.md) | 180 source positions, 14 rows and 86 terms per pass. The larger standalone experiment cannot expand those limits. |
| 13 | [Controller graph tests](../tests/regression/test_control.py) | Validate both transition graphs including declared host and remote returns. [Standalone slot checks](../reports/audit/standalone.json) cover B29. [External address checks](../reports/audit/route-endpoints.json) cover B36. Undeclared acoustic or cable loops remain possible. |
| 14 | [Interrupted loads](../reports/audit/repairs.json) and [live changes](MONO-INPUTS.md#live-edit-limits) | [Partial commits](AUDIO-FABRIC.md#coordinated-scene-changes) can split a line. Scene authorization, coefficient motion and muted direction changes have different preconditions. Verify the supervisor separately. |

### Transport and synchronization

| ID | Evidence | Finding and remaining boundary |
| --- | --- | --- |
| 15 | [Record format](PHASE-5-RESULTS.md) and [membership policy](../reference_models/membership.py) | Versioning, CRC, sample position and leases are exercised. Discovery authority still resides outside the mixer. |
| 16 | [Per-segment accounting](../reports/audit/transport.json) | Fixed slots in each direction. Reject excessive serialization delay even when average bandwidth fits. B28. |
| 17 | [Flight sweep](../reports/audit/changes-T.json) and [alignment](PHASE-5-RESULTS.md#alignment-on-a-line) | Scheduled forwarding uses validated previous records. One sample per rank, five extra samples on the longest line. No unverified cut-through. |
| 18 | [Differential and PHY comparison](BETTY-LINK-PROTOCOL.md#record-deadlines-and-cable-direction) | Receiver window, voltage and clock constraints narrow the trials. Reach, BER, protection, isolation and EMC are untested. |
| 19 | [Topology cases](../tests/regression/test_membership.py) and [all stable role pairs](../reports/audit/roster-T.json) | Software checks the roster. Physical partitions need reliable absence reporting, clock recovery and renewed authority. |
| 20 | [Byte interfaces](FPGA-INTERFACES.md) and [UDP experiment](../reports/audit/network.json) | RTL packet and MAC logic plus a host peer. No physical network clock, interoperable driver or authenticated service tested. |
| 21 | [Receiver and queue tests](../reports/audit/regression-T.json) | 256-frame store. A capacity figure alone does not specify the playout target. |
| 22 | [Pacing model](../reports/audit/host-model.json) | Offset and queue experiments guide rate feedback. Require real timestamp and callback traces. |
| 23 | [Priority regression](../simulation/unit/tb_priority.v) | The 192 kHz path rejects an unsendable control body. A full management channel still needs transport engineering. |
| 24 | [Session and management contract](FPGA-INTERFACES.md#management-and-supervision) and [receive permission](#b38) | Verify lengths, sequence, ownership and resource limits. CRC alone supplies no authorization. |
| 25 | [Computer audio contract](FPGA-INTERFACES.md#computer-audio-contract) | BP1 represents 72 positions. Filter return slots before recording. Session negotiation and OS audio clients are pending. |
| 26 | [USB bridge](../rtl/audio_interfaces/audio_bridge.v) and [twelve-channel simulation](FPGA-INTERFACES.md#local-usb-admission) | The attached peripheral controller owns USB transactions. Only the serving box exposes its local interface to the PC during a group session. |
| 27 | [Endpoint budgets](../reports/audit/usb.json) | Keep twelve local slots per direction. Validate descriptors, feedback, rate limits and simultaneous traffic with actual devices. |
| 28 | [Crossing inventory](CLOCK-ARCHITECTURE.md#clock-crossing-inventory) and [event tests](../reports/audit/diagnostic-clocks.json) | FIFO logic and count transfer tested. Placement, skew and reset release remain open. |
| 29 | [Lock and offset work](CLOCK-ARCHITECTURE.md) | PC gateway and timing leader are separate roles. The physical adjustable reference remains a requirement. |
| 30 | [Restart checks](../reports/audit/restart.json) | Mute, drain, reset, reload and reprime for a new rate. A running profile cannot be changed by an ordinary scene write. |

### Storage, signal paths and supervision

| ID | Evidence | Finding and remaining boundary |
| --- | --- | --- |
| 31 | [Storage estimates](MEMORY-ARCHITECTURE.md#history-capacity) | Current dry mixer requires zero external RAM. Optional history size and service are workload dependent. |
| 32 | [Model and failures](../reports/audit/history.json) | Arbitration and stale responses are simulated. The history service remains outside the top. |
| 33 | [Memory controller boundary](MEMORY-ARCHITECTURE.md#ise-memory-controller-boundary) and [catalog](../reports/audit/mig-catalog.json) | Candidate interface only. No trained DDR, fitted controller or board timing. |
| 34 | [Meter snapshots](../reports/audit/meters.json) | 50 taps, 64-sample windows, 250 scan clocks. Polling can miss a snapshot. |
| 35 | [Algorithm trials](PHASE-8-RESULTS.md) | Nineteen isolated studies at three rates and nine patch checks. Zero optional effects are in the running mixer. |
| 36 | [Reference audio trials](../reports/audio_quality/S029.json) | Echo cancellation is sensitive to reference alignment. The offline examples cannot guarantee live separation or acoustic performance. |
| 37 | [Spectrum and workload studies](DSP-ENGINE.md) | Analysis competes for samples, memory and processing time. No live analyzer output is qualified. |
| 38 | [Latency ledger](../../docs/architecture/LATENCY-BUDGET.md) | Keep analog, serial, software and network contributions separate from the local digital measurement. |
| 39 | [Impulse replay](../reports/audit/latency-T.json) | Correct serial slot phase before comparing channel delays. Test real converter lane skew and host compensation later. |
| 40 | [Guard induction and injected states](../reports/audit/flex-proof-W.json) | Only one digital direction per socket. Real voltage, isolation, drain and external inhibit checks remain mandatory. B02 and B27. |
| 41 | [Failure matrix](FPGA-TEST-PLAN.md#failure-containment) | Keep healthy local paths running when peripherals fail. Stalled models do not establish recovery from an actual controller crash. |
| 42 | [Power-up and fallback](PHASE-9-RESULTS.md#boot-and-recovery) | Test cold and warm start, loss of power and rollback with independent mute. No preconfiguration behavior has been proven on hardware. |

### Verification and delivery

| ID | Evidence | Finding and remaining boundary |
| --- | --- | --- |
| 43 | [Oracle boundaries](FPGA-TEST-PLAN.md#functional-coverage-and-remaining-cases) | Floating, integer, simulator and proof results answer different questions. Agreement between two HDL simulators cannot detect a shared specification error. |
| 44 | [Machine inventory](../reports/audit/dashboard.json) | 24 bounded functions and named benches. No claim of exhaustive coverage. |
| 45 | [Sustained simulation](../reports/audit/soak-T.json) and [host stress](../reports/audit/host-model.json) | 8,192 full-system frames at 192 kHz represent about 42.7 ms. Accelerated event models cover different durations. No live-show endurance result. |
| 46 | [Paired 34-bench run](../reports/implementation/S028T-regression.json) and [six-box DSP](../reports/audit/line-dsp-T.json) | Check local, linked and duplex paths automatically. Missing output processing and host features cannot be credited as passing tests. |
| 47 | [Diagnostic tests](../reports/audit/diagnostics.json) and [registers](INTEGRATION-INTERFACE.md) | Count faults and detect missed work. Define polling and persistence across loss of service. |
| 48 | [Source review](#rtl-quality-on-the-timing-revision) and [lint inventory](../reports/audit/quality.json) | Check elaboration, widths, inferred storage, resets and unused ports. Preserve warning evidence. |
| 49 | [Dependency boundary](ASIC-MIGRATION-STRATEGY.md#source-and-licensing-boundary) | Keep vendor tools and generated core rights distinct from project RTL. Recheck distribution before adding any IP. |
| 50 | [Technology boundaries](ASIC-MIGRATION-STRATEGY.md#separation-by-function) | Preserve portable arithmetic. Requalify memory macros, PLLs, pads, clocks, reset and test access for each process. |
| 51 | [Programmable processing](ASIC-MIGRATION-STRATEGY.md#programmable-processing) | Use bounded tables and scheduling first. An instruction processor would need an execution bound and a verified isolation policy. |
| 52 | [Generic mapping](../reports/audit/portability.json) | Selected modules mapped without a foundry library. Silicon area, speed, power and signoff remain unknown. |
| 53 | [Component criteria](HARDWARE-REQUIREMENTS.md) | Use measured channel, traffic and latency budgets to compare candidates. Final selection is on hold. |
| 54 | [Package screen](../reports/audit/board.json) | Aggregate placement feasibility and negative checks. No approved pin assignments or production constraints. |
| 55 | [Detailed findings](#issue-register) | Each issue records its mechanism, evidence, next validation, dependencies, effort and disposition. |
| 56 | [Prioritized matrix](FPGA-CONCERNS-TRACKER.md) | Match each priority and disposition to the same finding. A narrow fix leaves related system gates open. |
| 57 | [Handbook entry](../README.md) | Use the topic pages for design choices and phase reports for historical measurements. |
| 58 | [Measured dashboard](FPGA-VALIDATION-REPORT.md#engineering-dashboard) | Trace capabilities and limits to specific builds. Unknown hardware values stay unqualified. |
| 59 | [Progress log](../../docs/progress/SESSION-LOG.md) and [reproduction guide](../audit/README.md) | Preserve intake, negative controls, repairs and retests as separate steps. |
| 60 | [Eighteen decision gates](FPGA-DEVELOPMENT-ROADMAP.md#hardware-selection-gate) | Physical timing, supervision, adapters and host operation remain blocking conditions. |
| 61 | [Next engineering work](FPGA-DEVELOPMENT-ROADMAP.md#next-work-package) | Protect the local signal path and preserve repeatable evidence through the next design change. |
