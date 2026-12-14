# Interfaces and ownership

[Architecture](FPGA-ARCHITECTURE.md) · [Clock domains](CLOCK-ARCHITECTURE.md) · [USB decision](../../docs/decisions/ADR-004.md) · [NETWORK decision](../../docs/decisions/ADR-010.md)

## Where each interface ends

| Path | FPGA work in this programme | Outside the FPGA |
| --- | --- | --- |
| Converters | I²S or TDM sample alignment, clocks, channel routing and errors | ADC and DAC silicon and analog electronics |
| USB-C | Send and receive **local** PCM over a board-level serial bus and report clock counts | USB PHY, USB 2.0 HS protocol, UAC2 endpoints, asynchronous feedback transmission and service run on an external controller. The separate proposed PD controller handles charging. |
| NETWORK | Ethernet MAC, audio packet scheduling, classification, buffering, timestamps and delivery to the audio fabric | An external Ethernet PHY drives the cable. Linux handles ordinary management. The PC runs the test peer and eventually the BETTY Virtual Soundcard and ASIO software. |
| LINK A/B | BETTY-Link framing, sample alignment, topology and forwarding between boxes | Cable transceivers and protection await electrical qualification. |

TDM means time-division multiplexing. It places several audio channels in successive slots on a short internal serial connection. The engineer plugs a computer into USB-C or NETWORK. There is no external TDM connector. Only NETWORK offers computer access to the full group.

## Local audio and USB

See [Phase 4](PHASE-4-RESULTS.md) for the implemented digital interfaces, test fixtures and CDC limits.

Use generic I²S and TDM RX/TX with separate bit clock, frame marker and data lanes. Test framing offset, polarity, channel ordering, signed alignment, silence padding, short frames and clock loss with behavioral endpoints. Evaluate 24-bit samples in 32-bit slots. For twelve slots per direction, TDM4 requires three data lines and TDM8 requires two with four spare positions. Include the two Main DAC channels separately in physical converter sizing. Fourteen analog outputs would need four TDM4 lanes or two TDM8 lanes if carried on one synchronous interface.

| Fs | TDM4 clock | TDM8 clock |
| ---: | ---: | ---: |
| 48 kHz | 6.144 MHz | 12.288 MHz |
| 96 kHz | 12.288 MHz | 24.576 MHz |
| 192 kHz | 24.576 MHz | 49.152 MHz |

An external controller owns USB 2.0 High-Speed device operation, UAC2 descriptors, endpoint scheduling, isochronous transfers, clock feedback and service isolation. The FPGA exchanges synchronous PCM and exposes timestamped frame counts and FIFO levels. Compare separate playback/capture buffers with per-direction high and low watermarks. Test lost feedback and missed USB service intervals. Silence starved playback and report lost capture samples without interrupting the analog path.

A standalone unit or the [current computer gateway](INTEGRATION-INTERFACE.md#pc-connection-handoff) exposes **only its local channels**. Disable USB audio on secondaries. Preserve the proposed PD charging output, subject to separate power and role validation. No USB host or protocol engine in FPGA. Neither USB MCU nor Linux processor is selected.

## Computer-facing NETWORK

See the [Phase 6 results](PHASE-6-RESULTS.md) for the tested byte interface and closed laboratory profile.

One external Gigabit Ethernet PHY serves computer audio and Linux management. Prototype the following FPGA path. Compare a hardware switch against integrated classification for management forwarding. Both options retain real-time audio and timing in FPGA logic.

```mermaid
flowchart LR
  PHY["Gigabit PHY"] <--> MAC["MAC and timestamps"]
  MAC --> C["Classify and validate"]
  C --> A["UDP PCM sequence and playout queues"]
  A --> FAB["Audio fabric"]
  C --> L["Bounded queue to Linux"]
  L --> TX["Scheduled transmit queues"]
  FAB --> P["Packetize with sample timestamps"]
  P --> TX
  TX --> MAC
```

Define a single address owner for ARP and IPv4 configuration. For the first model Linux supplies addresses and neighbour state. The FPGA validates Ethernet, IP and UDP type, lengths, checksums and configured stream identity. Reject unexpected fragmentation, stale epochs, out-of-window counters and bad channel counts. Deliver management to Linux through bounded queues. Reserve capacity for discovery, ARP and control under peak audio load. Quantify blocking by an already transmitting management frame.

Prototype a packet header containing version, stream, generation, sequence, starting sample, rate, channel count and frames per packet. Limit packet size by negotiated payload and latency. Track gaps, duplicates, reorder window, timestamp error, buffer fill and host drift per stream. Test capture and playback independently. Discard stale playback and ramp missing streams to silence. Do not retry expired audio.

Phase 6 starts with a Python PC sender/receiver and deterministic PCM loopback on a test link. Compare exact channel patterns and counters under injected loss, corruption, jitter and ppm mismatch. Only then integrate FPGA UDP, pacing and management contention. The eventual BETTY Virtual Soundcard and Windows ASIO endpoint are separate PC software deliverables.

## Management and supervision

Propose versioned control mailboxes with command ID, generation, application sample, payload length, checksum and completion status. Stage, validate, commit or reject. Expose read-only active configuration, fault counters, last applied generation and meter snapshots. Linux cannot write active coefficients asynchronously. Bound all accesses and keep a supervisor mute independent of management responsiveness. Validate gain and phantom state, safe relay sequencing, rail faults and temperature before unmuting. Transport and processor choices remain open.
