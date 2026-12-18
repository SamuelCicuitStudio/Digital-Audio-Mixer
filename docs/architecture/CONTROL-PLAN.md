# BETTY control architecture

**Design proposal for one 12-socket unit and groups of up to six.** This is a control specification for the [product](PRODUCT-CONCEPT.md). The [requirements](../REQUIREMENTS.md), [controller decision](../decisions/ADR-005.md) and [electrical study](../../fpga/docs/FPGA-INTERCONNECT.md) describe different stages of development. A value seen in the browser, a value applied in the mixer and a measured voltage are three different facts.

## Operator experience

Keep the existing panel with its PHONES LEVEL knob, no screen and no LED bank. Put manual P48 in each input strip in the app. A physical toggle per socket would compete with recalled state, take space between connectors and still need measured feedback. Reserve a common hardware veto input for a future local lockout. It can only prevent permission. It cannot turn a channel on.

Every command should identify the unit by permanent identity and the socket by local number 01–12. The visible strip number, gateway and clock leader can all change. A different box occupying the same network position must never inherit the old box's permissions. Show requested, pending, confirmed, unavailable and fault separately. Time-stamp the last physical report. On reconnect fetch actual state before accepting edits. A stale page cannot restore a previous permission.

## Block requirements before choosing an owner

| Block | Operator control and internal work | Feedback and response to loss |
| --- | --- | --- |
| FLEX socket and contacts | Select input or output, connector and mic or line. Confirm cable suitability. Stop the old route, drain, isolate and verify before applying the new role. | Display both requested and sensed direction. Opposing feedback or an interrupted transfer keeps that position isolated. MAIN remains independent. |
| Microphone preamp | Select analog gain within the eventual device range. Keep gain distinct from digital trim. Mute the input for disruptive steps and wait for settling. | Return the applied gain code, overload and device fault. Reject an unsupported code. A successful bus write alone cannot confirm physical gain. |
| Phantom per socket | Request on or off explicitly on the owning unit. Only a verified compatible XLR microphone input can enter the on sequence. Never copy permission with a scene or channel preset. | Return contact, source mode, plug confidence, external voltage, P48 presence, driver health and freshness. Unknown or contradictory feedback blocks the request. Keep muted during discharge. |
| ADC capture | Two TDM8 lanes feed 12 mono inputs. Discard unused slots. Preserve channel order and sample identity through capture. | Count frame errors, missing frames, overruns and restarts. Invalidate lost samples instead of replaying old audio. |
| Clocks and sample scheduling | Select rate and reference before startup. Distribute the sample count and switch a group configuration at an agreed future sample. | Track missing ticks, drift, lock and FIFO levels independently. Reject an unsafe rate change. A stopped processing clock requires an independent watchdog. |
| Channel processing | Per-input EQ, dynamics, bypass, mute, fader and taps. Prepare coefficients out of band. Commit complete sets at a safe sample boundary. | Report generation, busy, invalid coefficients, clipping and missed deadlines. Leave the last valid settings active after a partial upload. |
| Matrix and AUX | Bind sources to physical identities. Load routes and gains into inactive storage. Apply a validated generation together, including destination mutes. | Expose source validity and applied generation. Drop unavailable sources. Reject routes exceeding the available frame budget. |
| DAC, FLEX sends and MAIN | Send 12 FLEX words plus fixed MAIN L/R, with two spare slots. Allow drive only on an output. Silence invalid frames. | Track completion, underflow, physical mute and driver faults. A zero sample does not certify a disconnected driver. |
| PHONES and LEVEL | Monitor MAIN locally. The physical knob controls only the headphone amplifier. Use a bounded, smoothed control and start quietly. | An invalid reading or amplifier fault should mute PHONES only. The knob must never change MAIN, AUX or recordings. |
| Metering | Capture peaks, levels, clip flags, channel identity and sample time together. Permit clients to request snapshots at a slower rate. | Drop obsolete display updates before audio. Mark missed snapshots and distinguish digital clipping from preamp overload. |
| Local USB | Offer local capture and playback through the external USB controller. Flush the old session on detach or loss of ownership. | Show grant, attachment, data age and queue faults. Never forward a stale capture to a replacement host. Keep local processing running. |
| NETWORK and computer driver | Prioritize time and audio frames. Validate sequence, epoch and content before playout. Bound management transfers. | Expose loss, duplication, lateness, queue depth and session identity. Reject old returns after a gateway change. Driver buffering is a host responsibility. |
| LINK A and B | Forward both ways, align remote slots, hold the membership generation and provide one logical MAIN pair. Keep the timing leader distinct from the PC gateway. | Show link freshness, roster, owner and clock status. Remove missing contributions. Never reinterpret one box's channels as another's. |
| Wi-Fi and wired management | Authenticate operators, serialize conflicting edits and publish applied state. Support discovery, reconnect and offline shows. | Losing a phone cannot reset the mixer. A browser session is never the hardware watchdog. Show stale data when disconnected. |
| Scenes, startup and updates | Recall the chosen 8-in/4-out default before the first tick. Check identity, rates, routing limits and record integrity. Keep outputs muted and P48 off at recall. | Report fallback, bad version and partial group. The digital reset mask is 6/6. Verify the loaded mask. Require a new arm after recovery. |
| Power, cooling and USB-C supply | Supervise rails, temperature, fan, charge budget and start order. Enforce independent inhibit during startup, brownout and processor failure. | Record first fault, timestamp and recovery reason. Limit optional loads first. Hardware must retain veto authority with the FPGA unconfigured. |
| Service and expansion | Read counters and last fault without interrupting the mix. Leave room for a service connector and future local controls. | Make service read-only during a show unless explicitly authorized. No automatic restore of energized states. No external RAM in this profile. |

## Ownership decision

Put a control directly in the FPGA when the decision depends on an audio sample, has to affect several paths at the same instant, or must survive a stalled host. Use the supervisor for user policy, slow peripheral setup, storage and interpretation of sensors. Keep the final electrical veto independent of software and programmable logic.

| Control | FPGA owns directly | Other authority | Current state |
| --- | --- | --- | --- |
| Direction | Sample ramp, drain interval, transaction token and digital role | STM32 verifies isolation and contact change | Existing FLEX guard. Physical confirmation path still required. |
| P48 and preamp changes | Per-socket input hold, transaction checks, validity mask and stale feedback timeout | STM32 validates permission and reads sensors. Independent interlock owns physical veto. | AC input guard prototype. No external switch drive or sensor acquisition. |
| Converter timing and audio | Sample transport, queue boundaries, validity, channel DSP, routes and meters | Supervisor sets converter format, clocks and gain | Digital engines exist. Generator control, clock lock sensing and peripheral drivers remain proposed. |
| MAIN, sends and PHONES | Digital mix, direction gating and silence | Supervisor reads LEVEL. Analog circuit owns headphone gain and output inhibit. | MAIN and FLEX digital outputs exist. No FPGA GPIO needed for the knob. |
| Network and LINK | Frame selection, CRC, queues, timestamps, matching, audio priority and ownership gating | Supervisor owns discovery and policies. Host owns soundcard presentation. | Internal byte and LINK ports exist. Actual PHY adapters and recovered-clock crossings remain separate work. |
| USB | Local TDM bridge, permission and flush | STM32 owns enumeration and streaming endpoints. PD controller owns power negotiation. | TDM only. No USB data pair on FPGA. |
| Faults | Counters, sticky flags, frame validity and revocation | Supervisor correlates and logs. Independent inhibit acts even if both processors stop. | Existing counters plus proposed independent alarm pins. |
| UI and memory | Banked parameter commit and applied-state readback | ESP32 provides hotspot, STM32 checks requests and stores shows | Browser preview and internal register bus exist. Secure end-to-end transport remains open. |

## A manual change on FLEX 09

1. The app displays the unit identity, FLEX 09, input mode and last measured state. A recalled scene never sends the enable action. The user confirms an individual request.
2. The supervisor asks for a digital hold. Wait for the new token and two sample boundaries. The source mask suppresses new local, LINK, network and USB capture contributions. Previously queued audio can still exist. Drain and independently verify physical mute before any analog action.
3. Reject an output, TRS, line source, ambiguous plug, external voltage, unstable clock or missing feedback. Require an identified microphone and independent permission. No voltage or device readiness can be inferred from the audio stream.
4. The supervisor reports verified state under the current token. The FPGA records only intent and subsequent confirmation. The application must distinguish these from measured voltage. Remain muted until a separate unmute request.
5. On OFF, role change, expiry or disagreement, withdraw the intent, maintain the hold and require fresh verification. Confirm discharge and safe path before releasing the hold. A stopped core requires the external hardware inhibit. Other unaffected sockets continue.

**Electrical decision still open.** The [NCJ6FA-H data sheet](https://www.neutrik.com/en/product/ncj6fa-h.pdf#page=2) specifies a rating below 50 V. The [Schoeps P48 reference](https://schoeps.de/fileadmin/user_upload/user_upload/Downloads/Bedienungsanleitungen/Schoeps_Manual_V4_U_DE_1388740809.pdf#page=15) permits an open-circuit value of 52 V. Keep physical P48 disabled pending connector and circuit qualification. This proposal does not establish electrical suitability.

## Pins and growth

Use [proposal A](BOARD-HANDOFF.md) for new physical drawings. The following counts describe the earlier prototype and allocation studies.

The [parallel map](../../fpga/constraints/vivado/prototype.csv) accounts for 187 separate signals. The 16 address, 32 data, 32 status and write-enable lines alone consume 81 pads. The management stream consumes 22 more. The [112-pad study](../../fpga/docs/PHASE-9-RESULTS.md) describes a different product interface. Replacing the 81 lines with four SPI signals and a ready signal could save 76 positions, subject to command throughput, clock-domain handling and protocol implementation. Do not add the counts from both designs.

The [reservation list](../../fpga/constraints/vivado/reservations.csv) accounts for the other 98 positions. These names reserve design space. They have no active driver or receiver in the prototype. Keep flash and shared pins, reference positions and clock pairs separate from ordinary expansion.

| Bank at 1.8 V | Active | Held | Candidate | Proposed use |
| --- | ---: | ---: | ---: | --- |
| 16 | 38 | 7 | 5 | Permit, clock lock, synchronization, fault and core heartbeat |
| 15 | 40 | 8 | 2 | NETWORK and LINK fault reports |
| 13 | 22 | 9 | 4 | Deadline, fault, ready and owner observation |
| 14 | 22 | 19 | 9 | Supervisor SPI, interrupt, heartbeat, veto, panel event and reset |
| 34 | 32 | 10 | 8 | Optional analog status bus, latch, inhibit and validity |
| 35 | 33 | 10 | 7 | Rail, watchdog, thermal, fan and controller health |
| Total | 187 | 63 | 35 | 285 user positions |

Start with the existing supervisor command path and local serial expanders. A direct parallel design for input connect, output connect, driver mute and phantom request would require 48 lines before any feedback, already 13 more than the 35 candidate pins. Keep the spare analog bus unconnected until a specific peripheral and control owner are selected. Do not allow two bus masters to drive the same lines. Use synchronizers for individual asynchronous levels, captured events for short pulses and a handshake or FIFO for multi-bit status. Only the three existing clocks are included in the prototype timing model.

## Acceptance cases

- A stale client targets the old unit after gateway replacement. Reject its request without changing the new unit.
- Apply a gain or P48 change on one input while monitoring unrelated channels. Check the selected mask, sample boundary, return token, stopped tick, stale feedback and explicit recovery.
- Recall a show while one unit is absent. Preserve channel identity, refuse unsafe activation and keep P48 off.
- Lose Wi-Fi while the local supervisor remains healthy. Preserve the local mix. Lose the supervisor itself during an analog transaction. Hold the affected path and rely on independent inhibit.
- Lose the converter or USB clock during an active transfer. Verify queue reset, recovery and old-session rejection independently. Physical clock accuracy and analog tests remain outside this digital review.
