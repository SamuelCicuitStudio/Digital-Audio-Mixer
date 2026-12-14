# Development sequence and exit tests

[Status](FPGA-VALIDATION-REPORT.md) · [Test matrix](FPGA-TEST-PLAN.md) · [Product milestones](../../docs/ROADMAP.md)

The FPGA programme precedes selection of the remaining electronics. Preserve a working reference at each step. A phase closes only when its results, limitations and reproduction commands are recorded for the tested revision. Isolated arithmetic may be developed in parallel with the basic tool check. Further integration depends on the earlier gates.

| Phase | Build in order | Exit evidence |
| --- | --- | --- |
| 0 · Environment | Verify AMD part tables, ISE part and project, counter, Python vectors, scripts, resource and latency models | ISim, XST, translate, MAP, PAR and TRCE on the exact part and an internal constraint. Document uncovered paths. |
| 1 · DSP foundations | Signed PCM, rounding, gain, ramps, MAC, wider accumulator, streaming FIR, biquad, peak and RMS meters | Bit-exact regression, precision and stability study, routed resource and timing reports for representative widths. |
| 2 · Channel strip | DC and EQ sections, sidechain, gate, expander, compressor, peak limiting, de-esser, optional AGC/ALC and bypass | Compare impulse, spectra and gain envelopes. Route a representative strip and measure its schedule, resource use and switching behaviour. |
| 3 · Audio fabric | Sample banks, validity, routing compiler, fader, pan, sends, Main/AUX, groups, matrix, insert and atomic scene changes | Verify every local mask, 192-ID stress cases, allocation rejection, fan-out, mute, feedback control and deadline margins. |
| 4 · Audio interfaces | I²S/TDM RX/TX, alignment and CDC, behavioral ADC, DAC and USB peer | Channel integrity and bounded FIFO behaviour at each rate including offset, loss and recovery. No converter dependency. |
| 5 · BETTY-Link | Common frame and CRC, scheduling, insertion, extraction, forwarding, discovery, topology, clock discipline and faults | Simulate two, three and six boxes, every master position and both branches. Demonstrate bounded forwarding and controlled recovery before choosing a PHY. |
| 6 · Computer Ethernet | Python UDP peer, MAC, packet handling, timestamping, audio queues and Linux handoff | Reproduce duplex patterns with controlled loss, drift, reorder and management contention. Keep host driver work separate. |
| 7 · Mandatory integration | Merge validated profiles into one FPGA. Exercise all mandatory tasks with worst control and audio demand. | Regression, XST, MAP, PAR, constrained timing and resource audit, CDC review and per-rate deadline traces. Identify every remaining I/O assumption. |
| 8 · Advanced algorithms | Qualify one shared engine at a time using the [algorithm matrix](DSP-ENGINE.md) | Document algorithmic latency, state size, bandwidth, audio quality and combinations that pass. Reject overcommitted profiles. |
| 9 · Hardware extraction | Translate measured requirements into [component and PCB criteria](HARDWARE-REQUIREMENTS.md) | Review candidates, bank plan, pin constraints, power, recovery, thermal and timing budgets. Final hardware approval requires separate physical tests. |

## Next work package

1. Compare a 64-bit MAC against the 48-bit stress case. Verify cancellation after overload and quantify ordering error. Define rounding and clipping only at controlled output boundaries.
2. Build a parameterized direct FIR with an impulse identity, all-ones stress and bypass alignment. Test coefficient swaps and reset history. Count inferred DSP and BRAM versus taps.
3. Implement one second-order IIR section. Quantize a coefficient sweep for all rates and reject unstable poles. Record impulse error and low-level decay before cascading.
4. Add timestamped peak and RMS metering. Run the complete arithmetic regression, route the chain and report worst-case cycles before enabling dynamics.

Keep rates independent. A 96 kHz result cannot qualify 48 or 192 kHz, a six-unit graph or a physical audio path.
