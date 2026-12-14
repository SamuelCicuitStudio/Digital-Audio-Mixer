# Memory and isolation

[Resource limits](FPGA-RESOURCE-BUDGET.md) · [Fabric](AUDIO-FABRIC.md) · [Hardware gates](HARDWARE-REQUIREMENTS.md)

## First sizing exercise

Size BRAM by depth, ports and clock domains after calculating raw bytes. These examples use one 32-bit word per sample and provide lower bounds.

| Allocation | Example | Raw bytes |
| --- | --- | ---: |
| Tagged signal banks, samples only | 192 × 2 frames × 4 | 1,536 |
| Two dense routing gain tables | 192 × 32 × 2 × 4 | 49,152 |
| Six biquads per stream | 192 × 6 × (5 × 4 coefficient bytes + 2 × 8 state bytes) | 41,472 |
| 1 ms sample alignment at 96 kHz | 192 × 96 × 4 | 73,728 |
| 100 ms delay on 12 channels at 96 kHz | 12 × 9,600 × 4 | 460,800 |
| One second on 12 channels at 96 kHz | 12 × 96,000 × 4 | 4,608,000 |

The last example exceeds the entire device BRAM. Keep real-time states, short delays, routing, coefficients, dynamics, metering, control registers, packet FIFOs and alignment local. Still budget validity bits, shadow states, timestamps, history, meter snapshots, network burst depth and memory duplication. Measure post-map RAM use and read/write conflicts under the worst graph.

## Proposed simulation interface

For optional history, model a clocked request with `valid, ready, write, address, length, tag, data, last` and a return channel with `valid, ready, tag, data, last, error`. Hold payload stable until accepted. Define byte addresses and whole 32-bit words initially. Require ordering within a tag, bound outstanding requests per client and reject ranges outside that client's allocation. The model must vary service latency, refresh gaps, backpressure and faults. Verify reset cancellation and stale response rejection by generation.

Use a deadline-aware arbiter with bounded bursts. Late data invalidates the wet return. Preserve an aligned dry path. Long delay, echo, reverb, extended FIR, adaptive filters, FFT history and large host buffers must justify bandwidth and capacity independently. Read plus write of 12 delay lines alone uses 9.216 MB/s at 96 kHz before overhead. A 256 MB DDR3 device is one comparison point. No controller, memory part or bus width has been selected.
