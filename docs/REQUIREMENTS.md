# Product requirements — baseline 0.5

CONFIRMED records the requested design, including the physical connector counts. Performance targets are PROPOSED. All verification remains outstanding. See the [product family and connection guide](architecture/PRODUCT-CONCEPT.md).

| ID | Status | Requirement / acceptance direction |
|---|---|---|
| REQ-AUD-001 | CONFIRMED | Provide exactly twelve Neutrik NCJ6FA-H sockets in two rows of six. Support input on either the XLR or 6.35 mm jack at every position. Verify gain, impedance, headroom, EIN and THD+N on every position. |
| REQ-AUD-002 | CONFIRMED | Provide digitally controlled preamp gain and independent 48 V phantom on microphone inputs. Prevent phantom on line and output paths. Verify isolation and fault protection on each position. |
| REQ-AUD-003 | CONFIRMED | Provide a balanced line send through either XLR or 6.35 mm TRS at every position set to output. Allow custom leads with a male XLR plug at the numbered mixer socket. Provide two additional dedicated male XLR outputs MAIN L and MAIN R in every configuration. Verify independent routing and both mains. The separate PHONES jack follows REQ-MON-001. |
| REQ-AUD-004 | PROPOSED | Channel EQ, gate, compression, limiter, pan, mute, fader, configurable routing, metering and independent taps. Define full-load processing profile. |
| REQ-AUD-005 | CONFIRMED | Let the operator set each of I/O 01–12 to input or output in software, independently of row, order or plug type. One plug and one direction per socket. Start at 6/6 plus Main L/R. Allow every distribution from 12/0 to 0/12. Forbid both directions on one position. Verify nonconsecutive changes and stable numbering. |
| REQ-AUD-006 | PROPOSED | Use the [changeover procedure](architecture/PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h) to request a muted role change. Isolate the old path, clear phantom, check cable compatibility and confirm the new role before unmuting. Keep invalid or interrupted changes muted. Verify with V18. |
| REQ-LAT-001 | CONFIRMED | Minimize local input-to-output latency; make deterministic timing a selection criterion. Numeric limit pending approval. |
| REQ-LAT-002 | PROPOSED | Target below 250 µs from local analog input to analog output at 96 kHz. Retain 150 µs as a stretch goal. Test the agreed DSP load without intentional delay across the audio band. |
| REQ-LAT-003 | PROPOSED | Local live path independent of USB/network/application CPU delays and failures; maintain sample alignment. Test disconnects, stalls and reboot. |
| REQ-USB-001 | CONFIRMED | Provide one USB-C SuperSpeed USB 3.0 device port per module. Verify enumeration and sustained multichannel PC audio from a standalone module and the master of a linked group. |
| REQ-USB-002 | CONFIRMED | Windows ASIO support. Verify with chosen supported driver, target Windows versions and real DAWs. Resolve redistribution/licensing. |
| REQ-USB-003 | PROPOSED | Target up to 96 capture and 96 playback channels with 96 kHz as the primary rate. Investigate optional 192 kHz operation separately. Define supported formats, fallback and rate negotiation. |
| REQ-USB-004 | PROPOSED | Configurable USB send/return routing, direct hardware monitoring, overrun/underrun reporting, virtual soundcheck. |
| REQ-CTRL-001 | CONFIRMED | Provide a dedicated USB-A host port for an external control surface. Check bidirectional fader and button state with the software. Specific models and network control surface compatibility remain open. |
| REQ-NET-001 | CONFIRMED | Provide one Gigabit Ethernet RJ45 marked CONTROL for wired access, control and monitoring without internet. Keep expansion connections separate. |
| REQ-NET-002 | CONFIRMED | Provide a built-in dual-band Wi-Fi hotspot with two external antenna connectors. Test both bands with supported clients freestanding and in a rack without an external router or internet. |
| REQ-NET-003 | PROPOSED | Authenticated multi-client control, live meters, reconnect/state sync, recovery and secure update. Define permissions and client count. |
| REQ-LINK-001 | CONFIRMED | Each module works independently and has dedicated LINK A and LINK B digital audio expansion ports, visually distinct from CONTROL / LAN. Chain up to six identical modules including the master under one master and one control view. Verify discovery, distributed processing, channel identity and targeted edits. |
| REQ-LINK-002 | CONFIRMED | Present linked inputs to the PC as one multichannel audio interface. Verify the master USB path with a single cable. Retain wired PC audio over Ethernet as a separate goal pending protocol and driver work. See the [group design](architecture/LINKED-MIXERS.md). |
| REQ-LINK-003 | PROPOSED | Synchronize units, align local and remote audio, preserve channel assignments during link faults and keep unaffected local inputs live. Set limits for drift, skew, delay and recovery before testing. |
| REQ-MON-001 | CONFIRMED | The mixer’s MAIN headphone jack and phone or PC monitor playback must always carry Main L/R only. Editing a channel or changing a receiver cue must leave those destinations unchanged. |
| REQ-MON-002 | CONFIRMED | The app alone assigns an input, AUX, Main L/R or personal mix to a dedicated wireless receiver. Each mixer has an integrated monitoring transmitter. The receiver obtains its audio independently of phone playback. |
| REQ-MON-003 | PROPOSED | Offer pre/post EQ, pre/post compression and PFL/AFL as app choices for the dedicated receiver. Evaluate listener isolation, loss, jitter and delay separately from the physical AUX outputs. |
| REQ-MON-004 | CONFIRMED | Provide a receive-only wearable with a 3.5 mm stereo headphone jack, local volume, mute, power, range selection, link and battery indications, integrated antenna, rechargeable battery, USB-C charging and rear clip. No local source selection. |
| REQ-MON-005 | PROPOSED | Compare screen-free and display versions at 45 × 65 × 18 mm including the closed clip, under 80 g. Match the mixer’s region-appropriate range using the arrows and retain the app selection after re-linking. Range options and feedback remain open. |
| REQ-HW-001 | CONFIRMED | Original electronic hardware development; KiCad-native design sources. |
| REQ-HW-002 | PROPOSED | Modular input/output boards, synchronized audio clock, power/reset isolation, watchdogs and safe output mute behavior. |
| REQ-HW-003 | PROPOSED | Run the live mixer from a dedicated supply with the computer disconnected. Verify startup, sustained simultaneous loads, input loss and recovery with the agreed phantom load. Supply location, voltage, rating and connector remain open. See the [power study](research/POWER.md). |
| REQ-MECH-001 | CONFIRMED | Design the stackable metal enclosure, guards, ventilation, panel marking and internal mounting together. Verify connector access with adjacent plugs fitted. Check the proposed finish and tray retention on a mock-up. |
| REQ-MECH-002 | CONFIRMED | Provide a lightweight box that a sound engineer can carry between events, use freestanding and install in a rack. Verify carry weight, stability, rack fit and access with cables attached in [both setups](architecture/PRODUCT-CONCEPT.md#one-box-in-two-setups). Weight limits and installed depth with cables remain open. |
| REQ-MECH-003 | CONFIRMED | Provide a small mixer summary display and shared status and signal indicators. Use software for per-input levels, clipping and phantom state. Fit no per-input level LEDs. |
| REQ-MECH-004 | CONFIRMED | Put I/O 01–06 above I/O 07–12, with dedicated MAIN L over MAIN R, display, shared indicators and PHONES at the front. Keep USB, LAN, LINK A/B, antennas and power at the rear. Change a stage cable without rear access. |
| REQ-MECH-005 | PROPOSED | Check the [238 × 80 × 140 mm UCS layout](decisions/ADR-008.md) with 28 mm horizontal and 34 mm vertical spacing. Verify the fourteen connector bodies, PHONES, fasteners, terminals and display on a [mock-up](architecture/PRODUCT-CONCEPT.md#fit-check) and a real 2U tray. |
| REQ-SYS-001 | CONFIRMED | Deliver a working mixer that integrates the enclosure, electronics, digital processing, firmware and applications. Verify the agreed live-show functions on the same assembled unit. |
| REQ-SRC-001 | CONFIRMED | Release the project's original editable designs, firmware and software for reuse, including commercial builds. Identify the sources, licenses and build instructions that correspond to each product release. |
| REQ-EXT-001 | PROPOSED | Recording storage, third-party AES67 interoperability, advanced effects and touchscreen. Linking complete modules is covered by REQ-LINK-001–003. |

## Open acceptance parameters

Define simultaneous channel counts up to six modules, mono and stereo mix capacity, shared output routing, Main jack level control, supported rates and USB formats, audio performance limits, latency measurement conditions, remote client counts and supported operating systems. Agree on weight limits for the unit and carry kit, installed dimensions, panel access, rack mounting, input power, simultaneous phantom demand, cooling, EMC, safety, cost and reliability targets before production PCB design.
