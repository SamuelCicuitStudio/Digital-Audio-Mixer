# Product requirements — baseline 0.1

Confirmed means the feature was requested in the conversation; numeric targets are separately marked proposed. No item is verified in hardware.

| ID | Status | Requirement / acceptance direction |
|---|---|---|
| REQ-AUD-001 | CONFIRMED | Accept balanced XLR microphone audio, digitize and process it. Confirm gain range, input impedance, max input, EIN, THD+N and channel count. |
| REQ-AUD-002 | PROPOSED | Per-input switchable 48 V phantom, digitally controlled analog gain, line input and appropriate fault/hot-plug protection. Validate electrical and audio performance. |
| REQ-AUD-003 | CONFIRMED | Physical main/FOH and auxiliary/IEM outputs with independent mixes. Verify routing and isolation. |
| REQ-AUD-004 | PROPOSED | Channel EQ, gate, compression, limiter, pan, mute, fader, configurable routing, metering and independent taps. Define full-load processing profile. |
| REQ-LAT-001 | CONFIRMED | Minimize local input-to-output latency; make deterministic timing a selection criterion. Numeric limit pending approval. |
| REQ-LAT-002 | PROPOSED | Standard analog-to-analog path ≤250 µs at 96 kHz; stretch ≤150 µs. Test with full defined channel processing, no intentional delay; characterize across audio band. |
| REQ-LAT-003 | PROPOSED | Local live path independent of USB/network/application CPU delays and failures; maintain sample alignment. Test disconnects, stalls and reboot. |
| REQ-USB-001 | CONFIRMED | True SuperSpeed USB 3.0 device interface for PC audio, not just USB host capability. Confirm enumeration and sustained audio streaming. |
| REQ-USB-002 | CONFIRMED | Windows ASIO support. Verify with chosen supported driver, target Windows versions and real DAWs. Resolve redistribution/licensing. |
| REQ-USB-003 | PROPOSED | Bidirectional 32×32 audio at 96 kHz baseline; investigate 48/192 kHz and greater channel counts. Define fallback and rate negotiation. |
| REQ-USB-004 | PROPOSED | Configurable USB send/return routing, direct hardware monitoring, overrun/underrun reporting, virtual soundcheck. |
| REQ-NET-001 | CONFIRMED | Ethernet for remote access and live control. Verify wired operation with no internet. |
| REQ-NET-002 | CONFIRMED | Built-in Wi-Fi hotspot for local access without external router or internet. Provide an antenna system and verify coverage with supported clients freestanding and in a rack. Antenna type, count and location remain open. |
| REQ-NET-003 | PROPOSED | Authenticated multi-client control, live meters, reconnect/state sync, recovery and secure update. Define permissions and client count. |
| REQ-LINK-001 | CONFIRMED | Chain mixer units over wired Ethernet. Discover and control their inputs from a single mixer view. Verify grouping, channel identity and correct targeting of controls. |
| REQ-LINK-002 | CONFIRMED | Present the linked inputs as one multichannel PC audio device, including over wired Ethernet. Verify simultaneous distinct recordings from both units through one selected interface. The [two-box proposal](architecture/LINKED-MIXERS.md) also uses the lead unit's USB connection. |
| REQ-LINK-003 | PROPOSED | Synchronize units, align local and remote audio, preserve channel assignments during link faults and keep unaffected local inputs live. Set limits for drift, skew, delay and recovery before testing. |
| REQ-MON-001 | CONFIRMED | Select and hear a microphone/channel signal on a phone or PC while adjusting sound. Verify actual live stream, not only meter data. |
| REQ-MON-002 | PROPOSED | Independent PFL/AFL, raw/post-EQ/dynamics, main and AUX monitor taps and separate listener mixes. No change to PA or physical AUX. |
| REQ-MON-003 | PROPOSED | Measure remote end-to-end latency and jitter; define acceptable bounds per client. Use physical outputs for time-critical musician IEM. |
| REQ-HW-001 | CONFIRMED | Original electronic hardware development; KiCad-native design sources. |
| REQ-HW-002 | PROPOSED | Modular input/output boards, synchronized audio clock, power/reset isolation, watchdogs and safe output mute behavior. |
| REQ-HW-003 | PROPOSED | Run the live mixer from a dedicated supply with the computer disconnected. Verify startup, sustained simultaneous loads, input loss and recovery with the agreed phantom load. Supply location, voltage, rating and connector remain open. See the [power study](research/POWER.md). |
| REQ-MECH-001 | CONFIRMED | Design the exterior shape, panels, markings, enclosure and internal mounting as part of the mixer. Verify fit and connector access with the assembled boards and cables. Dimensions, materials and tolerances remain open. |
| REQ-MECH-002 | CONFIRMED | Provide a lightweight box that a sound engineer can carry between events, use freestanding and install in a rack. Verify carry weight, stability, rack fit and access with cables attached in [both setups](architecture/PRODUCT-CONCEPT.md#one-box-in-two-setups). Weight limits and rack dimensions remain open. |
| REQ-SYS-001 | CONFIRMED | Deliver a working mixer that integrates the enclosure, electronics, digital processing, firmware and applications. Verify the agreed live-show functions on the same assembled unit. |
| REQ-SRC-001 | CONFIRMED | Release the project's original editable designs, firmware and software for reuse, including commercial builds. Identify the sources, licenses and build instructions that correspond to each product release. |
| REQ-EXT-001 | PROPOSED | Optional recording storage, third-party AES67 interoperability, dedicated expansion hardware, advanced effects and touchscreen. Linking complete mixer units is covered by REQ-LINK-001–003. |

## Open acceptance parameters

Define physical channel counts, mono and stereo AUX mixes, main and headphone outputs, sample rates, USB formats, audio performance limits, latency measurement conditions, remote client counts and supported operating systems. Agree on weight limits for the unit and carry kit, installed dimensions, panel access, rack mounting, input power, simultaneous phantom demand, cooling, EMC, safety, cost and reliability targets before production PCB design.
