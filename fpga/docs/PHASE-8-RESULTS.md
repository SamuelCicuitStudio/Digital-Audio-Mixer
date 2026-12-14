# Phase 8 · Optional processing experiments

[Algorithm contract](DSP-ENGINE.md) · [Numerical results](../reports/audio_quality/S029.json) · [Shared dot engine](../reports/implementation/S029-dot.json) · [Integration gate](PHASE-7-RESULTS.md)

**Zero optional effects are enabled in the integrated mixer.** The current tests cover nineteen reference studies at each of three rates, nine offline patch checks and one isolated arithmetic engine. Every workload below is conditional on a future implementation. Phase 7 has a failed reference route. No optional feature can consume a mandatory mixer deadline or rely on the controller for the dry path.

## What to prototype first

Evaluate a shared short delay, echo, reverb and modulation server before a block processor. The six-effect set needs 156 model slots per sample. A pair of crossover, FIR and delay paths needs another 430. Together these would exceed the assumed 520-slot server at 192 kHz. Start with single instances and measure state ports, memory response and effect transitions under maximum mixing load. A separate processing resource can work at the same time as the mixer. The 35 spare clocks on the main engine at 192 kHz do not fund this server.

[The patch model](../reference_models/optional/patch.py) passes a single-voice echo insert, a weighted two-source send into one wet return, and loss of that return. It checks every resulting sample against geometric echoes, including an independent dry voice. The scheduler adds one sample to the dry path. The first wet sample appears after 125 ms plus one sample. Require a dated result, a reserved return, a matched dry delay and a bypass ramp. A failed or late job must not hold up the mixer. The existing fourteen rows do not provide those additional ports. Re-run graph admission, cycle accounting, gain and feedback tests for any integrated effect.

## How to read the reservations

[The model](../reference_models/optional/schedule.py) assumes a dedicated 125 MHz server with one real product per clock, two state-word accesses per additional clock and sixteen dispatch clocks per job. It charges explicit control slots and splits block jobs evenly across the next hop. It reserves 20% of the shortest frame, leaving 2,083 / 1,041 / 520 work slots at 48 / 96 / 192 kHz. Data dependencies, memory banking and arbitration can prevent that schedule. The extra hop is an estimate. A deadline trace is required for admission.

Use the [failed-route area screen](../reports/audit/baseline-limits.json) only as an initial comparison. The provisional 70% review line leaves 280 DSP blocks and 216.5 36-Kbit equivalents by the integer flooring rule. Occupied slices are already above that guideline. Each arithmetic lane budgets four DSP48s. The [ISE 14.7 XST probe](../reports/implementation/S029-dot.json) inferred four DSP48E1s, 254 LUTs and 150 registers with zero warnings and zero errors. Its estimated 7.591 ns period precedes placement and routing. The [isolated trial](../experiments/shared_dot/shared_dot.v) accepts signed 32-bit operands and keeps 74 bits through a maximum 1,024-term job. The host supplies framing. It rounds to nearest even after a 29-bit shift and saturates to 32 bits. [Both simulators](../reports/implementation/S029-dot.json) checked 264 jobs in 19,174 clocks with three clocks of tail and a reset abort. This excludes the scheduler, data memories, addressing, control and per-effect logic. **LUT, DSP, BRAM utilization and achieved clock for each complete effect are unmeasured.**

Products, hop, single-bank 32-bit state, modeled state traffic and timing metric refer to 96 kHz. Slots, RAM and copies show all three rates in increasing order. RAM assumes 1,024 usable words per block and two banks for block work. External RAM allocation is zero in this screen. Reject work exceeding the pool. If state is moved off chip, each bank needs the listed bytes and sustained read/write service plus burst and refresh overhead. Copies are a ceiling for one server with identical jobs and no other clients, calculated from model time and RAM. The number qualified in hardware is zero.

The timing metric is the nominal wet delay or maximum modeled delay for time effects, maximum measured group delay rounded up for crossover and multiband, and impulse peak for FIR. For spectral processing it is a window, decision or observation interval. Zero means no explicit delay line in the direct algorithm. It does not guarantee zero phase delay or compute time.

<!-- measured-table-start -->

| Algorithm | Products/job at 96 kHz | Hop | State KiB | Traffic MB/s | Metric ms | Slots at 48 / 96 / 192 | RAM blocks | Copies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Delay | 5 | 1 | 3.949 | 1.920 | 10.003 | 24 / 24 / 24 | 1 / 1 / 2 | 86 / 43 / 21 |
| Echo | 2 | 1 | 46.883 | 0.768 | 125.000 | 19 / 19 / 19 | 6 / 12 / 24 | 36 / 18 / 9 |
| Reverb | 10 | 1 | 42.125 | 3.072 | 19.104 | 30 / 30 / 30 | 6 / 11 / 22 | 36 / 19 / 9 |
| Chorus | 8 | 1 | 6.039 | 1.920 | 16.000 | 27 / 27 / 27 | 1 / 2 / 4 | 77 / 38 / 19 |
| Flanger | 5 | 1 | 1.145 | 1.152 | 3.000 | 23 / 23 / 23 | 1 / 1 / 1 | 90 / 45 / 22 |
| Phaser | 6 | 1 | 0.023 | 1.920 | 0.000 | 33 / 33 / 33 | 1 / 1 / 1 | 63 / 31 / 15 |
| Crossover | 20 | 1 | 0.141 | 6.144 | 0.302 | 44 / 44 / 44 | 1 / 1 / 1 | 47 / 23 / 11 |
| Multiband | 30 | 1 | 0.180 | 7.680 | 0.302 | 120 / 120 / 120 | 1 / 1 / 1 | 17 / 8 / 4 |
| FIR | 65 | 1 | 0.508 | 50.304 | 0.333 | 147 / 147 / 147 | 1 / 1 / 1 | 14 / 7 / 3 |
| Notch controller | 115,136 | 960 | 80.047 | 86.733 | 80.000 | 225 / 242 / 259 | 21 / 41 / 81 | 9 / 4 / 2 |
| Four-mic mix | 20 | 1 | 0.062 | 3.072 | 0.000 | 72 / 72 / 72 | 1 / 1 / 1 | 28 / 14 / 7 |
| AEC | 392 | 1 | 2.188 | 148.224 | 0.000 | 353 / 641 / 1217 | 1 / 1 / 2 | 5 / 1 / 0 |
| Denoise | 104,458 | 1024 | 60.012 | 76.034 | 21.333 | 210 / 226 / 242 | 16 / 31 / 61 | 9 / 4 / 2 |
| Speech | 106,508 | 1024 | 60.012 | 76.034 | 21.333 | 212 / 228 / 244 | 16 / 31 / 61 | 9 / 4 / 2 |
| FFT | 50,179 | 512 | 32.000 | 72.192 | 21.333 | 177 / 193 / 209 | 8 / 16 / 32 | 11 / 5 / 2 |
| Display | 51,204 | 512 | 40.008 | 74.498 | 101.333 | 182 / 198 / 214 | 11 / 21 / 41 | 11 / 5 / 2 |
| Analyzer | 51,204 | 512 | 36.035 | 73.730 | 58.667 | 181 / 197 / 213 | 10 / 19 / 37 | 11 / 5 / 2 |
| Bus width | 1 | 1 | 0.004 | 0.384 | 0.000 | 24 / 24 / 24 | 1 / 1 / 1 | 86 / 43 / 21 |
| Test source | 1 | 1 | 375.000 | 0.384 | 0.000 | 20 / 20 / 20 | 47 / 94 / 188 | 4 / 2 / 1 |

### Candidate combinations

Each entry gives modeled slots per sample and the result of the single-engine and memory checks. The physical admission result is **closed for every row**.

| Instances on one unit | 48 kHz | 96 kHz | 192 kHz |
| --- | ---: | ---: | ---: |
| Six time and modulation effects | 156 fits | 156 fits | 156 fits |
| Two crossover, FIR and delay sets | 430 fits | 430 fits | 430 fits |
| Four-mic mix, notch, denoise and speech | 719 fits | 768 fits | 817 reject |
| AEC, denoise and four-mic mix | 635 fits | 939 fits | 1,531 reject |
| FFT, display and analyzer | 540 fits | 588 fits | 636 reject |
| 12 FIRs | 1,764 fits | 1,764 reject | 1,764 reject |
| 12 AECs | 4,236 reject | 7,692 reject | 14,604 reject |
| All studies concurrently | 2,123 reject | 2,508 reject | 3,181 reject |

<!-- measured-table-end -->

## Audio checks at 96 kHz

[Delay and modulation](../reference_models/optional/time_effects.py) · [Filters and automixing](../reference_models/optional/filters.py) · [Analysis](../reference_models/optional/spectral.py) · [Additional trials](../reference_models/optional/modulation.py)

| Study | Algorithm and tested parameters | Numerical observation and limit |
| --- | --- | --- |
| Delay | Linear fractional read at 10 ms plus a quarter sample. Retune by 0.5 ms over 5 ms. | Impulse centroid 960.25 samples. Peak sample jump 0.0326 during the ramp versus 0.9984 on a hard switch. Test high-frequency interpolation separately. |
| Echo | Feedback comb at 125 ms with gain 0.5 | Seven returns within one second, each down 6.02 dB. Bound the feedback loop and check fixed-point decay. |
| Reverb | Four parallel combs at 19.1, 24.7, 31.1 and 37.3 ms with decay-dependent gain and output damping | Energy fit from −5 to −35 dB predicts 0.450 s RT60. Sparse early response needs diffusion and listening tests. |
| Chorus | Two 2 Hz quadrature delay taps at 14 ± 2 ms, 30% wet | 68.36 dB interpolation SNR for the 997 Hz test. Faster sweeps and high-frequency material remain open. |
| Flanger | 1.5 Hz modulation around 2 ± 1 ms with feedback 0.45 | 500 Hz static comb spacing and swept peak 0.906. No input headroom guarantee. |
| Phaser | Two first-order all-pass sections. Sweep 950 ± 700 Hz at 0.8 Hz. Sum half dry. | Quantized Q3.29 coefficient gives a deep static 950 Hz null. Swept peak 0.261. Signal and state arithmetic remain floating point. |
| Bus width | Form half-sum and half-difference, scale side by 1.5, reconstruct a pair | Side increases 3.52 dB and fold-down error rounds to zero. Reserve peak headroom. Prefer this on the PC. All twelve FPGA inputs remain mono. |
| Crossover | Two cascaded second-order Butterworth sections per branch at 1.8 kHz | Flat summed magnitude to test tolerance. Group delay at crossover 24.06 samples. Acoustic phase and drivers are absent. |
| Multiband | Same crossover, independent 5 ms RMS smoothing and 4:1 compression above 0.08 | Low-band gain fell 10.86 dB. High-band gain stayed at unity. Check inter-band movement, phase and transients. |
| FIR correction | 65-tap symmetric inverse of a synthetic smooth roll-off | Magnitude error fell from 5.19 to 0.00786 dB. Actual speaker response, boosted noise and headroom remain unknown. |
| Four-mic mix | Normalize four smoothed energy estimates with 12 ms time constant | Two speakers share about half the gain each. Handoff to 90% took 2,519 samples. Test noise-only rooms, leakage and moving microphones. |
| Feedback suppression | Hann analysis over 40 ms, 10 ms hop, require repeated narrow growth, apply Q=20 notch | Detected 1.5 kHz at 80 ms and attenuated it 69.12 dB. Three negative stimuli triggered zero alarms. Real music, moving modes and notch release remain untested. |
| Noise and speech | Square-root Hann overlap-add, 50% overlap, eight training windows, bounded spectral mask. Speech contour attenuates low bins and emphasizes presence. | Synthetic SNR improved 10.52 → 17.54 dB and 4.17 → 19.09 dB respectively. Check musical noise and consonant loss. No intelligibility or machine-learning claim. |
| FFT, display and analyzer | Periodic Hann, hop N/4. N = 1,024 / 2,048 / 4,096. Bin spacing 46.875 Hz. | A coherent half-scale tone measured −6.02 dBFS peak and −9.03 dBFS in the 1.6 kHz third-octave band. A latest-value display observed 23 updates and replaced 161 in one second. Skip display frames under load. |
| Calibration source | Controller generates a one-second random-phase 1/√f table or a 997 Hz sine at quarter scale. Quantize to signed PCM24. | Octave energy spread 0.0123 dB from 125 Hz through the octave beginning at 8 kHz. Test injection must be disabled by default. No analog calibration is implied. |

## Why echo cancellation needs its own qualification

[The acoustic study](../reference_models/optional/acoustic.py) takes a known, aligned loudspeaker reference with a fixed 3 ms offset. It estimates a three-tap synthetic echo path using normalized LMS, with 64 / 128 / 256 coefficients. At each rate the adaptive span is only 1.33 ms. A longer room response needs a much larger filter or partitioned processing. Keep the reference after all speaker EQ, delay and gain. Pin it to the microphone sample clock and track external latency.

At 96 kHz the linear, aligned case reached 30 dB rejection in 30 ms and measured 75.69 dB before double talk. A residual-energy guard froze updates for 99.92% of the near-end interval. The recovered value was 75.61 dB. With the learned coefficients held fixed, a one-sample error gave −2.98 dB, +100 ppm drift gave −4.04 dB, and nonlinear speaker response gave 12.38 dB. A negative result means cancellation increased the residual. Do not extrapolate the ideal result to a venue.

Add a divergence watchdog, bounded coefficients, a backup filter, re-acquisition after path changes and residual suppression with near-end protection before integration. Evaluate a dedicated programmable DSP for adaptive convolution and a separate noncritical management path for slower spectral decisions. Keep live monitoring independent. Intentional echo repeats a signal, cancellation estimates a loudspeaker return, a feedback notch reduces a growing resonance, denoising masks spectral bins, AGC changes level and automixing distributes gain between microphones.

## Precision and reproduction

Only the shared dot probe is integer RTL. Use Q5.27 samples, Q3.29 tap coefficients, a wide accumulator and saturation as an initial filter study. Re-evaluate recursive state and loop gains section by section. Modulation needs fractional-delay interpolation and bounded phase accumulators. Spectral and adaptive work require explicit stage scaling, power accumulation, reciprocal floors and convergence tests. Float64 simulations leave all these word lengths open. A single successful transfer function cannot validate every parameter.

From `fpga/` with NumPy and SciPy installed, run the numerical study and rebuild or check the tables. Run the isolated experiment from the same directory. For the final two ISE commands, source the usual ISE 14.7 settings first. The scripts create separate output directories. Replace the example log directories with the directories actually printed.

```bash
python3 scripts/advanced.py reports/audit/baseline-limits.json build/advanced.json
python3 scripts/effect_tables.py build/advanced.json docs/PHASE-8-RESULTS.md --check
python3 experiments/shared_dot/dot_vectors.py
bash experiments/shared_dot/run.sh iverilog
bash experiments/shared_dot/run.sh isim
bash experiments/shared_dot/run.sh xst
python3 experiments/shared_dot/report.py build/dot.IV build/dot.ISIM build/dot.json --xst build/dot.XST
```

## Selected spectrum source

The [selected-tap experiment](../experiments/spectrum/README.md) copies one of the 50 meter inputs without stalling the scan. Icarus and Verilator supplied identical PCM data. The external Python FFT recovered both injected tones at all three model rates. The [results](../reports/audit/spectrum-tap.json) exclude data transport, buffering across clocks, integrated timing and any on-chip FFT. The [operator console](../../control-ui/README.md) uses a separate browser analyzer.
