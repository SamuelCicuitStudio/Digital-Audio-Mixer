# Integrated mixer · Control and signal map

**Live C1** · Use the [local build and supervisor protocol](LIVE-C1.md) for the original 95-pin run and [native host path](../../docs/architecture/HOST-TRANSPORT.md) for the current 96 SelectIO and six dedicated connections. The original wide internal interface remains the regression fixture for LINK and NETWORK traffic.

## FLEX playback and physical power

[AUX control](../experiments/aux_phones/README.md) adds page 0B when BETTY_AUX_PREVIEW is defined. The live C1 target includes it. The output guard requires renewed permission. Validate the proposed FLEX drivers and switching paths before using headphones.

One [switched IEC C14](../../docs/research/POWER.md#local-power-and-service) supplies each linked mixer. The FPGA has no mains control pins. AC-good reflects downstream DC. A qualifying USB-C source may power one standalone mixer only. LINK carries no power.

## AC input hold and P48 status

Here AC denotes the revision of the digital input guard. The guard has no connection to the mains inlets. [MAIN sheet 50](../../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=50) places the microphone supply and U82 requests outside the FPGA. Do not interpret a command acknowledgement as measured P48.

The [control plan](../../docs/architecture/CONTROL-PLAN.md) describes the proposed division of responsibility. Addresses `0A00` through `0A0B` correspond to FLEX 01 through 12. The [guard](../rtl/top/betty_system.v) controls digital source validity. Its feedback flags are assertions from a trusted supervisor. It cannot measure or energize a connector. There is no physical P48 enable output.

Write opcode in bits 31–24, the current 16-bit socket token in 23–8 and flags in 7–0. Read the same address across two rising core edges. Read bits 31–16 return the token. Bits 7 down to 0 report started, input direction, blocked, confirmed, intent, two muted boundaries, current hold and requested hold. Bits 15–8 are zero. The parallel pin adapter may add transport cycles.

| Op hex | Preconditions | Result |
| --- | --- | --- |
| 10 | Always accepted, even with an old token | Withdraw permission, request hold and advance token. Read the new token. Repeat when stable to recover from a blocked state. |
| 11 | Current nonzero token, stable input, held over two sample boundaries and flags 1F | Record intent. Do not show physical confirmation. |
| 12 | Current intent and flags 3F | Record verified feedback and refresh the lease. Contradictory feedback blocks the channel. |
| 13 | Held and stable, with confirmed intent and 3F, or no intent and 14 | Release the digital hold on a sample tick. Never infer analog readiness from the token. |

Flags 0–5 represent verified microphone mode, XLR, safe path, authorized compatible source, independent permission and measured presence respectively. Higher bits are reserved. The FPGA compares exact flag patterns. The supervisor must reject unknown sensor data, verify the physical mute and drain any old samples. It must issue OFF on recall or revocation, clear old commands on reset and enforce its own session identity. A saturated token prevents rearming until reset.

At 125 MHz an intent requires renewal within 100 ms. A gap of 4,095 core cycles without a tick also invalidates an active request. The hold applies on the next sample boundary. A stopped core cannot execute this policy. Retain the independent inhibit. Run `bash audit/input_guard.sh` from the FPGA directory to check the guard and the integrated source mask.

[System top](../rtl/top/betty_system.v) · [Mixer](../rtl/mixer/system_mixer.v) · [Group controller](../rtl/betty_link/management/system_group.v) · [Simulation](../simulation/system/tb_system.v)

## Timing ownership

One `tick` in the 125 MHz core domain announces the next frame. The external timing adapter owns tick generation, phase control and its relationship to the two serial clocks. Reset establishes time zero. The top latches that frame ID and advances the 64-bit count. Supply clock-synchronous control words, heartbeat, status and Ethernet bytes to this internal boundary. Resynchronize an asynchronous host before using this bus. There is no physical CPU bus or final pin map here.

### Source loading at each tick

**Current RTL** · The same masked inputs also supply local USB recording and the two LINK directions. The mixer can read either raw or processed local sources.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Two ADC TDM8 lanes"] --> B["12 direction masks"]
    B --> C["Raw input slots"]
    B --> D["12 independent<br/>mono strips"]
    C --> E["Source load"]
    D --> E
```

### Group and host sources

**Current RTL** · The gateway also captures the aligned LINK slots for NETWORK recording. NETWORK playback can enter the source bank directly or travel through reserved slots.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["LINK inputs<br/>and returns"] --> C["Source load"]
    B["Local USB and<br/>NETWORK playback"] --> C
```

### Publishing an output frame

**Current RTL** · The 50-point meter bank observes raw, post-EQ and processed inputs plus the fourteen physical output positions.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Source load"] --> B["Scheduled mix<br/>and scene blend"]
    B --> C["Complete frame latch"]
    C --> D["12 DAC slots<br/>plus Main L/R"]
    C --> E["50 meters"]
    F["Input taps"] --> E
```

### Frame schedule in core cycles

| Core edge relative to tick | Operation |
| ---: | --- |
| 0 | Enqueue prior completed DAC frame or zero. Dequeue ADC, USB and NETWORK playback. Capture local USB recording and queue NETWORK transmission from the prior capture bank. |
| 1 | Retain availability for this transaction. |
| 2–3 | Live C1 snapshots the qualified ADC words at 2 and starts twelve [mono strips](MONO-INPUTS.md) at 3. The original profile starts at 2. |
| 3 | Dispatch link records in both directions. |
| 6 | Latch standalone ADC channels or group-aligned capture for the next NETWORK tick. |
| 8 | Snapshot the frame sources. |
| 9–188 | Walk IDs 0–179. Omit invalid entries. |
| 201–203 | Receive results 199 clocks after acceptance and retain a separate completion flag per input. |
| 230–242 | Load twelve processed returns including per-source validity. |
| 244 | Trigger the fabric. Admit at most 184 clocks per pass. |
| 431 or 615 | Final publication edge for the maximum test scene in steady operation or while rendering two graphs. |

The period always includes the leading tick in the reserved count. Each scene costs its term count plus seven clocks per bus. A 14-bus scene may use 86 terms. A shorter scene returns earlier but still waits for the same output tick. Two passes are reserved during transitions. A busy fabric at the next tick cancels publication and skips the next job, so the bus cannot emit an unfinished frame. A new source sample must never replace a transaction in progress. The independent supervisor mute gates the DAC enqueue. Already queued frames and analog protection still require hardware supervision.

## Sample map

| Source | Signal | Policy |
| --- | --- | --- |
| 0–11 | Raw FLEX | Input mask and ADC frame valid |
| 12–23 | Processed FLEX | Same physical gate, plus completed strip |
| 24–35 | USB playback | Local enabled controller and valid frame |
| 36–107 | Aligned LINK slots | Six blocks of twelve. Mute invalid entries. |
| 108–179 | NETWORK playback | Master or standalone with valid packet |
| 180–191 | Reserved | Absent in this build |

The first fourteen bus rows are Main L, Main R, then FLEX 1–12. Gating occurs again at DAC assignment. DAC slots 0–11 are FLEX and slots 12–13 are Main. The live profile drives slots 14–15 from the private cue. The original profile fills them with zeros. On MAIN these two slots correspond to U33 OUT7/8 and feed the dedicated PHONES circuit. Confirm the converter setup before use. USB sends at most twelve local input slots plus four silent slots. Each input owns an independent EQ, dynamics envelope and limiter. The controller can group edits in software. External sidechain inputs are grounded in this integration profile. The standalone strip test covers external key control.

The fixed NETWORK profile carries 72 words per direction. In standalone mode only the first twelve capture slots can be nonzero. In a group the master publishes the aligned slot image. An assigned output slot may contain the master's playback return. The host must distinguish return slots from physical input recordings using the scene mask. Assign each logical slot to one unit and each network return to a physical output. Preserve the unit ID to slot mapping when reordering a chain. A sample number on the UDP header denotes the **transport tick**. The stored capture bank is one tick older, plus U−1 samples of alignment for a U-unit line. USB capture uses the previous input snapshot. Account for this fixed offset in later host compensation and analog tests.

## Commands

One `wr` pulse writes 32-bit `data` at the 16-bit `addr`. Read by holding the address across two rising edges and sampling `status`. Load rate, group enable, MAC, IP and transport generation before the first tick. Later profile changes require a coordinated stop, reset and reload. Only the direction mask has a live transaction. Group setup registers still require a quiescent map. The strip and routing banks implement shadow transactions separately. The supervisory controller owns physical direction sequencing and must validate any external control transport.

| Address, hex | Write |
| --- | --- |
| 0000 | Bits 11–0 FLEX inputs, 19–18 rate code 0/1/2, bit 20 linked mode. Reset to six inputs, six outputs, 96 kHz standalone. |
| 0001 | Input select mask for subsequent strip writes and commits. Bits 11–0 default to 0xFFF. |
| 0002 / 0003 | Target fabric sample low 32 bits and next 8-bit generation |
| 0004–0007 | Device MAC low word then high half, peer MAC low word then high half |
| 0008–000A | Device IPv4, peer IPv4, NETWORK generation |
| 000B | Per-input bypass in bits 11–0 |
| 000C | Acknowledge a FLEX handoff with the current transaction token. See below. |
| 0400–0648 | 585 ordered [mono strip words](MONO-INPUTS.md#programming-one-strip) |
| 0800 | Commit selected strips with a fade and history reset on replacement |
| 0801 | Commit a small live step at sample completion, preserving histories |
| 0900 / 0901 / 0902 | Begin route upload, write one [job](PHASE-3-RESULTS.md), commit digest |
| 0200 | Preferred master ID in high half, local unique ID in low half |
| 0201 | A and B neighbour counts in bits 2–0 and 6–4, logical slot block in 10–8 |
| 0202–0207 | Three words per port. Nearest ID in low half first. |
| 0208–020E | Epoch, command epoch, lock start low/high, activation sample low/high and requested map generation |
| 020F–0212 | Four exchange timestamps in order |
| 0213–0217 | Clear event flags, poll topology, arm lock, issue decoded map command in bits 2–0, submit timestamps |
| 0218–021A | 72 host return bits, low word first. Apply only to assigned outputs. |

The [group fixture](../simulation/system/tb_group.v) shows a complete transaction. Wait for stable IDs, set an epoch, stage and activate a map, arm a common future sample, then continue heartbeat and timestamp service. Quiesce the group before remapping. [Map zero and epoch zero are reserved](BETTY-LINK-PROTOCOL.md#renewing-a-map-at-the-generation-limit). A qualified map and lock enable gateway arbitration. Secondary USB and NETWORK audio remain disabled. There is no group discovery packet serializer in this build. A management adapter must supply decoded observations and transport the advertised paths and commands.

## Changing FLEX direction while powered

The low twelve bits of register 0000 form the direction mask. Bit zero is FLEX 01. A one admits the ADC sample and zeros that position’s DAC word. A zero suppresses the ADC slot and permits its assigned output. Main L/R remain separate. Preserve the sample rate and group fields when changing the mask. The [offline planner](../../docs/architecture/patch-planner.html) displays just the mask.

| Example | Mask | Inputs | FLEX outputs |
| --- | --- | ---: | ---: |
| RTL reset and original test starting point | 0x03F | 01–06 | 07–12 |
| Operator default written at boot | 0x0FF | 01–08 | 09–12 |
| Set 09 to input | 0x13F | 01–06 and 09 | 07–08 and 10–12 |
| Set 02 to output | 0x13D | 01 and 03–06 and 09 | 02 and 07–08 and 10–12 |

**Supervisor startup.** The [operator default](../../control-ui/README.md#mix-a-show) is eight inputs and four FLEX outputs. Keep the external paths inhibited. After reset write 0000 with direction mask 0x0FF, selected rate and linked bit **before** the first tick. For example, standalone 96 kHz is 0x000400FF. Read 000D to verify the active mask and profile. An unconfigured FPGA still resets to 0x03F. If the first tick arrives early, keep the external inhibit and perform a controlled recovery. Never assume that a requested mask is already active.

The [startup test](../audit/boot_profile.v) passed in Icarus and Verilator on 14 December 2026 for all three rate codes in both membership modes. An additional sweep restored all 4,096 FLEX masks for each of the six profiles, with 0–31 idle core cycles before the write. Both simulators checked the active summary before and after the first tick for 24,576 combinations. This verifies only the digital mask portion of [startup recall](../../docs/decisions/ADR-005.md#remembering-a-setup-after-power-loss). A matching-profile write coinciding with the first tick ramped toward silence and waited at state 3 with the previous mask. A late change of mode and rate was rejected. Run `bash audit/boot_profile.sh` in `fpga/`. The bench drives the original guard directly. The SPI adapter, boot clock gating, analog readiness, phantom control and physical readback still need implementation. The two socket edits above use the original 0x03F starting point.

**Runtime procedure.** The old direct-mask bench at [S028](../reports/implementation/S028-roles.json) records the original behavior. The [updated guard](../rtl/top/betty_system.v) reserves two acknowledgments for a trusted MCU adapter. This register bus is internal. Do not expose either acknowledgment to untrusted host traffic.

1. Write the new mask to 0000, preserving rate and link mode. Bits 31–21 and 17–12 must be zero. Reserved rate 3, overlapping requests and live profile changes are rejected. A write before the first tick sets the boot profile while external hardware must hold the connectors safe.
2. Read 000C. Bits 26–24 report idle (0), fade down (1), zero enqueue (2), muted (3), isolated (4), pending apply (5) and fade up (6). Bits 23–12 contain a 12-bit transaction number. Bits 11–0 contain the target mask. Changes affect only the differing sockets. The FPGA ramps those samples toward zero over 32 ticks, then enqueues a muted frame. A stopped sample clock stalls the sequence.
3. Wait for state 3. The controller must independently verify that old serial and analog audio has drained, assert hardware mute, disable phantom power, verify safe voltage, isolate the old circuit and verify isolation. Only then write **0x51** in the high byte of 000C with the current low 24 bits echoed. State 4 continues digital mute. A missing acknowledgment leaves the transaction waiting.
4. Configure the new isolated path. Confirm its readiness and the agreed host, group and scene maps, then write **0xA2** with the same token. The active mask changes together on a sample edge. Release the external mute under independent supervision and check the 32-step return to unity. The counter wraps after 4,096 changes and restarts on reset. Drop pending controller messages on either event. Echo checking cannot authenticate a controller.
5. Read 000D for the active mask in bits 11–0, level 0–32 in 19–14, profile in 22–20, started flag in 23 and rejection count modulo 256 in 31–24. The level uses 1/32 increments. Scaling discards five fractional bits. A running host cannot update MAC or IP words. The control service must flush any obsolete queued audio and rebuild route and LINK maps.

The [unit test](../simulation/unit/tb_flex.v) checks 26 changes, 1,664 ramp steps, stopped ticks and 133 rejected commands. The [system test](../simulation/system/tb_roles.v) moves sockets 09 and 02, samples all 12 digital positions 1,752 times in total and holds both Mains constant. [Icarus evidence](../reports/audit/repairs.json). No physical switches, voltage measurements or discharge times are modeled. An MCU failure during startup, clock loss or brownout requires fail-safe board behavior. See [V18](../../docs/validation/TEST-PLAN.md#v18-socket-direction).

### Recovery and scene limits

The integrated route validator requires 14 complete rows and rejects reserved IDs 180–191. The generic fabric retains its wider profile. A new tick cancels an unfinished source load before stale words can be used. A pass already running keeps its sources through drain, and publication is cancelled. Read 0114 for peak cycles including tick, 0115 for ticks during a busy pass and 0116 for ticks interrupting source preparation after configuration. All reset with the mixer. Use [the line compiler](../reference_models/control.py) before uploading maps to the local validator.

## PC connection handoff

The [gateway RTL](../rtl/betty_link/management/gateway.v) separates the timing leader from the computer-facing master. See [what the engineer sees](../../docs/architecture/LINKED-MIXERS.md#when-both-cables-are-connected).

1. With a consistent preferred ID, every node chooses that timing leader if present, otherwise the smallest valid ID. A changed advertisement withdraws readiness. Scan one neighbour per clock, check IDs and require three unchanged polls. Reject zero IDs, duplicate IDs and more than six units. Each participant must have a unique logical block assigned by the supervisor.
2. Supply synchronized `network_up` from the port adapter and `host_session` from the discovery/session supervisor. Assert the latter only for a validated live PC session and expire it on timeout. Keep that session while the operator selects local USB. A connection to a switch alone does not qualify.
3. Each box reserves one [request bitmap](BETTY-LINK-PROTOCOL.md#gateway-grant) per direction per audio frame and suppresses incomplete branch reports. The timing leader keeps an eligible incumbent. When idle it chooses the lowest available block among requests received that round. The first request to arrive can win ahead of a more distant unit. A new PC cannot preempt a live owner.
4. The serving box alone may handle NETWORK audio and offer its local USB audio. The timing leader may offer fallback USB only after a complete empty scan, with no local session, no active grant and no quiet interval. Releasing a grant starts a seven-round quiet interval before a new grant. A remote box needs a fresh grant and live session. The gap allows previously forwarded grants to expire. On loss of lock or map all group owners are revoked. Management receive and transmit remain available. Already launched network frames may finish.
5. Supply distinct control and network addresses on each box. A supervisor must agree the stream epoch, masks, addresses and playout time before resuming returns. Preserve the show map. Losing a gateway must not re-elect the timing leader or restart local DSP.

For synchronized cold starts with one stable PC and a trusted line, count the first request tick as zero. Let D be the distance from the timing leader to the farther end. A local PC can win on tick zero. With no PC, fallback starts on tick D. A remote PC sees its grant on tick D plus its distance from the leader, at most ten ticks for six boxes. These counts exclude discovery, link startup, converter and USB queue priming. During live changes, keep host returns inhibited until the supervisor confirms the new graph, owner and fresh buffer contents. [Test coverage](FPGA-ENGINEERING-AUDIT.md#b32).

The FPGA transports both PCM streams independently. The example scene selects a single stereo return for FLEX 7/8 and changes from USB to NETWORK over 16 samples. Enforcing one return in the proposed device chooser belongs to the scene compiler and host software. An arbitrary custom graph can still sum both. The FPGA cannot infer whether two cables lead to the same PC. No OS driver, USB descriptors, discovery daemon, clock-recovery chip or physical port is implemented here.

## Readback

- Page 00 offsets 0 and 1 read the local sample counter low and high. Offset 2 reports playback fill, capture fill, ADC flags, USB flags, USB enable and owner from bit 19 down to 0. Offsets 3–4 read USB count and last core timestamp. Offsets 5–11 give NETWORK loss, refusals, malformed packets, management drops, overruns, last arrival and occupancy. Offset 11 stores current queue level at bits 17–9 and peak at 8–0. Offsets 14–15 count late and duplicate tags. See the [host contract](FPGA-INTERFACES.md#computer-audio-contract).
- Page 01 offset 0 packs generation, twelve configured inputs, seven reserved bits and error, busy, pending route, configured route and complete flags. Offsets 1–3 count missed releases, clip events and partial buses. Offsets 4–6 hold last snapshot tag, Main L peak and RMS. Offset 7 packs the pending mask at bits 23–12 and current banks at bits 11–0. Offsets 8–19 report applied gain for each input. The meter groups 64 published samples, skipping unavailable frames. Read the tag before and after the values and retry if it changes.
- Page 02 offset 0 reports the elected ID, neighbour advertisement counts, group size and rank. Offset 1 reports the active generation, event and lock state. Offsets 2–7 return the A and B paths. Offsets 8–10 give lock losses, delay and signed phase, and signed reference trim. Offsets 11–14 count missing A/B and corrupt A/B records for the current link session. Offset 15 packs owner at bit 8, host session at 7, network carrier at 6 and one-hot grant at 5–0. Offset 16 counts invalid grant rounds in this session.

Read split counters high–low–high and retry on rollover. Counters wrap. Fault indicators support diagnostics. Separate watchdogs, safe switch timing and external power supervision remain necessary.

## Meter readout

The [meter bank](../rtl/dsp/analysis/meter_bank.v) samples 50 taps simultaneously on each tick that publishes a complete frame. A shared squarer spends five parallel observer clocks per tap. The main path can start its next job immediately. The bank accumulates 64 successful frames and swaps the published memory in one clock. An interrupted scan abandons that window, retains the prior completed bank and increments a counter. The [unit and integration tests](../reports/audit/meters.json) include full negative scale, a silent window, interrupted acquisition, the Main samples and a running channel handoff.

| Index i | Sample | Meaning of bit 31 in peak |
| --- | --- | --- |
| 0–11 | Raw FLEX, gated by input assignment | Zero. An ADC converter clip flag is unavailable. |
| 12–23 | Post-EQ in PCM display units, low four bits discarded | Outside PCM range before dynamics. The dynamics engine retains the wider value. |
| 24–35 | Strip output including the bypass blend, before route gain | At least one reported strip overload. |
| 36–47 | FLEX buses gated by role, before the transition ramp and hardware mute | A bus or PCM conversion clipped. |
| 48–49 | Main L and Main R, before hardware mute | A bus or PCM conversion clipped. |

Read 0119 bit 0 for readiness and 0117 for the ending sample tag. For each point, read peak magnitude in the low 24 bits of 0300+i, then mean-square low 32 and high 16 bits at 0340+i and 0380+i. Recheck the tag and readiness after reading. Retry after a bank swap. 0118 counts interrupted scans. A full read takes 154 register reads without retries. At 96 kHz a new complete window is available every 667 µs with continuous valid audio. Read a subset, use burst access or latch a bus snapshot if a full transfer cannot finish within one window. A polling UI can skip short peaks between windows.

Read the per-strip applied gain from 0108+i and the automatic gain from bits 16–0 of 03C0+i. Both use 15 fraction bits. Bits 17 and 18 of 03C0+i report gate closed and limiter active respectively. These are instantaneous, independent of the slower peak observations. There is no separate compressor-only reduction reading. The [reference client](../reference_models/meters.py) computes RMS and dBFS, retries torn reads and models a 750 ms peak hold and 20 dB/s decay at display cadence. Its reduction value includes automatic gain and limiting, before bypass. This is a control model with [tests](../tests/regression/test_meters.py). No controller service or physical panel display is attached.

## Cumulative audio bridge diagnostics

Read the following word addresses on page 0. Each word is an independent unsigned 32-bit saturating counter. The order mirrors the five sticky fault bits from least significant to most significant. Global reset clears the counters. A role handover, queue flush or disconnect preserves the accumulated counts. Take an initial snapshot after settling because priming can legitimately attempt an empty read.

| Converter | USB peer | Counted event |
| --- | --- | --- |
| `0x0010` | `0x0015` | Core requested an input sample when the receive queue was empty |
| `0x0011` | `0x0016` | Core attempted to send into a full transmit queue |
| `0x0012` | `0x0017` | Serial output needed a new frame while none was available |
| `0x0013` | `0x0018` | Complete serial input frame arrived when the queue was full |
| `0x0014` | `0x0019` | Serial framing error asserted on a bit clock |

The [fault test](../reports/audit/diagnostics.json) observed 3 core underflows, 4 core overflows, 23 serial underflows, 3 serial overflows and 2 framing events while stressing the USB model. Independent event monitors checked every total and reset. The role test read all ten addresses. The counters count interface attempts, not unique missing music samples. Do not add a stall, a late packet, an empty playout and an empty bridge together as though they were independent losses.

## FLEX proof and controller boundary

[Formal wrapper](../audit/flex_proof.v) · [Fault test](../audit/flex_limits.v) · [Controller model](../reference_models/flex_policy.py) · [Original results](../reports/audit/flex-proof.json) · [Strict input replay](../reports/audit/flex-proof-U.json)

Yosys checked a reset step from arbitrary state, then one arbitrary transition under the state invariant. Together the checks cover any number of binary steps from reset with arbitrary request, confirm, sample tick and data, including conflicting writes. The active mask cannot change during live operation except at a sample tick out of the pending state with changed lanes at zero level. Only a matching isolation write can enter the isolated state and a matching readiness write can authorize application. The profile stays fixed. State 7 is unreachable from reset under these assumptions. A deliberately false assertion that isolation can never be accepted produced a counterexample.

The guarantee ends at the control registers. It does not include queued DAC samples, a valid controller identity, liveness, register corruption or real isolation. [Icarus](../audit/flex_limits.v) exercised 4,097 alternating changes. Both low-24-bit tokens and both replies from change 1 worked again on change 4,097. In the earlier U test, a deposited state 7 at idle retained the old active mask and level 32 for 65 ticks. Revision W instead held level zero through all 65 ticks. Reset restored the default profile. Never rely on this FSM alone for protection.

The [reference supervisor](../reference_models/flex_policy.py) requires a new boot identity even on FPGA-only reset and a distinct generation for each change. The supervisor must be the sole trusted writer. Keep queues local, discard undelivered acknowledgments on reset or token reuse, and bind isolation and readback to fresh local observations. Stage 6 of this policy waits for **completed idle** after ramp-up. It does not release on hardware state 6. Require stable transaction reads around the status word. Poll idle as well as active transactions. Use an independent monotonic watchdog throughout waits. A fault latches an inhibit request until supervised reinitialization. A lost or hung supervisor also requires a hardware interlock.

Before arming, require a valid boot ID, legal profile, active mask and nonce. Represent local observations as explicit booleans. Reject strings, missing values and numbers in the flag fields. Require integers in the hardware field widths, including both copies of the transaction word. Watchdog samples and deadlines use integer ticks on the same monotonic timeline. Reject a malformed receipt even if the invalid field would be unused in the current stage. A failed initialization must leave the independent mute asserted.

[Negative tests](../tests/regression/test_flex_policy.py) checked 32 invalid initial configurations and 382 malformed runtime inputs, including watchdog samples and receipts. Each runtime rejection had to latch inhibition and refuse an otherwise valid retry. The replay uses the actual first three RTL readbacks from the alternating direction test. [B33](FPGA-ENGINEERING-AUDIT.md#b33) records the original failures.

The offline replay checked 12,291 RTL status pairs and 12,506 separate rejection trials including repeated approvals, state and status mismatches, old sessions and late replies. It also detected the deposited illegal idle state. There is no MCU driver in this model. The result depends on fresh local observations and a real inhibit path outside the FPGA. Run `bash audit/flex_proof.sh build/flex-proof` in `fpga/` with Yosys, Icarus and Python 3.10+ installed. Both negative controls must produce counterexamples on W.

### If a FLEX controller state is corrupted

In the [earlier injection test](../reports/audit/flex-proof-U.json), forcing the guard into state 7 while idle left the previous direction and full level in place for 65 sample ticks. Ordinary operation cannot reach state 7 from a clean reset under the binary transition model. A separate test must start inside that state to check the response to corruption.

Revision W treats state 7 as a fault. While the state is visible, the top stops admitting local samples and sends zero for new DAC writes, including fixed Main. At the next core clock the guard holds the direction, sets all change flags, sets the level to zero and ignores requests and approvals. This also works when sample ticks stop but the core clock continues. The guard stays in fault until reset. The external supervisor must hold physical mute through reset, verify switch and converter state, and re-establish a known configuration before use.

| Check | What it established |
| --- | --- |
| [Guard proof](../reports/audit/flex-proof-W.json) | Yosys checked a legal reset, induction and containment from an arbitrary binary state with the state field forced to 7. Both deliberately false properties produced counterexamples. |
| [Injected guard faults](../reports/audit/flex-containment-W.json) | RTL and a separate Yosys xc7 mapping each covered all seven prior states, both tick values and four command cases. Each ran 56 injections, 728 checks while held and 56 reset recoveries. |
| [Converter pins](../audit/flex_fault_path.v) | The integrated RTL still shifted 12 set bits of an already started frame after the tick 9 fault. Frames 10–12 were silent for this phase and queue occupancy. The test rejected a variant that waited for the registered response. |

The queued frame matters. A digital inhibit cannot recall audio already sent to the serializer. Other clock phases, occupied queues, upsets into another valid state, clock loss, multiple faults and actual voltage, switch or phantom-power behavior require separate checks. The xc7 result covers the guard in independent synthesis. The licensed ISE route is for an earlier revision.

Run these checks from `fpga/` with Yosys 0.33, Icarus 12, Python and a fresh pair of output directories. Set `YOSYS_DATDIR` to the Yosys data directory if it is outside the normal search path.

```sh
bash audit/flex_proof.sh build/guard-W
python3 audit/flex_containment.py build/containment-W
```

### Group scene activation

Validate [both scene graphs and every adapter receipt](AUDIO-FABRIC.md#coordinated-scene-changes) before releasing 0902. Local activation uses the low 32 bits of sample time and the next eight-bit generation. The controller also needs a full session identity, unique transaction number and bounded commit delay. Keep only one transaction outstanding. Observe all units after the fade before permitting another change. A local read of generation 2 at one mixer cannot establish that its peers have switched.
