# Linked mixers as one sound board

[Panel layout](PRODUCT-CONCEPT.md#one-box-in-two-setups) · [Requirements](../REQUIREMENTS.md) · [Architecture](SYSTEM.md) · [Verification](../validation/TEST-PLAN.md)

**Goal.** Connect several identical mixers and give the engineer one control surface and the recording computer one multichannel audio device. The PC must be able to use a wired Ethernet connection as well as the planned USB audio connection. The design below is a proposal for a two-unit prototype.

![One PC connects by Ethernet or USB to mixer A. A NET 2 connects to B NET 1. A supplies PC inputs 1–16 and B supplies 17–32.](linked-mixers.svg)

[Open the full drawing](linked-mixers.svg)

## How to connect the boxes

1. Power each mixer separately. Assign mixer A as the lead unit. Either box should also work on its own.
2. Run one Ethernet cable from **A NET 2** to **B NET 1**. Audio, timing and control travel over this link. Leave B NET 2 open. A longer line would continue to C NET 1, subject to testing. The proposed chain has no return cable to A.
3. Choose one audio connection from the PC to A. In both cases, use A's hotspot for a phone. B's hotspot stays off while it is a member of the group.

| PC connection | How the engineer controls the show | What the recording application should see |
| --- | --- | --- |
| Wired Ethernet to A NET 1 | The control app reaches A and B over this cable. | A compatible PC audio driver receives the group's network streams and exposes one multichannel interface to the recording application, with ASIO on Windows as the target. |
| SuperSpeed USB to A | A proposed USB control interface shares this cable with USB audio. Network control remains available over NET 1 or Wi-Fi. | A presents one USB audio device with the group's channel map. A gathers B's audio over the inter-box cable. Only A has a USB connection to the PC. |

An Ethernet link alone does not give recording software an audio device. We still need a network audio protocol, clock synchronization and compatible host software. The phone's Wi-Fi stream is for private listening. The wired links carry the full set of recording channels.

## Follow input 17

| Physical source in this example | Control app | Recording device |
| --- | --- | --- |
| A inputs 1–16 | Channels 1–16 | Inputs 1–16 |
| B input 1 | Channel 17 | Input 17 |
| B inputs 2–16 | Channels 18–32 | Inputs 18–32 |

Plug a vocal mic into **B input 1**. The engineer can adjust its preamp from channel 17, send it to A's main speakers or monitors, hear it privately on the phone and record it on track 17. Selecting the private cue must leave the other mixes unchanged. The example doubles the available inputs. Playback channel count, shared outputs and additional mix capacity need separate decisions.

Save each mixer's identity and channel assignment with the show. Confirm the group before opening the audio device. Keep the assignments fixed during recording. A replacement box should require explicit mapping before it can inherit saved gain, routing or phantom settings.

## What must run inside each box

| Function | Proposed behavior | Evidence still needed |
| --- | --- | --- |
| Network ports | Two bidirectional Ethernet ports. NET 1 faces upstream and NET 2 faces the next unit. Budget for the switch or forwarding logic, port protection, indicators, power, heat and space for two fitted plugs. | Carry all simultaneous streams with bounded forwarding delay. Compare a chain with a switched star if more boxes are needed. |
| Time and audio | A provides the group's timing reference. B follows it and sends time-aligned samples. A aligns local and remote inputs before combining them. | Measure clock drift, skew, packet loss, buffering, alignment delay and the time to regain lock. Select the synchronization method after testing. |
| Live mix | A runs the shared mix and forwards controls to B. Neither the PC nor the phone is required to sustain a configured mix. | Prove that the processing engine, memory and audio links can handle the full group. Account for the effect of alignment on A's own live path. |
| Host interface | A exposes one stable channel map per agreed operating mode. Use a single active host audio path in the first prototype. | Verify discovery, naming, sample rates, driver compatibility, licensing, channel limits and recovery on the intended PC. |

### First bandwidth check

With 96 kHz audio and four bytes per sample, 16 capture streams from B to A require `16 × 96,000 × 4 × 8 = 49.152 Mbit/s`. The combined 32-channel capture from A to the PC needs **98.304 Mbit/s** of audio payload. These are two different links. Budget each direction separately and add playback, other audio, timing, control, packet overhead and headroom. This arithmetic alone cannot establish a link speed or chain limit.

Measure three delays separately. Compare A input to A output with the [local budget](LATENCY-BUDGET.md), B input to A output with a new linked-path limit, and B input to PC capture with the selected driver buffers. The local 250 µs proposal has no measured basis for a linked route.

## If a cable or box fails

| Event | Proposed behavior during the show |
| --- | --- |
| B disappears or loses sync | Flag B offline, mute its affected feeds without a burst and keep slots 17–32 reserved and silent. Keep A's inputs playing. Check identity, timing and saved routing before restoring B with a controlled ramp. |
| The PC or phone disconnects | Recording or remote control can stop. The local mix and A–B timing should continue independently. |
| A loses power | The single computer interface and mixes hosted by A are lost. No automatic takeover is assumed. |
| A middle unit fails in a longer chain | Downstream units may become unreachable. Do not promise redundancy. Verify any longer topology before offering it. |

## Reference checks

Checked 13 December 2026 for [R12](../research/README.md). These examples identify work to test. The project has selected no network protocol or driver.

- The [Yamaha DME7 reference manual, “Daisy-chain connection”](https://manual.yamaha.com/pa/processor/dme7/en/04_about_dante_en.html) describes accumulating delay and the effect of a broken cable in one commercial implementation. Its limits apply to that implementation.
- The [Audinate Dante Virtual Soundcard guide, version 4.5.x, “About Dante Virtual Soundcard”](https://dev.audinate.com/GA/dvs/userguide/webhelp/content/about_the_dante_virtual_soundcard.htm) illustrates how software exposes Ethernet audio to Windows ASIO applications. No dependency on that product is assumed. Compare open implementations and distribution terms before [ADR-010](../decisions/README.md).
