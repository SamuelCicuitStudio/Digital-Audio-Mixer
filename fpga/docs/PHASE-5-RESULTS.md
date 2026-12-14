# Phase 5 · BETTY-Link digital experiment

[Wire record and capacity](../reports/implementation/S026.json) · [Chain](../reports/implementation/S026-chain.json) · [Control and timestamps](../reports/implementation/S026-lease.json)

## The record in this experiment

The [Python codec](../reference_models/link.py) and [Verilog codec](../rtl/betty_link/protocol/link_codec.v) implement the [common record](BETTY-LINK-PROTOCOL.md). The first four bytes are 42 54 01 01 in hexadecimal. Sequence equals the low 32 bits of the 64-bit sample ID. Each slot holds signed PCM24 in the high bits followed by a zero byte. Muted slots are all zero. Send validity byte zero first and slot zero in its least significant bit. Use reflected CRC-32/ISO-HDLC with initial and final XOR 0xffffffff and send the resulting four bytes most significant first. The golden record ends in e6 1d 14 7d.

The adapter presents one contiguous record with first and last flags. Open one receive window per sample. Discard malformed length, gaps in the byte stream, illegal padding, mismatched header, repeated valid records and CRC failures. Keep the slot decoder idle until the entire record has arrived. Wait until the last check before consuming any incoming sample. The outgoing scheduler emits one byte per core clock. No audio acknowledgements, retries or controller intervention occur. No cut-through forwarding is enabled.

## Alignment on a line

For either direction let r be the number of upstream units. A [directional engine](../rtl/betty_link/forwarding/link_path.v) transmits sample N−r on tick N. It combines the upstream record received during tick N−1 with the local input saved r ticks earlier. The opposite direction runs in parallel with rank U−1−r. Both sides keep eight history entries and return sample N−(U−1). Suppress unfilled histories after reset. A rejected upstream record erases only its contribution. Local insertion and the other direction continue.

| Units | Master placements tested | Aligned slot comparisons | Delay in samples | Delay at 96 kHz |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 2 | 2,016 | 1 | 10.42 µs |
| 3 | 3 | 4,536 | 2 | 20.83 µs |
| 6 | 6 | 18,144 | 5 | 52.08 µs |

[The chain bench](../simulation/system/tb_chain.v) instantiates all eleven units in three independent lines. It checks both directions simultaneously, alternating slot validity, low-word wrap, corrupted traffic on one edge, directional loss counters, duplicate IDs, partition, reconnection, master timeout, excessive phase error and fresh epoch acquisition. Each unit sees the same intended sample time after fill. The test uses position as the logical slot assignment while connected. Production maps must bind persistent unit IDs to slots across topology changes. Keep broken units muted until a fresh map activates.

## Discovery, control and time

- [Line discovery](../rtl/betty_link/management/line_map.v) propagates ordered 16-bit IDs during management polls. Three stable polls qualify a map. Zero, duplicates and length above six invalidate it. Prefer the requested master. Otherwise elect the lowest ID. A split must be reported by the port adapter through empty neighbour advertisements.
- The management model uses BT version 1, a one-byte kind (hello 2, sync 3, stage 4, ACK 5, status 6, activate 7), epoch, ID, generation and a 64-bit value with CRC. The Python controller bounds stage attempts to three per neighbour. [Map control RTL](../rtl/betty_link/management/map_lease.v) handles decoded commands, retries, expiry and exact application time. Physical management serialization, reliable distribution of activation and production identity storage remain open.
- [Four timestamps](../rtl/synchronization/link_stamps.v) estimate path delay and phase from wrap-safe signed differences with a symmetric-path assumption. Tests sweep 201 offsets at 83 ticks of propagation and reject negative delay. The separate Python feedback experiment applies ±50 and ±100 ppm with ±1 tick path variation. Worst absolute residual over the final 100 of 500 iterations is below 0.125 tick in that model. This is a simulated control model only.
- [Lock controller](../rtl/synchronization/link_sync.v) requires a new nonzero epoch and a future common start. Three prior ticks within two clocks and a good start tick enter run. It limits the trim request to ±250 codes. It holds over two absent heartbeats, invalidates the third and drops lock for error beyond eight clocks. The bench supplies a common core clock, sample index and heartbeat and exercises these transitions. A physical clock-recovery loop and trim calibration remain unverified.

## Line-rate study

Each 72-slot direction carries 325 bytes per sample, including the common CRC. At a hypothetical byte per 125 MHz tick this takes 2.6 µs. The alignment delay includes forwarding. Do not add five more serialization intervals to the table above if the adapter meets each hop deadline.

| Rate | Record load per direction | With 38 extra Ethernet bytes | Raw occupancy at 491.52 / 614.4 / 768 Mbit/s |
| --- | ---: | ---: | --- |
| 48 kHz | 124.8 Mbit/s | 139.392 Mbit/s | 25.39% / 20.31% / 16.25% |
| 96 kHz | 249.6 Mbit/s | 278.784 Mbit/s | 50.78% / 40.63% / 32.50% |
| 192 kHz | 499.2 Mbit/s | 557.568 Mbit/s | 101.56% / 81.25% / 65.00% |

The direct differential estimates exclude coding, training, idle and management. The Ethernet calculation includes preamble, header, FCS and interpacket gap. Reject the 491.52 Mbit/s direct case at 192 kHz even before overhead. The 192-slot stress record needs 1,317.888 Mbit/s with Ethernet overhead at 192 kHz. Neither line rate nor cable reach has been demonstrated. Review the [physical checklist](BETTY-LINK-PROTOCOL.md) before choosing either implementation.

## Reproduce

Run [host preparation](../README.md), then `bash scripts/verify.sh isim link lease chain` and `bash scripts/verify.sh iverilog link lease chain` from `fpga`. The full chain with 22 simultaneous directions takes longer than the individual benches. Export each name via `python scripts/evidence.py NAME build/isim.XXXXXX build/iverilog.XXXXXX build/NAME.json` with actual directories. For `link` add `--study build/link_study.json`. The two HDL simulators and 24 Python tests cover this phase cumulatively. No physical timing or cable approval follows.
