# BETTY DSP engine

[Architecture](FPGA-ARCHITECTURE.md) · [Arithmetic](FIXED-POINT-STRATEGY.md) · [Fabric](AUDIO-FABRIC.md) · [Roadmap](FPGA-DEVELOPMENT-ROADMAP.md)

The library processes streams identified by a schedule. The channel count comes from the admitted profile. The [verified foundations](PHASE-1-RESULTS.md) cover signed gain, ramp, bypass, rounding, saturation, 48/64-bit accumulation, FIR, biquad, peak and RMS. The [mono strip](MONO-INPUTS.md) gives each input its own filters and dynamics. The earlier [paired strip](PHASE-2-RESULTS.md) remains a test fixture. The two diagrams below show the integration plan.

## Channel filters and dynamics

**Processing plan** · The two taps let an engineer compare the input before and after equalization.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Raw tap"] --> B["Trim, polarity and DC rejection"]
    B --> C["Pre-EQ tap and filter cascade"]
    C --> D["Post-EQ and sidechain taps"]
    D --> E["Gate, expander,<br/>compressor and limiter"]
```

## Faders and output processing

**Processing plan** · The control software can group independent mono channels. The output chain below is the intended processing order.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Pre-fader tap and PFL"] --> B["Fader, DCA control,<br/>mute and pan"]
    B --> C["Post-fader tap, AFL and sends"]
    C --> D["Group, AUX, matrix and Main buses"]
    D --> E["Output DSP, fader,<br/>protection and meter"]
```

## Allocation options

| Model | Benefit | Limiting test |
| --- | --- | --- |
| Dedicated parallel strips | Simple timing and local state | Replicate the largest profile and count idle resources |
| Time multiplexing | Reuse one engine across channels | Check address hazards and state reload latency |
| Shared MAC bank | Flexible EQ, coefficient and bus work | Account for wide products, dependencies and BRAM ports |
| Pipeline | One new independent job per occupied cycle | Include fill, drain and recursive dependencies |
| Programmable schedule | Change graph without rebuilding | Prove bounded runtime and reject malformed jobs |
| Hybrid, first candidate | Dedicated framing and clocks with scheduled DSP lanes | Compare deadlines and area against a parallel reference strip |

## Processing contract

1. Trim and polarity use a signed coefficient. Smooth gain changes on accepted samples. Bypass must align dry and wet paths and prevent discontinuities. The current switch preserves latency but has no crossfade.
2. Build a DC blocker and cascaded second-order IIR sections for HPF, LPF, parametric peaks, low and high shelves, notch, band-pass and all-pass. Generate coefficients for each rate. Compare impulse, sweep, phase and pole radius against SciPy. Add a streaming FIR primitive with explicit delay and independent accumulator sizing.
3. Offer peak and RMS detectors, external or internal sidechain, threshold, ratio, hard/soft knee, attack, hold, release and gain reduction meters. Define detector time in samples per rate. Verify a peak on input 1 cannot change the gain of input 2. The UI may copy parameter values between channels. Use gate hysteresis, expander slopes, compression above threshold and a separate peak limiter. Mark any lookahead as added latency.
4. Isolate a sibilance band for de-essing. Provide optional slow automatic gain and automatic level control with bounds, silence hold and explicit enable. AGC defaults off. Test music transients and speech separately.
5. Provide peak, RMS, overload, gain reduction and validity meters. Snapshot with sample IDs on a decimated boundary. A slow reader may miss snapshots without blocking processing.

## Shared advanced algorithms

Admit each processor separately. Measure cycles and DSP slices, BRAM and external traffic, worst delay and quality at each rate. Include wet/dry alignment and switching costs in the allocation. N means samples, T taps, B bands, K active channels and P analysis bins.

| Study | Work and storage driver | Additional latency and listening or numerical test |
| --- | --- | --- |
| Programmable I/O delay | Circular buffer of N words per channel | N/Fs. Check fractional alignment and retuning clicks. |
| Intentional echo | Delayed feedback taps and history | Tap delay. Check decay time, stability and headroom. |
| Reverb | Shared delay network, diffusion and damping | Early return and tail. Check decay, density and modulation noise. |
| Chorus | Modulated interpolated reads | Modulated delay. Measure spurs and stereo image. |
| Flanger | Short swept feedback buffer | Comb spacing, nulls and worst feedback stability. |
| Multiband compression | B crossovers and B detectors | Crossover delay plus lookahead. Test recombination and pumping. |
| Speaker crossover | Cascaded sections per band | Phase and group delay at acoustic sum. |
| FIR correction | T products and T history samples per output | Symmetric FIR adds (T−1)/2 samples. Test ripple and correction error. |
| Feedback suppression | Peak tracking and limited notch bank | Detection window. Measure false positives on sustained notes. |
| Automatic mic mixing | K envelope states and normalized gains | Smoothing delay. Test transitions with simultaneous talkers. |
| Adaptive denoising | Spectral estimator and overlap buffers | Analysis block delay. Measure artifacts and residual noise. |
| Acoustic echo cancellation | Time-aligned loudspeaker reference, adaptive filter history and double-talk control | Measure convergence, echo return loss enhancement, near-end damage and reference delay. |
| Speech enhancement | Spectral masks and synthesis overlap | Block latency, intelligibility and artifacts. |
| FFT spectrum analysis | N log₂ N work and window history | Timestamp window centres and verify bin levels and leakage. |
| Real-time spectrum display | P smoothed bins per refresh | Meter update lag and dropped snapshots. |
| Real-time audio analyzer | Band integration and calibration state | Integration time and level accuracy against reference tones. |

Acoustic cancellation estimates loudspeaker leakage into the microphone. Feedback suppression targets unstable resonances. Intentional echo adds a controlled delayed effect. Keep separate state, tests and user controls for all three.

## Mono dynamics measurements

The [78 profiles](../reports/audio_quality/numeric.json) include separate hard and soft knee tests, two-tone and low-level signals, a combined preset, gate hysteresis, peak and RMS detection, AGC, ALC, limiting and de-essing. With the 1 ms hold and nominal 2/5 ms full-scale slew settings, closure took 2.000–2.021 ms and opening 5.000–5.021 ms after the respective thresholds and hold. These are linear changes in gain. A smaller gain change takes less time. At 96 kHz the rising level step reached the RMS attack target in 176 samples, including 32 before the first change. The peak detector responds immediately. The 400 Hz de-esser control showed zero attenuation in this fixture.

The sample limiter held every measured sample to 4,194,304 codes. Fourfold interpolation reached 4,503,048 codes, approximately 0.62 dB above that ceiling. Keep true-peak protection out of the UI. The combined envelope, automatic mode selection and inactive external key remain constraints. No independent second dynamics envelope or program-dependent listening qualification is implied.

## Phase 8 experiments

[The rate-by-rate reservations and reproduction steps](PHASE-8-RESULTS.md) describe the isolated arithmetic trial, dry fallback, echo insert and weighted send, modulation, analysis and adaptive processing. Keep spectral displays on a decimated read-only feed. An observation window must never delay the live input. Use a separately scheduled, bounded datapath for any future live effect. The controller can prepare coefficients and analyze buffered sound. Stopping it must leave a valid local mix. The estimates admit **zero** new effects to the integrated build until that design passes its deadlines, timing, precision, control, memory and fault tests.
