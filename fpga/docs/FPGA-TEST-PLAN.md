# FPGA validation plan

[Run commands](../README.md) · [Evidence](FPGA-VALIDATION-REPORT.md) · [Product validation](../../docs/validation/TEST-PLAN.md)

## Automated checks available

| Test | Oracle | Pass condition |
| --- | --- | --- |
| [Python unit tests](../tests/regression/test_arithmetic.py) | Exact fractions, directed reset, MAC overflow and scheduler calculations | All assertions pass |
| [Counter](../simulation/unit/tb_probe.v) | Independent expected counter | 70,000 edges including stall, wrap and reset match |
| [Quantizer](../simulation/unit/tb_round_sat.v) | Absolute-value rounding at reduced width | Every 12-bit input matches signed 7-bit output and clip flag |
| [Arithmetic integration](../simulation/integration/tb_arithmetic.v) | [Vector generator](../tests/vectors/generate.py), independent float and integer results | At every edge compare ramp, valid, output sample, both clips and raw accumulator including stalls and resets |
| [Wide MAC](../simulation/unit/tb_mac_width.v) | Exact signed total and a separate 48-bit saturating sum | Compare all 768 products including both cancellation orders |
| [Filter primitives](../simulation/unit/tb_filters.v) | Integer FIR and direct-form I biquad | Compare results, flags and valid edges for 1,024 independent stimuli while changing busy inputs |
| [16-tap FIR](../simulation/unit/tb_fir_limits.v) | Directed impulse, all-ones, extreme products, bypass, reset and coefficient swaps | 53 checks including the positive 2⁶⁶ sum |
| [Meter](../simulation/unit/tb_meter.v) | Integer square root, unsigned absolute peak and wrapping tag | 64 consecutive 32-sample windows, one input per clock, reset during root extraction |
| [Combined lane](../simulation/integration/tb_foundations.v) | Independent transaction model | Verify internal FIR and IIR results, PCM, clipping, wide sum, snapshots, busy writes and four reset interruptions |
| [Decay](../simulation/unit/tb_decay.v) | Three 20 Hz impulse tails | Require an active response followed by exact zero over the final 1,024 outputs per rate |
| [Implementation](../scripts/ise.sh) | XST, translation, MAP, PAR and routed TRCE | All three tops target the selected part, route completely and meet the internal constraint with nonzero path coverage |

Run the same generated file through both simulators. The [Phase 1 generator](../tests/vectors/foundations.py) starts at seed 0xB378. Seed 0xB377 drives white noise, frequency-shaped pink-like noise and random control changes. Additional stimuli cover zero, full scale, polarity, half ties, single-code steps, sine, impulse, step response, sweep, clipping of both signs, mid-flight reset and bypass. The vector manifest records counts and a SHA-256 digest. Preserve it with failures and minimize the first failing transaction. Self-checks compare unknowns with case inequality. Require a completion marker even if a simulator exits normally on failure.

The historical [Phase 2](PHASE-2-RESULTS.md) fixture adds exact stereo frame comparison, invalid uploads, automatic gain freeze, live coefficient replacement, spectral error, tail and attack/hold/release checks. Run both benches using the linked commands.

[Phase 3](PHASE-3-RESULTS.md) runs the vector and live-update benches against a graph model, including cycle counts and misuse of the configuration interface.

[Phase 4](PHASE-4-RESULTS.md) checks PCM alignment and padding with an independent wire model, dual-clock FIFO ordering and service interruptions at the external USB boundary.

[Phase 5](PHASE-5-RESULTS.md) checks reference bytes against Python, both branches of the full chain, 201 four-stamp offsets, wrap, erasures, loss, re-election and controlled restart.

[Phase 6](PHASE-6-RESULTS.md) verifies frame bytes, sequence integrity, rate mismatch, bounded playout, malformed packets, concurrent management traffic and deterministic launch.

## Optional algorithms

[Phase 8](PHASE-8-RESULTS.md) uses impulse, sine, noise and adaptive trials at three rates, checks routing and dry fallback against an independent series, and replays signed integer jobs through the same dot RTL in two simulators. Reserve full effect timing and resource tests until there is an actual scheduler, routing and history service to test.

## Package checks

[Phase 9](PHASE-9-RESULTS.md) checks paired clock resources and DDR data lanes, reserves multifunction sites, detects five intentionally invalid changes and reproduces the inclusion or omission of memory. Only a subsequent board implementation can test all pin and timing rules.

## Qualification matrix

| Gate | Stress and fault injection | Required evidence |
| --- | --- | --- |
| DSP, F02 | DC, silence after impulse, extremes, random and correlated inputs, simultaneous ramps, coefficient transitions, extreme filters and linked channels | Float error, exact fixed-point match, latency per path, pole stability, overload and recovery. Document audio tolerances before judging quality. |
| Fabric, F01–03 | 4,096 direction masks, invalid IDs, feedback cycles, dense and sparse routes, maximum sends, stale sources and interrupted scene commits | Sample-ID scoreboard, bounded job completion, correct mute and no partial updates |
| Serial and CDC, F01/F04/F07 | Random phase and clock drift, framing slips, missing clocks, FIFO overflow and underflow, USB attach/detach and asynchronous reset | Per-domain assertions, CDC review, continuity on independent routes and measured recovery |
| Link, F04–05 | Two, three and six nodes, every master location, wrap, broken cables, reconnection, master loss, skew, duplicate IDs, missing/corrupt frames and stale topology | Check identity, channel order, validity, counters, CRC, time alignment, hops, reset and relock by epoch |
| NETWORK, F06 | Concurrent capture, playback, control floods on lab fixtures, drops, reorder, corruption, packet bursts, stalled controller and drift | Queue high-water marks, timestamp and sample traces, deterministic scheduling and bounded management service |
| Supervisor, F07–09 | Reset each domain while streaming, force memory stalls, delayed commands and expired generations | Local continuity when clocks remain valid, no stale output, selective mute and diagnostic counters |
| Full integration, V02–04/V15/V23 | All required features together at each supported profile, rate and clock | Independent simulation, synthesis, routed timing, external constraints and measured analog latency records |

Store reproducible seeds, expected and observed values, profile, tool release, source revision, constraints and pass/fail status with each result. Separate presynthesis estimates, post-route data and bench measurements. No manually inspected waveform closes a gate. No final pin assignments or programming files are required during this phase.

## Failure containment

| Disturbance | Required behavior and current evidence |
| --- | --- |
| Controller stops or reboots | Retain the last valid local scene. The [stalled mailbox test](../simulation/system/tb_network.v) exercises backpressure. A real process crash, secure reconnection and interrupted firmware update remain open |
| Controller disappears during FLEX change | Keep affected ports muted. [Guard tests](../reports/audit/repairs.json) cover missing and stale replies. A hardware interlock must retain isolation independently |
| USB disconnect, queue fault or cable loss | Flush the affected queue and invalidate its sources. [Bridge tests](PHASE-4-RESULTS.md) and [line tests](PHASE-5-RESULTS.md) cover serial errors and missing frames separately |
| Missing Ethernet session | Withdraw the serving grant and prevent duplicate playback. See [gateway behavior](INTEGRATION-INTERFACE.md). Test physical carrier churn and partial host resets later |
| Bad map, partial upload or early sample | Reject or suppress incomplete frames and count the event. [Repairs](../reports/audit/repairs.json) include every interrupted load position |
| Clock, rate or epoch change | Mute affected outputs, reacquire, reload, prime and arm. [Restart and drift](CLOCK-ARCHITECTURE.md#restart-across-sample-rates) are event models |
| Optional RAM missing | Keep direct local routes independent of initialization. Any future insert must time out to bounded silence or a scheduled bypass |
| Cold boot, FPGA reset, shutdown, brownout or update | External mute, high impedance and phantom disabled must persist independently of unconfigured logic. Require verified rails, valid clocks, cleared queues, authorized gains and routes and a functioning safety controller before fade-in. Verify preconfiguration pins and recovery on hardware |

The system bench resets before each rate. It covers digital startup from a known clock and valid control writes. It does not emulate power ramps or qualify the analog path.

## Functional coverage and remaining cases

[Test index](../reports/audit/dashboard.json) · [Full workload with distinct filters](FPGA-VALIDATION-REPORT.md#six-boxes-with-distinct-dsp-parameters) · [Issue register](FPGA-ENGINEERING-AUDIT.md)

| Dimension | Measured exercise | Still outside the evidence |
| --- | --- | --- |
| Masks, lanes and rates | [4,096 isolated masks](PHASE-3-RESULTS.md), [36 presets and six impulses](../reports/audit/latency-T.json), [42 active positions at three rates](../reports/audit/line-dsp-T.json) | Every mask during live LINK and host role changes. A real analog loopback. |
| Filter controls | [Coefficient grid](../reports/audio_quality/stability.json), [live swaps](../reports/audio_quality/edits.json), [integer rounding](../reports/audit/round-sat.json) | All histories during arbitrary rapid moves, all requested shelf shapes, listening and analog performance. |
| Route and transition | [Roles and interrupted loads](../reports/audit/regression-T.json) and [crossfade admission](AUDIO-FABRIC.md#check-the-fade-as-a-separate-graph) | A supervisor enforcing the graph across multiple boxes, missing declarations and acoustic paths. |
| Traffic | [BP1 frames](../reports/audit/receiver.txt), [loopback](../reports/audit/network.json), [USB packet budget](../reports/audit/usb.json) | Actual OS driver, device descriptors, concurrent USB host scheduling, independent PHY clocks, full-size management transport and protected sessions. |
| Topology | [2, 3 and 6 box role fixtures](../reports/audit/regression-T.json), [all 270 stable size, leader, PC and rate cases](../reports/audit/roster-T.json), [policy permutations](BETTY-LINK-PROTOCOL.md) | All integrated logical permutations, independent clocks, multi-fault reconnect and physical links. |
| Clock and reset | [Asynchronous sweep](../reports/audit/diagnostic-clocks.json), [staged restart](../reports/audit/restart.json), [FLEX illegal state and controller input rejection](../reports/audit/flex-proof-U.json) | Gate-level reset and RAM behaviour, measured metastability risk, stale grants after uncoordinated resets and unstable physical clocks. |
| Duration | [8,192-frame six-box test](../reports/audit/soak-T.json), [65,536-sample playout exercise](../reports/audit/regression-T.json), [accelerated pacing](../reports/audit/host-model.json) | A full wall-clock show, complete recordings during extended reconnect and multiple real host stalls. The drift calculation does not run the whole FPGA for 24 hours. |
| Optional work | [History faults](../reports/audit/history.json), [isolated shared arithmetic](../reports/implementation/S029-dot.json), [offline effects](PHASE-8-RESULTS.md) | No simultaneous live effects, external memory controller or wet/dry hardware fallback under live load. |

Self-checking benches stop on data mismatches or missing completion, compare slot and packet identity, and verify deadline and queue counters. [The guard fixture](../simulation/system/tb_guard.v) exercises deadline faults. [FLEX induction](../audit/flex_proof.v) covers transition safety under binary inputs. The [source and lint inventory](../reports/audit/quality.json) complements these checks. Use model, RTL, synthesis, route and bench measurements as distinct layers. No code-coverage percentage or absence of faults outside these observations is asserted.

The bit-accurate strip reference intentionally reproduces fixed-point order and can share a design mistake. The frequency-domain and floating references separately evaluate intended transfer functions and artifacts. Independent magnitude arithmetic covers the final rounding stage. Icarus and ISim compare simulator semantics. Verilator makes larger test populations practical but cannot replace four-state startup tests. A cocotb driver could reuse randomized controllers after physical adapters exist. Existing deterministic Verilog benches and Python trace readers cover the current interface without an additional execution dependency.
