# BETTY-Link protocol study

[Chain and channel map](../../docs/architecture/LINKED-MIXERS.md) · [Clock model](CLOCK-ARCHITECTURE.md) · [Test plan](FPGA-TEST-PLAN.md)

## Confirmed scope

LINK A and B use rear RJ45 connectors with CAT5e or CAT6 cables. Connect B to the next A. Both directions operate together. Support one to six identical units with a single master at any position. Keep these connections separate from computer NETWORK. Exclude SFP and SFP+. The electrical layer, framing and bit rates below remain experimental.

[Phase 5 results](PHASE-5-RESULTS.md) specify the tested encoding, forwarding schedule and limits. Physical integration remains open.

## Proposed common record

Use one logical record per sample per direction for initial models. Encode multibyte integers in network order. Separate this record from Ethernet headers, serial training, line coding and idle patterns. An adapter must deliver a complete validated record or an explicit erasure.

| Field | Bytes | Interpretation |
| --- | ---: | --- |
| Magic, version, kind | 4 | Two-byte identifier and one byte each for protocol version and class |
| Epoch, sequence | 8 | Two wrapping 32-bit counters. Sequence is per direction. Epoch changes on master restart. |
| Sample ID | 8 | Unsigned master sample counter |
| Map generation, slot count | 4 | Two 16-bit words. Reject unknown maps and impossible sizes. |
| Validity | ceil(slots / 8) | Bit 0 marks slot 0 in each group of eight. Clear unused bits. |
| Samples | 4 × slots | Fixed slot order for this generation. Silence in inactive slots. |
| CRC | 4 | Candidate CRC-32/ISO-HDLC over all preceding bytes. Freeze byte order and check vectors before RTL. |

At 96 kHz, 60 slots take 276 bytes or 211.968 Mbit/s per direction. A 192-slot stress record occupies 820 bytes, 629.760 Mbit/s, or 6.56 µs at a raw 1 Gbit/s before physical and Ethernet overhead. It cannot fit a 614.4 Mbit/s path at that rate. At 192 kHz that stress case exceeds a gigabit even before overhead. Link profiles need their own admission checks. Internal stream count does not dictate wire slots.

## Scheduling and recovery

1. Exchange neighbour IDs and port orientation. Propagate ordered unit IDs, reject duplicate IDs, loops or more than six units, and select the configured master with a deterministic tie-break. A partition must invalidate the former epoch before adopting another master.
2. The master assigns stable logical IDs and independent slot maps for both branches. Stage maps with a generation and future commit sample. Use acknowledged, bounded retries for discovery, configuration and status only.
3. Reserve fixed audio windows and separate bounded management windows. Extract subscribed remote data and insert local slots. Forward in both directions without waiting for an acknowledgement. Compare whole-record buffering with cut-through forwarding. A late CRC failure must invalidate speculative data before it reaches a DAC.
4. Track sequence gaps modulo 2³², sample identity, age, per-slot validity, errors, clock lock and buffer levels. Drop duplicates and wrong epochs. Mute missing routes, maintain other local sources, report broken edges and rejoin through discovery, clock acquisition and a new aligned start.

## Gateway grant

Once per synchronized sample, send a fixed 20-byte message on each direction of the existing byte interface. Count clock zero as the tick. Reserve clocks 352 through 447 inclusive after the 325-byte audio record. Start the grant transmitter at clock 360. Only this interval is decoded by the grant receiver. This schedule assumes one byte per 125 MHz clock with bounded skew. A physical transport needs its own framing, latency and bandwidth checks.

| Byte offsets | Meaning, most significant byte first |
| --- | --- |
| 0–3 | ASCII BT, version 1, kind 8 |
| 4–7 | Active epoch |
| 8–11 | Low 32 bits of current frame |
| 12–13 | Active map generation |
| 14–15 | Four reserved zero bits, six requests, six grant bits. Bit zero corresponds to logical block zero. |
| 16–19 | Same CRC fold and complement as the audio codec over the first 16 bytes |

Forward requests to the opposite port with the local bit added. Only the [timing leader originates a grant](INTEGRATION-INTERFACE.md#pc-connection-handoff). Its peers relay grants away from that leader. Require a current header, valid framing, matching CRC and at most one grant bit. A missing record clears received information at the next tick. This is fault detection within a trusted initialized line. A CRC cannot authenticate a malicious sender.

At 96 kHz the two records consume 345 bytes per sample or 264.96 Mbit/s per direction before transport overhead. At 192 kHz the same records use 529.92 Mbit/s. The idle windows are part of the scheduling constraint.

## Physical comparison

| Candidate | Trial | Evidence required |
| --- | --- | --- |
| External Gigabit PHY, RGMII and FPGA MAC | Dedicated Layer 2 frames, scheduled transmission, timestamp at MAC boundary | Include preamble, inter-frame gap, Ethernet overhead, PHY latency variation, clock crossing and forwarding per hop |
| Source-synchronous differential | Evaluate Artix-7 SelectIO/LVDS serialization, clock/data pair allocation and external drivers or receivers | Model duplex pair budget, termination, common-mode range, alignment, skew and framing overhead at 491.52, 614.4 and 768 Mbit/s |

Establish a test matrix for cable construction, reliable length, connectors, attenuation, inter-pair skew, jitter, voltage, temperature, alignment after reset and bit-error confidence over a recorded number of bits. Require an electrical review of line protection, ESD, EMI/EMC, isolation, ground offsets, hot plugging and accidental Ethernet or PoE connection before a direct-cable trial. No cable reach or signalling rate has been validated. Do not infer cable performance from FPGA pin timing.
