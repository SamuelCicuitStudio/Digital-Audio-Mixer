# FPGA validation plan

[Run commands](../README.md) · [Evidence](FPGA-VALIDATION-REPORT.md) · [Product validation](../../docs/validation/TEST-PLAN.md)

## Automated checks available

| Test | Oracle | Pass condition |
| --- | --- | --- |
| [Python unit tests](../tests/regression/test_arithmetic.py) | Exact fractions, directed reset, MAC overflow and scheduler calculations | All assertions pass |
| [Counter](../simulation/unit/tb_probe.v) | Independent expected counter | 70,000 edges including stall, wrap and reset match |
| [Quantizer](../simulation/unit/tb_round_sat.v) | Absolute-value rounding at reduced width | Every 12-bit input matches signed 7-bit output and clip flag |
| [Arithmetic integration](../simulation/integration/tb_arithmetic.v) | [Vector generator](../tests/vectors/generate.py), independent float and integer results | At every edge compare ramp, valid, output sample, both clips and raw accumulator including stalls and resets |
| [Implementation](../scripts/ise.sh) | XST, translation, MAP, PAR and routed TRCE | Both tops target the selected part, route completely and meet the internal constraint with nonzero path coverage |

Run the same generated file through both simulators. Seed 0xB377 drives white noise, frequency-shaped pink-like noise and random control changes. Additional stimuli cover zero, full scale, polarity, half ties, single-code steps, sine, impulse, step response, sweep, clipping of both signs, mid-flight reset and bypass. The vector manifest records counts and a SHA-256 digest. Preserve it with failures and minimize the first failing transaction. Self-checks compare unknowns with case inequality. Require a completion marker even if a simulator exits normally on failure.

## Qualification matrix

| Gate | Stress and fault injection | Required evidence |
| --- | --- | --- |
| DSP, F02 | DC, silence after impulse, extremes, random and correlated inputs, simultaneous ramps, coefficient transitions, extreme filters and linked channels | Float error, exact fixed-point match, latency per path, pole stability, overload and recovery. Document audio tolerances before judging quality. |
| Fabric, F01–03 | 4,096 direction masks, invalid IDs, feedback cycles, dense and sparse routes, maximum sends, stale sources and interrupted scene commits | Sample-ID scoreboard, bounded job completion, correct mute and no partial updates |
| Serial and CDC, F01/F04/F07 | Random phase and clock drift, framing slips, missing clocks, FIFO overflow and underflow, USB attach/detach and asynchronous reset | Per-domain assertions, CDC review, continuity on independent routes and measured recovery |
| Link, F04–05 | Two, three and six nodes, every master location, wrap, broken cables, reconnection, master loss, skew, duplicate IDs, missing/corrupt frames and stale topology | Check identity, channel order, validity, counters, CRC, time alignment, hops, reset and relock by epoch |
| NETWORK, F06 | Concurrent capture, playback, control floods on lab fixtures, drops, reorder, corruption, packet bursts, stalled Linux and drift | Queue high-water marks, timestamp and sample traces, deterministic scheduling and bounded management service |
| Supervisor, F07–09 | Reset each domain while streaming, force memory stalls, delayed commands and expired generations | Local continuity when clocks remain valid, no stale output, selective mute and diagnostic counters |
| Full integration, V02–04/V15/V23 | All required features together at each supported profile, rate and clock | Independent simulation, synthesis, routed timing, external constraints and measured analog latency records |

Store reproducible seeds, expected and observed values, profile, tool release, source revision, constraints and pass/fail status with each result. Separate presynthesis estimates, post-route data and bench measurements. No manually inspected waveform closes a gate. No final pin assignments or programming files are required during this phase.
