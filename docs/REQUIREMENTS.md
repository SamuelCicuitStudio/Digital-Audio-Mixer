# Product requirements · Baseline 1.1

**15 December 2026** · CONFIRMED records requested behaviour. PROPOSED covers implementation options and limits awaiting validation. DEFERRED stays outside the current scope. No hardware acceptance is implied. See [tests](validation/TEST-PLAN.md) and [the product guide](architecture/PRODUCT-CONCEPT.md).

| ID | Status | Requirement / acceptance direction |
|---|---|---|
| REQ-AUD-001 | CONFIRMED | Provide exactly twelve Neutrik NCJ6FA-H sockets in two rows of six. Support input on either the XLR or 6.35 mm jack at every position. Verify gain, impedance, headroom, EIN and THD+N on every position. |
| REQ-AUD-002 | CONFIRMED | Provide digitally controlled preamp gain and independent 48 V phantom on microphone inputs. Prevent phantom on line and output paths. Verify isolation and fault protection on each position. |
| REQ-AUD-003 | CONFIRMED | Provide a balanced line send through either XLR or 6.35 mm TRS at every position set to output. Allow custom leads with a male XLR plug at the numbered mixer socket. The separate PHONES jack follows REQ-MON-001. |
| REQ-AUD-004 | CONFIRMED SCOPE | Give every input independent EQ and dynamics, gate, limiter, pan, mute, fader, routing, metering and taps. Target eight movable parametric bands plus separate high-pass and low-pass. Software may group controls. Keep independent detector state in the FPGA. See [channel processing](../fpga/docs/MONO-INPUTS.md). |
| REQ-AUD-005 | CONFIRMED | Let the operator set each of I/O 01–12 to input or output in software, independently of row, order or plug type. One plug and one direction per socket. Use 8 inputs and 4 outputs as the operator default. The [current digital reset mask](../fpga/docs/INTEGRATION-INTERFACE.md#changing-flex-direction-while-powered) is 6/6 until the supervisor loads the profile. Allow every distribution from 12/0 to 0/12. Forbid both directions on one position. Verify nonconsecutive changes and stable numbering. |
| REQ-AUD-006 | PROPOSED | Use the [changeover procedure](architecture/PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h) to request a muted role change. Isolate the old path, clear phantom, check cable compatibility and confirm the new role before unmuting. Keep invalid or interrupted changes muted. Verify with V18. |
| REQ-AUD-007 | CONFIRMED | Provide fixed male XLR outputs MAIN L and MAIN R in every configuration. They always carry their respective Main bus and stay outside the twelve FLEX positions. |
| REQ-AUD-008 | CONFIRMED | Use 24-bit audio with 96 kHz primary. Use 32-bit transport slots. Verify scaling, sign, clipping and alignment. Check 48 kHz and evaluate 192 kHz separately. |
| REQ-AUD-009 | CONFIRMED | Offer [mono headphone mode](architecture/CONTROL-PLAN.md#mono-headphones-on-flex) for each FLEX output on TRS with independent listening trim and mute. Feed both ears in phase. Keep Main PHONES independent. Hardware proposal pending. |
| REQ-LAT-001 | CONFIRMED | Use deterministic FPGA processing for autonomous local audio and routing. |
| REQ-LAT-002 | CONFIRMED | Target ≤250 µs local analog input to local analog output at 96 kHz under the agreed processing load. Measure linked and computer paths separately. |
| REQ-LAT-003 | CONFIRMED | Keep local audio independent of host, network and controller stalls. Maintain sample alignment during disconnects and management reboots. |
| REQ-LAT-004 | CONFIRMED TARGET | Investigate ≤300 µs remote analog-to-analog and a local stretch goal near 150 µs. Document forwarding, alignment, lookahead and intentional delay separately. |
| REQ-FPGA-001 | CONFIRMED | One XC7A200T-2FBG484I per unit. All real-time DSP, mixing, timing, BETTY-Link and computer Ethernet audio reside in the FPGA. Exclude dedicated external DSPs. See [ADR-003](decisions/ADR-003.md). |
| REQ-FPGA-002 | CONFIRMED | The controller manages control, updates, scenes and ordinary network traffic. Keep USB HS PHY and UAC2 in an external controller with bounded PCM and feedback exchange. |
| REQ-FPGA-003 | PROPOSED | Evaluate 192 internal streams and a scheduled routing engine with atomic changes, mute on missing sources and feedback prevention. Size per-profile capacity separately from physical and host channel counts. |
| REQ-FPGA-004 | CONFIRMED | Require reproducible self-checking Verilog and Python tests, implementation and timing evidence before selecting dependent hardware. See [V24](validation/TEST-PLAN.md#v24-unified-fpga). |
| REQ-USB-001 | CONFIRMED | Provide one front USB-C High-Speed USB 2.0 peripheral for local multichannel recording, playback and service. Provide USB recovery even if the FPGA cannot start. No USB host port. |
| REQ-USB-002 | CONFIRMED | Retain Windows ASIO support as a professional audio requirement. Target USB Audio Class 2.0 and native OS drivers for ordinary local use. Qualify ASIO, supported profiles and licensing separately from the network driver. |
| REQ-USB-003 | PROPOSED | Check direct twelve-channel and universal 12 capture + 12 playback profiles at 48, 96 and 192 kHz. Exclude separate Main returns from these figures. |
| REQ-USB-004 | CONFIRMED | While a PC session is active on NETWORK, only that box may serve USB audio, limited to its own channels. Both connections can be present on that box. Disable secondary USB audio. |
| REQ-USB-005 | CONFIRMED | Keep a proposed PD charging output on the same socket subject to supply margin and role validation. Keep the AC-powered mixer independent of VBUS. |
| REQ-USB-006 | PROPOSED | Offer a reduced stereo compatibility profile for tested hosts. Check capture, playback, recovery and service isolation. |
| REQ-USB-007 | PROPOSED | Start one standalone mixer as a PC-powered sound card only on a qualified PD output. Refuse inadequate power. Prefer healthy local AC and prevent backfeed. |
| REQ-USB-008 | PROPOSED | Require healthy local AC on every linked unit. Offer an AC-powered charge-only mode with audio detached. Block export while taking USB operating power. See [modes](architecture/power-modes.html). |
| REQ-CTRL-001 | DEFERRED | Direct USB control surface support is outside this revision. Keep its former host port off the panel. Revisit only with a future interface decision. |
| REQ-NET-001 | CONFIRMED | One front Gigabit port labelled NETWORK shares computer audio, control, configuration and discovery. Verify simultaneous traffic offline. |
| REQ-NET-002 | CONFIRMED | Keep one Wi-Fi control hotspot for phone, tablet and computer. Permit control and meter data only. Verify absence of audio over Wi-Fi. |
| REQ-NET-003 | PROPOSED | Authenticated multi-client control, live meters, reconnect/state sync, recovery and secure update. Define permissions and client count. |
| REQ-NET-004 | CONFIRMED | Provide a BETTY Virtual Soundcard with configurable channel profiles for one to six units and one logical PC interface via NETWORK. |
| REQ-NET-005 | CONFIRMED | Connect the front Gigabit PHY directly to the FPGA. Prioritise audio and synchronisation over management. Bound queue delay, loss, clock error and recovery under load. |
| REQ-LINK-001 | CONFIRMED | Each unit has dedicated rear RJ45 LINK A and B with CAT5e/CAT6 cabling for deterministic intermodule sound and timing. Chain up to six boxes B to A. Allow the master at any position. |
| REQ-LINK-002 | CONFIRMED | Allow the computer to use NETWORK on any member of a locked chain. Select one serving box automatically. Keep the same clock leader, channel map and group identity when the PC moves. Validate both branches. |
| REQ-LINK-003 | PROPOSED | Synchronize units, align local and remote audio, preserve channel assignments during link faults and keep unaffected local inputs live. Set limits for drift, skew, delay and recovery before testing. |
| REQ-LINK-004 | CONFIRMED | Present a linked line as one mixer with a continuous horizontal input list, independent mic phantom controls and one logical Main L/R pair. Preserve each input identity when the PC gateway changes. |
| REQ-MON-001 | CONFIRMED | PHONES is a wired 6.35 mm stereo Main L/R jack. LEVEL affects this jack alone. Omit dedicated wireless monitoring hardware, receiver, antenna and expansion reservation. |
| REQ-MON-006 | CONFIRMED | Support wired AUX sends into external amplification. Add direct mono headphones under REQ-AUD-009. |
| REQ-HW-001 | CONFIRMED | Original electronic hardware development; KiCad-native design sources. |
| REQ-HW-002 | PROPOSED | Modular input/output boards, synchronized audio clock, power/reset isolation, watchdogs and safe output mute behavior. |
| REQ-HW-003 | CONFIRMED | Provide a lower IEC computer-cord inlet, an upper TRUE1 rack inlet and through outlet, one plastic local power rocker for both modes and one internal supply per mixer. Require [mutually exclusive inputs](research/POWER.md#local-power-and-service), no backfeed, protected through power and independent local shutdown. Verify isolation, startup, sustained load, loss and recovery. Safety design open. |
| REQ-MECH-001 | CONFIRMED | Design the stackable metal enclosure, guards, ventilation, panel marking and internal mounting together. Verify connector access with adjacent plugs fitted. Check the proposed finish and tray retention on a mock-up. |
| REQ-MECH-002 | CONFIRMED | Provide a lightweight box that a sound engineer can carry between events, use freestanding and install in a rack. Provide two metal side handles flanking the front. Verify mounting strength, carry weight, stability, rack fit and access with cables attached in [both setups](architecture/PRODUCT-CONCEPT.md#one-box-in-two-setups). Weight limits and installed depth with cables remain open. |
| REQ-MECH-003 | CONFIRMED | Omit display and panel LEDs. Show status, clipping, phantom, clock, meters, socket roles and recovery in the app. |
| REQ-MECH-004 | CONFIRMED | Fit FLEX 01–06 above 07–12 and the fixed MAIN L above MAIN R. Provide WI-FI, NETWORK, USB-C, PHONES and LEVEL at the front and both LINK ports, IEC with rocker and TRUE1 AC IN and OUT at the rear. Qualify one upstream supply from either end of a rack before enabling through power. |
| REQ-MECH-005 | PROPOSED | Check the [238 × 80 × 140 mm UCS layout](decisions/ADR-008.md) with 28 mm horizontal and 34 mm vertical spacing. Verify the fourteen connector bodies, front control strip, terminals, handles, rear connectors and switch on a [mock-up](architecture/PRODUCT-CONCEPT.md#fit-check) and a real 2U tray. |
| REQ-MECH-006 | CONFIRMED | Identify the device as **Betty** by **Samuel Circuit Studio**. Press the [three-fader mark](../mechanical/README.md#pressed-lid) into the upper cover. Provide front port references and rear identification with room for unit-specific data. Verify the proposed [BTY-12 labels](../mechanical/labels/README.md) on the actual panels. |
| REQ-SYS-001 | CONFIRMED | Deliver an integrated live mixer with FPGA real-time audio, browser management, local USB, network computer audio and deterministic expansion. Verify all five operating modes. |
| REQ-SRC-001 | CONFIRMED | Release the project's original editable designs, firmware and software for reuse, including commercial builds. Identify the sources, licenses and build instructions that correspond to each product release. |
| REQ-EXT-001 | PROPOSED | Recording storage, third-party AES67 interoperability, and advanced effects. Linking complete modules is covered by REQ-LINK-001–003. |

## Open acceptance limits

Agree on simultaneous DSP workload and mixes, hardware variants, host and channel profiles, linked measurement conditions, clock accuracy, control client count, verified power rating, environmental limits, carry weight, rack clearance and production safety reviews. Identifiers for retired monitor features remain unused.
