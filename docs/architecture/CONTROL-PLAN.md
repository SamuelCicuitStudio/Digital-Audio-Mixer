# BETTY control architecture

[BETTY Control](BETTY-CONTROL.md) uses one HTML, CSS and JavaScript console. The firmware serves it over the local network. The planned Flutter app packages it for offline launch and adds a platform bridge for discovery and authenticated sessions. Both paths use the same device rules.

An iPad or Android tablet can serve as the operator console. The browser loads the interface from BETTY. The planned installed app carries its own interface and discovers nearby mixers on the local network. Both use the same mixer identity and permissions. Only an authenticated administrator with an active Ethernet or USB network session may disable Wi-Fi. See [tablet and computer control](../decisions/ADR-005.md#tablet-and-computer-control).

![Tablet mixer with Main fader and input strips](../../control-ui/assets/previews/tablet-mix.png)

**Design proposal for one 12-socket unit and groups of up to six.** This is a control specification for the [product](PRODUCT-CONCEPT.md). The [requirements](../REQUIREMENTS.md), [controller decision](../decisions/ADR-005.md) and [electrical study](../../fpga/docs/FPGA-INTERCONNECT.md) describe different stages of development. A value seen in the browser, a value applied in the mixer and a measured voltage are three different facts.

## Operator experience

Keep PHONES LEVEL and one dimmable [RGB STATUS lamp](HOST-TRANSPORT.md#front-status-lamp) beside WI-FI. STM32 owns the lamp and [local audio handover](HOST-TRANSPORT.md#who-selects-the-stream). Show each readiness condition and the current owner in the app. Keep fault detail and per-socket metering there. Put manual P48 in each input strip in the app. A physical toggle per socket would compete with recalled state, take space between connectors and still need measured feedback. Reserve a common hardware veto input for a future local lockout. It can only prevent permission. It cannot turn a channel on.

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
| PHONES and LEVEL | Listen to Main, one input before the mix fader, or one output after its trim. | Keep selection and gain local to the engineer. | Read LEVEL with the STM32 ADC and send the [cue command](../../fpga/docs/LIVE-C1.md#register-extension). Keep an independent hardware mute. |
| Metering | Capture peaks, levels, clip flags, channel identity and sample time together. Permit clients to request snapshots at a slower rate. | Drop obsolete display updates before audio. Mark missed snapshots and distinguish digital clipping from preamp overload. |
| Local USB | Offer local capture and playback through the external USB controller. Flush the old session on detach or loss of ownership. | Show grant, attachment, data age and queue faults. Never forward a stale capture to a replacement host. Keep local processing running. |
| NETWORK and computer driver | Prioritize time and audio frames. Validate sequence, epoch and content before playout. Bound management transfers. | Expose loss, duplication, lateness, queue depth and session identity. Reject old returns after a gateway change. Driver buffering is a host responsibility. |
| LINK A and B | Forward both ways, align remote slots, hold the membership generation and provide one logical MAIN pair. Keep the timing leader distinct from the PC gateway. | Show link freshness, roster, owner and clock status. Remove missing contributions. Never reinterpret one box's channels as another's. |
| Wi-Fi and wired management | Authenticate operators, serialize conflicting edits and publish applied state. Support discovery, reconnect and offline shows. | Losing a phone cannot reset the mixer. A browser session is never the hardware watchdog. Show stale data when disconnected. |
| Scenes, startup and updates | Store [sessions](SESSIONS.md) on the mixer or local client and support portable files in either interface. Recall the chosen 8-in/4-out default before the first tick. Check identity, rates, routing limits and record integrity. Keep outputs muted and P48 off at recall. | Report fallback, bad version and partial group. The digital reset mask is 6/6. Verify the loaded mask. Require a new arm after recovery. |
| Power, cooling and USB-C supply | Supervise rails, temperature, fan, charge budget and start order. Enforce independent inhibit during startup, brownout and processor failure. | Record first fault, timestamp and recovery reason. Limit optional loads first. Hardware must retain veto authority with the FPGA unconfigured. |
| Service and expansion | Read counters and last fault without interrupting the mix. Leave room for a service connector and future local controls. | Make service read-only during a show unless explicitly authorized. No automatic restore of energized states. Keep the dry path independent of the [8 MiB U6 expansion](../../fpga/docs/MEMORY-ARCHITECTURE.md#c1-external-memory-on-main). |

## Ownership decision

Put a control directly in the FPGA when the decision depends on an audio sample, has to affect several paths at the same instant, or must survive a stalled host. Use the supervisor for user policy, slow peripheral setup, storage and interpretation of sensors. Keep the final electrical veto independent of software and programmable logic.

| Control | FPGA owns directly | Other authority | Current state |
| --- | --- | --- | --- |
| Direction | Sample ramp, drain interval, transaction token and digital role | STM32 verifies isolation and contact change | Existing FLEX guard. Physical confirmation path still required. |
| P48 and preamp changes | Per-socket input hold, transaction checks, validity mask and stale feedback timeout | STM32 validates permission and reads sensors. Independent interlock owns physical veto. | AC input guard prototype. No external switch drive or sensor acquisition. |
| Converter timing and audio | Sample transport, queue boundaries, validity, channel DSP, routes and meters | Supervisor sets converter format, clocks and gain | Digital engines exist. Generator control, clock lock sensing and peripheral drivers remain proposed. |
| MAIN, sends and PHONES | Digital mix, direction gating and silence | Supervisor reads LEVEL. Target a ramped digital cue gain and independent analog output inhibit. | MAIN and FLEX digital outputs exist. No FPGA GPIO needed for the knob. |
| Network and LINK | Frame selection, CRC, queues, timestamps, matching, audio priority and ownership gating | Supervisor owns discovery and policies. Host owns soundcard presentation. | Internal byte and LINK ports exist. Actual PHY adapters and recovered-clock crossings remain separate work. |
| USB | Local TDM bridge, permission and flush | STM32 owns enumeration and streaming endpoints. PD controller owns power negotiation. | TDM only. No USB data pair on FPGA. |
| Faults | Counters, sticky flags, frame validity and revocation | Supervisor correlates and logs. Independent inhibit acts even if both processors stop. | Existing counters plus proposed independent alarm pins. |
| UI and memory | Banked parameter commit and applied-state readback | C5 provides [AP, STA or both](../decisions/ADR-005.md#wireless-operating-contract). STM32 authorizes both paths and stores shows | Browser preview and internal register bus exist. Secure end-to-end transport remains open. |

## A manual change on FLEX 09

1. The app displays the unit identity, FLEX 09, input mode and last measured state. A recalled scene never sends the enable action. The user confirms an individual request.
2. The supervisor asks for a digital hold. Wait for the new token and two sample boundaries. The source mask suppresses new local, LINK, network and USB capture contributions. Previously queued audio can still exist. Drain and independently verify physical mute before any analog action.
3. Reject an output, TRS, line source, ambiguous plug, external voltage, unstable clock or missing feedback. Require an identified microphone and independent permission. No voltage or device readiness can be inferred from the audio stream.
4. The supervisor reports verified state under the current token. The FPGA records only intent and subsequent confirmation. The application must distinguish these from measured voltage. Remain muted until a separate unmute request.
5. On OFF, role change, expiry or disagreement, withdraw the intent, maintain the hold and require fresh verification. Confirm discharge and safe path before releasing the hold. A stopped core requires the external hardware inhibit. Other unaffected sockets continue.

**Electrical decision still open.** The [NCJ6FA-H data sheet](https://www.neutrik.com/en/product/ncj6fa-h.pdf#page=2) specifies a rating below 50 V. The [Schoeps P48 reference](https://schoeps.de/fileadmin/user_upload/user_upload/Downloads/Bedienungsanleitungen/Schoeps_Manual_V4_U_DE_1388740809.pdf#page=15) permits an open-circuit value of 52 V. Keep physical P48 disabled pending connector and circuit qualification. This proposal does not establish electrical suitability.

The [P48 supply and twelve feed circuits](../research/POWER.md#microphone-supply-in-main) are now drawn on MAIN. Their switch requests do not measure pin voltage. Keep enable blocked until the control, hardware inhibit, discharge and independent protection requirements above are demonstrated.

## Mono headphones on FLEX

**Design selection for the next hardware revision.** One mono AUX mix per output, heard in both ears at the same polarity. The rear LINK ports and the front Main PHONES output retain their roles. [Try the twelve controls](power-modes.html#auxStudy) without sending audio or an electrical command. The C1 FLEX outputs still require external headphone amplification. The [local console](../../control-ui/index.html) offers a headphone preview under Routing → AUX mixes. The [FPGA output study](../../fpga/experiments/aux_phones/README.md) tests the digital path with simulated permission. There is no commissioned connection between those previews.

| Example patch on one mixer | Independent headphone sends available | Sources |
| --- | ---: | --- |
| 8 local inputs and 4 outputs | 4 | Local mics plus routed playback |
| 6 local inputs and 6 outputs | 6 | Local sources or returns |
| 12 outputs | 12 | Another mixer over LINK or host returns once implemented. No local FLEX inputs remain. |

Select the AUX, choose its destination socket, then select **Balanced line** or **Headphones · mono**. Keep the send faders for individual instruments. Put listening trim, mute, level ceiling and a post-limiter meter on the destination. A musician may adjust only the assigned mix and listening trim. Only the engineer may change the physical mode or raise the ceiling. A change of mode starts muted at minimum gain and requires fresh confirmation. Show the verified hardware state separately from the request.

| Stage | Proposed design |
| --- | --- |
| FPGA | Use the twelve 24-bit FLEX words already presented by [system_mixer](../../fpga/rtl/mixer/system_mixer.v). Apply twelve independent ramped trims, bounded gain, peak limiting and saturation at the physical outputs before DAC serialization. Keep digital silence for inputs, inhibited sockets and faults. Preserve Main L/R and pre-trim recording taps. |
| Control | Commit a channel mask and new coefficients at a sample boundary. Reuse the existing supervisor control link and hardware veto. Digital volume needs no dedicated FPGA pins or extra DAC slots. U83 and U84 carry the twelve mode and enable requests. Check the actual path independently. U82.P14 reads AC presence, P15 requests line, P16 requests PHONES and P17 is spare. Do not share mode bits with P48. |
| Audio | Tap each buffered differential DAC path before the FLEX line switch. Feed both halves of one [dual headphone amplifier](https://www.ti.com/product/OPA1622) from the same differential signal with identical polarity. One protected output drives tip, the other ring. Sleeve is the shared return. Keep both output stages separate. A balanced line signal has opposite polarity on its two legs. |
| Isolation | Use [solid-state switching](../../hardware/MAIN-POWER-REVIEW.md#solid-state-flex-switching) on the TRS side. U313 through U423 use gated T, LINE_T and HP_EN for both poles. Keep the audio path free of mechanical relays. In phones mode disconnect both normal TRS contacts from the input/line selector, isolate XLR, force P48 off and verify discharge. Provide a hardware default-off enable, short and thermal protection, DC protection and an independent analog gain ceiling. Reject ambiguous plugs, a grounded ring, missing feedback or external voltage. The current combo jack alone cannot establish the connected load. |
| Layout | MAIN carries the proposed drivers for both rows. This keeps the front boards passive. Measure simultaneous sleeve-return current, cable drop, crosstalk into mic preamps, connector ratings and stability into cable capacitance. If that fails, cost local driver banks on TOP and BOT with dedicated power and return conductors. Current ribbon allocation and board space have no such allowance. |

**Sizing example only.** A 1 V RMS sine into 32 Ω draws 31.25 mA RMS and delivers 31.25 mW per earpiece. Twelve fully loaded jacks give 750 mW total at the loads and up to 62.5 mA RMS per common sleeve. An ideal class B stage on ±5 V draws about 3.38 W for these 24 in-phase loads. At the [OPA1622 typical 2.6 mA per channel](https://www.ti.com/lit/ds/symlink/opa1622.pdf), add roughly 0.62 W idle as a first estimate. Budget an additional 0.396 W on 3V3 for the selectors under the enabled load assumption. Include startup, losses, peaks and other analog loads. Recalculate both DC and USB power budgets before promising this mode.

**No listening level is implied by those voltages.** Measure supported impedance, sensitivity, gain, noise, clipping, DC, plug insertion and removal, shorts and temperature using dummy loads. Establish an acoustic exposure limit for supported headphones. Do not audition unverified hardware. Reset, mute, clock loss, P48 activity, stale readback and an interrupted mode change must leave the affected output silent. Test all twelve together, including mixed mic and output patches, before enabling the feature.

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
