# BETTY-Link protocol study

[Chain and channel map](../../docs/architecture/LINKED-MIXERS.md) · [Clock model](CLOCK-ARCHITECTURE.md) · [Test plan](FPGA-TEST-PLAN.md)

## Confirmed scope

LINK A and B use rear RJ45 connectors with CAT5e or CAT6 cables. Connect B to the next A. Both directions operate together. Support one to six identical units with a single master at any position. Keep these connections separate from computer NETWORK. Exclude SFP and SFP+. The electrical layer, framing and bit rates below remain experimental.

[Phase 5 results](PHASE-5-RESULTS.md) specify the tested encoding, forwarding schedule and limits. Physical integration remains open.

## Earlier sizing model

This model was used to estimate scale. The current RTL implements the [Phase 5 format](PHASE-5-RESULTS.md) with 72 slots in 325 bytes plus the separate grant below. Encode multibyte integers in network order. Separate this record from Ethernet headers, serial training, line coding and idle patterns. An adapter must deliver a complete validated record or an explicit erasure.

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

Reserve one fixed 20-byte message per direction per synchronized sample on the existing byte interface. Count clock zero as the tick. The RTL reserves phases 464 through 639 inclusive after the 325-byte audio record. Trigger the grant transmitter at phase 472. Only this interval is decoded by the grant receiver. This schedule assumes one byte per 125 MHz clock with bounded skew. A physical transport needs its own framing, latency and bandwidth checks.

| Byte offsets | Meaning, most significant byte first |
| --- | --- |
| 0–3 | ASCII BT, version 1, kind 8 |
| 4–7 | Active epoch |
| 8–11 | Low 32 bits of current frame |
| 12–13 | Active map generation |
| 14–15 | Four reserved zero bits, six requests, six grant bits. Bit zero corresponds to logical block zero. |
| 16–19 | Same CRC fold and complement as the audio codec over the first 16 bytes |

In [revision U](FPGA-ENGINEERING-AUDIT.md#b32), each end starts reporting at the first tick after reset. To transmit toward A, add the local request to B’s valid request bitmap from the preceding round. If the active map declares zero neighbors on B, use an empty branch. If it declares neighbors and B has no valid message, withhold the entire message toward A this round, including any grant. Apply the mirror rule toward B. Missing evidence propagates one hop per sample. Silence cannot certify the absence of a PC. Keep the 20-byte reservation even when no message is sent.

Use identical relay semantics on every unit. The wire format is unchanged. A supervisor must exclude older relays before enabling this mode because the packet cannot prove what those relays checked. Only the [timing leader originates a grant](INTEGRATION-INTERFACE.md#pc-connection-handoff). Its peers relay grants away from that leader. Require a current header, valid framing, matching CRC and at most one grant bit. A missing record clears received information at the next tick. This is fault detection within a trusted initialized line. A CRC cannot authenticate a malicious sender.

At 96 kHz the two records consume 345 bytes per sample or 264.96 Mbit/s per direction before transport overhead. At 192 kHz the same records use 529.92 Mbit/s. The idle windows are part of the scheduling constraint.

## Physical comparison

| Candidate | Trial | Evidence required |
| --- | --- | --- |
| External Gigabit PHY, RGMII and FPGA MAC | Dedicated Layer 2 frames, scheduled transmission, timestamp at MAC boundary | Include preamble, inter-frame gap, Ethernet overhead, PHY latency variation, clock crossing and forwarding per hop |
| Source-synchronous differential | Evaluate Artix-7 SelectIO/LVDS serialization, clock/data pair allocation and external drivers or receivers | Model duplex pair budget, termination, common-mode range, alignment, skew and framing overhead at 491.52, 614.4 and 768 Mbit/s |

Establish a test matrix for cable construction, reliable length, connectors, attenuation, inter-pair skew, jitter, voltage, temperature, alignment after reset and bit-error confidence over a recorded number of bits. Require an electrical review of line protection, ESD, EMI/EMC, isolation, ground offsets, hot plugging and accidental Ethernet or PoE connection before a direct-cable trial. No cable reach or signalling rate has been validated. Do not infer cable performance from FPGA pin timing.

## Measured transport window

[Two complete group controllers](../audit/flight.v) exchanged changing audio and a live gateway assignment over delayed ideal byte streams. The [sweep](../reports/audit/flight.json) checks 177 fixed delays from zero in each direction, 15 samples per delay at each of 48, 96 and 192 kHz. A result requires both remote words from the previous sample, the complete validity mask, equal buses and a unique correct gateway for the last four samples. Times below count the tick as cycle zero and observe signals after the active clock edge.

| 125 MHz cycles | Earlier schedule | Revised schedule through T |
| --- | ---: | ---: |
| Audio first through last byte | 4–328 | 4–328 |
| Zero-delay audio CRC accepted | 330 | 330 |
| Grant first through last byte | 360–379 | 472–491 |
| Contiguous passing delay for audio | 0–22 | 0–134 |
| Contiguous passing delay for grant | 0–67 | 0–147 |
| Joint additional delay at 8 ns per cycle | 176 ns | 1,072 ns |

On [revision U](../reports/audit/transport-U.json), the extra delay shared by both records must stay within **134 clocks**. Beyond that point a late audio byte can spoil the grant interval. If audio stays inside its own window, a separately delayed grant can still arrive up to 147 clocks late. The second sweep holds audio at 134 and varies just the grant in both directions. Count any PHY, framing and clock crossing delay against these limits.

One hop still consumes one sample for aligned remote presentation. After five hops that is 104.17, 52.08 or 26.04 µs at the three rates, before local conversion and buffering. This calculation assumes an aligned tick at every unit. A whole-frame store-and-forward adapter that adds 325 byte clocks cannot meet this schedule. Budget the **sum** of adapter, framing, PHY, cable, elastic buffer, skew and receive-validation delays inside 134 clocks and leave jitter margin. Validate missing, malformed and late records with independently clocked adapters. [Group regression](../reports/audit/flight-regression.json) uses ideal transport.

Each direction needs 132.48 / 264.96 / 529.92 Mbit/s for the two records. As a sizing example, add 38 bytes to the audio for Ethernet overhead and charge a full 84-byte minimum slot for the grant including gap. At 447 bytes per sample that takes 171.648 / 343.296 / 686.592 Mbit/s per direction. That leaves 313.408 Mbit/s of a nominal gigabit in the fastest case before discovery, synchronization and maintenance. Bytes per second alone cannot establish feasibility. Require bounded insertion windows, CRC erasure before use and a new sweep at the actual adapter boundary. No cable length follows from this simulation.

## Admission before map activation

On discovery the supervisor keeps the expected device IDs and their persistent logical blocks separate from cable order. The [reference admission check](../reference_models/membership.py) requires an exact roster, distinct IDs and slots, a common protocol version, locked sample rate, fresh epoch and map generation, and agreement about the preferred leader. The two nearest-first neighbour lists of every mixer must reconstruct the same line. Refuse a split, loop, missing member or extra member. Retain the old mapping outside the live path. Treat a deliberate roster change as a new session.

Each member declares its twelve actual input directions. Build the return bitmap only from fitted blocks and output positions and prohibit duplicate returns. Apply the [graph checks](../reference_models/control.py) using those masks and the elected computer gateway. No PC session is needed to approve a physical line. The idle leader can keep local USB. A new PC claim uses the RTL grant and requires an updated graph before releasing host returns. Keep LINK outputs muted until every controller acknowledges the same future map and clock lease. On loss, withdraw the lease, flush old playback and require a fresh aligned start. Local processing should continue independently.

[Tests](../tests/regression/test_membership.py) cover 720 physical orders and 720 report arrival orders separately, all five split points, inconsistent assignments, stale sessions and restoration. They exercise the trusted software policy. The FPGA has no global roster authority, authenticated discovery or autonomous allocator. Its local monitor cannot distinguish two boxes given the same logical slot by a faulty supervisor. The delay parameters are admission bounds derived from the synchronous experiment. They do not establish that physical links with independent timing pass.

### Renewing a map at the generation limit

The controller assigns a nonzero 32-bit LINK epoch to a session. Within that epoch, map 1 follows the unconfigured state. Each successful change increments the 16-bit map number by one. Zero means that no map is active. This number is separate from the eight-bit mixer scene generation and the NETWORK packet generation.

| Situation | Controller action | LINK result |
| --- | --- | --- |
| Epoch still zero | Establish the session before requesting a map | Reject stage and activate |
| Map 65,535 active | Keep that map while preparing a coordinated session restart | Reject map zero and keep 65,535 active |
| Fresh nonzero epoch agreed | Inhibit group paths, withdraw old grants and wait for the epoch change on every member. Recheck the roster, stage map 1, arm and verify the shared start. | Clear the former map. Reject stale commands. Admit the new map only after the normal checks. |

Never roll the map number back to one under the old epoch. The [command replay](../reports/audit/map-limit-Y.json) reaches all 65,535 active numbers through the public lease inputs. The [lease](../rtl/betty_link/management/map_lease.v) validates the IDs it receives locally. The supervisor must agree epoch freshness and the actual slot assignments across the line.

## Record deadlines and cable direction

The [timing revision sweep and admission cases](../reports/audit/transport.json) cover 140 directed segment positions across all gateway placements on lines of two through six. They measure T. The [U check](../reports/audit/transport-U.json) separates shared and independent delay above. The [compiler](../reference_models/control.py) was exercised 1,260 times across seven transports, three rates, three direction patterns and every line length and gateway. Counts in the segment table are calculated slot occupancy, separate from simulation.

On each side of a cut, count the upstream inputs. If the gateway is upstream, add all the positions reserved for NETWORK returns. With six units each set to six inputs, a cut after unit two carries 12 inputs toward B and 24 toward A. If the PC is on unit one, those directions can carry 48 and 24 occupied slots including 36 returns. Move it to unit six and they carry 12 and 60. All-input and all-output masks bound the trial. Both directions always send all 72 fields, including padding for invalid positions. Main, monitoring and matrix rows consume no additional wire positions. Transporting another bus would require a slot or a new profile.

For each direction and each record subtract the excess wire time over one byte per 8 ns from the measured delay window. Faster serialization earns no additional credit. Include framing and coding in wire time. Charge the worst remaining propagation, buffering, alignment, phase uncertainty, validation and guard to `adapter_ns`. The provisional calculations below assume zero such additional delay. Round remaining time **down** when allocating complete clocks.

| Candidate | Audio residual | Grant residual | First restriction |
| --- | ---: | ---: | --- |
| Raw 491.52 Mbit/s | −1,617.714 ns | 1,010.479 ns | Late at 48 and 96 kHz. Also over capacity at 192 kHz |
| Raw 614.4 Mbit/s | −559.771 ns | 1,075.583 ns | Late at all three rates |
| Raw 768 Mbit/s | 286.583 ns | 1,127.667 ns | At most 35 more complete core clocks on audio |
| 8b/10b at those three rates | Negative throughout | See [cases](../reports/audit/transport.json) | No rate clears both tests |
| Dedicated untagged gigabit, 38 and 64 extra bytes | 768 ns | 664 ns | Grant limits the shared allowance to 83 clocks |

The line still needs a means of discovery, clock messages and management. No extra traffic is reserved in these results beyond the embedded fields and grant. Never insert an unscheduled frame ahead of audio. Recheck the slot plan and bounded queues with actual transport traffic before deployment. A MAC or adapter must provide contiguous receive bytes at core speed and reject a bad record before use. Buffer priming and final FCS validation can consume all the residual time. A profile that clears this test is eligible for study only.

### Direct differential experiment

For one bit per edge and eight bits per parallel clock the three wire rates imply forwarded clocks of 245.76, 307.2 and 384 MHz and parallel clocks of 61.44, 76.8 and 96 MHz. Study OSERDESE2 and ISERDESE2 with training and bitslip per [UG471](https://docs.amd.com/api/khub/documents/IbGcnPFe6eF19RHma_Y~IA/content#page=161). [DS181 table 15](https://docs.amd.com/api/khub/documents/iAkxxTOk96ANLJqYf2hgrQ/content#page=15) lists 1,250 Mbit/s DDR and 680 Mbit/s SDR under its specified −2 LVDS conditions. Neither number qualifies this cable. One data and one clock pair in each direction use all four pairs. The [LVDS_25 output conditions](https://docs.amd.com/api/khub/documents/iAkxxTOk96ANLJqYf2hgrQ/content#page=11) require 2.375–2.625 V VCCO with 100 Ω test termination. The provisional 1.8 V PHY bank cannot directly drive this interface. Replan the bank or evaluate external drivers and receivers.

Record insertion loss, return loss, pair skew, eye opening and calibrated sampling phase across resets, cable reels, temperature and supply corners. Include differential termination, receiver common-mode limits and ground offsets in a protection and isolation review. Qualify shield treatment, connector surge, ESD, hot plug, EMI, Ethernet and PoE misconnections and same-end connections before use. Require invalid wiring to leave the line inactive. Count both directions separately. With zero errors in N independent bits, the one-sided 95% upper bound is `1 − 0.05^(1/N)`. Log burst errors and loss of lock separately. Validated distance and BER are unknown. Retain the PHY option until electrical and deadline evidence supports a choice.
