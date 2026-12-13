# Product requirements — baseline 0.2

CONFIRMED records the requested design, including the physical connector counts. Performance targets are PROPOSED. All verification remains outstanding. See the [eight product views](architecture/PRODUCT-CONCEPT.md).

| ID | Status | Requirement / acceptance direction |
|---|---|---|
| REQ-AUD-001 | CONFIRMED | Accept exactly six balanced mic or line sources per standalone module through six XLR/TRS combo sockets. Verify each path, gain range, impedance, headroom, EIN and THD+N. |
| REQ-AUD-002 | CONFIRMED | Provide a digitally controlled analog preamp and independently switchable 48 V phantom power on the microphone contacts of each input. Verify channel isolation and fault protection. |
| REQ-AUD-003 | CONFIRMED | Provide six balanced male XLR outputs labeled AUX 1–6 and two additional balanced male XLR outputs labeled MAIN L and MAIN R. Verify independent monitor routing and stereo main output. Optional local headphones are separate. |
| REQ-AUD-004 | PROPOSED | Channel EQ, gate, compression, limiter, pan, mute, fader, configurable routing, metering and independent taps. Define full-load processing profile. |
| REQ-LAT-001 | CONFIRMED | Minimize local input-to-output latency; make deterministic timing a selection criterion. Numeric limit pending approval. |
| REQ-LAT-002 | PROPOSED | Target below 250 µs from local analog input to analog output at 96 kHz. Retain 150 µs as a stretch goal. Test the agreed DSP load without intentional delay across the audio band. |
| REQ-LAT-003 | PROPOSED | Local live path independent of USB/network/application CPU delays and failures; maintain sample alignment. Test disconnects, stalls and reboot. |
| REQ-USB-001 | CONFIRMED | Provide one USB-C SuperSpeed USB 3.0 device port per module. Verify enumeration and sustained multichannel PC audio from a standalone module and the master of a linked group. |
| REQ-USB-002 | CONFIRMED | Windows ASIO support. Verify with chosen supported driver, target Windows versions and real DAWs. Resolve redistribution/licensing. |
| REQ-USB-003 | PROPOSED | Target up to 64 capture and 64 playback channels with 96 kHz as the primary rate. Investigate optional 192 kHz operation separately. Define supported formats, fallback and rate negotiation. |
| REQ-USB-004 | PROPOSED | Configurable USB send/return routing, direct hardware monitoring, overrun/underrun reporting, virtual soundcheck. |
| REQ-NET-001 | CONFIRMED | Provide one Gigabit Ethernet RJ45 marked CONTROL / LAN for wired access, control and monitoring without internet. Keep expansion connections separate. |
| REQ-NET-002 | CONFIRMED | Provide a built-in dual-band Wi-Fi hotspot with two external antenna connectors. Test both bands with supported clients freestanding and in a rack without an external router or internet. |
| REQ-NET-003 | PROPOSED | Authenticated multi-client control, live meters, reconnect/state sync, recovery and secure update. Define permissions and client count. |
| REQ-LINK-001 | CONFIRMED | Each module works independently and has dedicated LINK A and LINK B digital audio expansion ports, visually distinct from CONTROL / LAN. Chain identical modules under one master and one control view. Verify discovery, distributed processing, channel identity and targeted edits. |
| REQ-LINK-002 | CONFIRMED | Present linked inputs to the PC as one multichannel audio interface. Verify the master USB path with a single cable. Retain wired PC audio over Ethernet as a separate goal pending protocol and driver work. See the [group design](architecture/LINKED-MIXERS.md). |
| REQ-LINK-003 | PROPOSED | Synchronize units, align local and remote audio, preserve channel assignments during link faults and keep unaffected local inputs live. Set limits for drift, skew, delay and recovery before testing. |
| REQ-MON-001 | CONFIRMED | Hear a selected channel privately on phone or PC headphones while adjusting gain, EQ and compression. Display input levels and phantom state in software. Keep USB, LAN, synchronization and system status LEDs on the box with no per-input level LEDs. |
| REQ-MON-002 | PROPOSED | Independent PFL/AFL, raw/post-EQ/dynamics, main and AUX monitor taps and separate listener mixes. No change to PA or physical AUX. |
| REQ-MON-003 | PROPOSED | Measure remote end-to-end latency and jitter; define acceptable bounds per client. Use physical outputs for time-critical musician IEM. |
| REQ-HW-001 | CONFIRMED | Original electronic hardware development; KiCad-native design sources. |
| REQ-HW-002 | PROPOSED | Modular input/output boards, synchronized audio clock, power/reset isolation, watchdogs and safe output mute behavior. |
| REQ-HW-003 | PROPOSED | Run the live mixer from a dedicated supply with the computer disconnected. Verify startup, sustained simultaneous loads, input loss and recovery with the agreed phantom load. Supply location, voltage, rating and connector remain open. See the [power study](research/POWER.md). |
| REQ-MECH-001 | CONFIRMED | Design the stackable metal enclosure, guards, ventilation, panel marking and internal mounting together. Verify connector access with adjacent plugs fitted. Check the proposed finish and removable rack brackets on a mock-up. |
| REQ-MECH-002 | CONFIRMED | Provide a lightweight box that a sound engineer can carry between events, use freestanding and install in a rack. Verify carry weight, stability, rack fit and access with cables attached in [both setups](architecture/PRODUCT-CONCEPT.md#one-box-in-two-setups). Weight limits and rack dimensions remain open. |
| REQ-SYS-001 | CONFIRMED | Deliver a working mixer that integrates the enclosure, electronics, digital processing, firmware and applications. Verify the agreed live-show functions on the same assembled unit. |
| REQ-SRC-001 | CONFIRMED | Release the project's original editable designs, firmware and software for reuse, including commercial builds. Identify the sources, licenses and build instructions that correspond to each product release. |
| REQ-EXT-001 | PROPOSED | Optional local headphones with one level control, recording storage, third-party AES67 interoperability, advanced effects and touchscreen. Linking complete modules is covered by REQ-LINK-001–003. |

## Open acceptance parameters

Define maximum unit count, mono and stereo mix capacity, shared output routing, optional local cue, supported rates and USB formats, audio performance limits, latency measurement conditions, remote client counts and supported operating systems. Agree on weight limits for the unit and carry kit, installed dimensions, panel access, rack mounting, input power, simultaneous phantom demand, cooling, EMC, safety, cost and reliability targets before production PCB design.
