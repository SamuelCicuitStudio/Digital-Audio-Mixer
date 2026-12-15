# BETTY · Eight EQ points per input

[All input features](FEATURES.md) · [Interactive EQ](../../docs/architecture/channel-eq.html) · [Signal path](INTEGRATION-INTERFACE.md) · [Controller example](../reference_models/floating_point/mono.py) · [Twelve-channel test](../simulation/system/tb_mono.v)

**Current design** · One mono strip for each of the twelve FLEX positions. A position configured for output has no input signal. The largest input profile offers 96 independent bell sections per box. The fixed Main L/R buses and panning remain stereo. The former paired input strip is retained in the [Phase 2 experiments](PHASE-2-RESULTS.md).

The [six-band comparison](EQ-SCHEDULE-STUDY.md) supports retaining all eight points. Six can remain a fallback for future scheduling pressure. No EQ slots have been removed.

## How the engineer edits a channel

Download [channel-eq.html](../../docs/architecture/channel-eq.html) and open the saved file in a browser. All code and artwork are inside the file. The first channel opens with three example points. Select input 02 to start flat. Tap any empty area to add a point or use **Add band**. Drag horizontally for frequency and vertically for gain. A higher Q narrows the affected range. The dotted curve represents the selected band. The solid line combines all bands and the two cut filters. Use **Bypass** to compare against flat and **Undo** to reverse a change. The preview holds separate settings for all twelve inputs in memory until reload.

| Control | Proposed range or action |
| --- | --- |
| Point 1–8 | Any frequency from 20 Hz to 20 kHz, gain −15 to +15 dB, Q 0.30 to 12 |
| Low cut | Separate second-order high-pass |
| High cut | Separate second-order low-pass |
| Ninth point | Keep the existing eight. Move or remove one before adding another. |
| Remove a point | Replace only that slot with a unity filter. Keep the other IDs and histories stable. |
| Group controls | A future app can copy selected settings to multiple channels. Each input continues to detect its own level. |

The sketch computes an ideal frequency response. It does not communicate with hardware, persist a show file or stream audio. A production UI should display the applied state from the mixer, report overload and protect against conflicting edits. Several boosts at the same frequency can consume more headroom than the graph shows. Lower trim before applying large boosts.

## What runs in the FPGA

### Eight EQ bands on one input

**Current RTL** · Each mono channel has its own filter state. Low cut and high cut are additional to the eight bell slots.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Mono ADC sample"] --> B["Trim and polarity"]
    B --> C["DC block and low cut"]
    C --> D["Eight bell slots"]
    D --> E["High cut"]
```

### Dynamics and channel sends

**Current RTL** · Each input has its own detector. The routing coefficients apply fader level, pan and individual AUX sends.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Post-filter sample"] --> B["Audio path"]
    A --> C["De-esser detector"]
    B --> D["Independent dynamics"]
    C --> D
    D --> E["Fader and pan<br/>Main L/R"]
    D --> F["AUX send gains"]
```

### Independent channel state

Each input has its own coefficients, delay states, de-esser detector, envelope, gain table, RMS window, limiter, gain readback and bypass. The parameterized strip runs with `MONO=1`. The second detector inputs are tied to zero and the second output datapath is removed. A transient on the neighbouring socket cannot control this channel's compressor. The historical paired mode is outside the system build. Panning and stereo sends use separate coefficients in the routing graph.

Software grouping copies control values. It cannot make two independent compressors react to the same transient. Different left and right gain reductions can shift the perceived centre of a stereo recording. The sound engineer can bypass those compressors if a fixed image is required. The mixer retains its current processing state if control software disconnects.

## Programming one strip

Select the target input bits at address `0001`. Bit zero selects FLEX 01. Load 585 words in ascending order, starting at `0400`. Keep the target mask stable until commit and wait for any previous transition to clear.

| Word offsets | Function |
| --- | --- |
| 0–4 | DC reject |
| 5–9 | High-pass or identity |
| 10–49 | Eight rows of five coefficients. Point i starts at 10 + 5 × (i − 1). |
| 50–54 | Low-pass or identity |
| 55–59 | De-esser sidechain. Its output is excluded from the serial EQ response. |
| 60–72 | Thirteen settings, in the same order as [Phase 2 words 35–47](PHASE-2-RESULTS.md#control-interface) |
| 73–328 | Dynamics gain table |
| 329–584 | De-esser gain table |

Each row contains signed Q3.29 values b0, b1, b2, −a1, −a2. Check coefficient range and pole stability after quantization. Reject an incomplete bank, invalid poles and out-of-order words. Use `0800` for initial load or a preset replacement with a deliberate fade and history clear. Use `0801` for a small update. It swaps banks at the end of an accepted transaction and retains histories and detector state. Check pending and bank masks before sending another frame of control data. Group edits must preserve each input’s unrelated parameters. Only broadcast complete presets to channels meant to have identical settings.

The [control model](../reference_models/floating_point/mono.py) spaces a drag into steps no larger than 0.25 dB and 1/24 octave in frequency and Q ratio. Pace and coalesce updates in the controller. Large instantaneous coefficient changes can still create transients. Changing filter type or bypassing a section at nonzero gain requires a deliberate transition. Quantized pole checks alone do not establish click-free adjustment.

## Evidence and limits

The [stimulus generator](../tests/vectors/mono.py) loads twelve distinct banks, including all eight bells, at 48, 96 and 192 kHz. It compares against the [sample-level fixed-point model](../reference_models/fixed_point/strip.py) and an independent SciPy impulse response. A loud input drives its own gain reduction beside a quiet reference. Four updates per rate change the eighth band on the first input. Check all twelve PCM samples and gains on every frame. Other integration tests use unity filters to make routing mistakes visible. Physical latency, listening quality, driver behaviour and control transport bandwidth require separate measurements.

## Numerical checks

Run `python fpga/scripts/eq_sweep.py` and `python fpga/tests/vectors/mono.py` from the repository root. The [bell sweep](../reports/audio_quality/S027C-eq.json) compares the ideal response with the response of the signed Q3.29 coefficients. It tests 49 centres, six Q values, seven gains and 33 evaluation frequencies per combination. A separate [8,192-sample impulse test](../reports/audio_quality/S027C-impulse.json) measures a specific eleven-section cascade before dynamics against SciPy using the same quantized coefficients.

| Sample rate | Worst single-bell error | Worst centre gain error | Cascade impulse error, PCM24 codes |
| ---: | ---: | ---: | ---: |
| 48 kHz | 0.01531 dB | 0.00016 dB | 0.261 |
| 96 kHz | 0.04400 dB | 0.00037 dB | 0.144 |
| 192 kHz | 0.13107 dB | 0.00408 dB | 0.138 |

Figures are rounded up. The coefficient compiler corrects pole angle and numerator cancellation near DC. The remaining worst case at 192 kHz is a very narrow cut at 23.10 Hz with Q 12 and −15 dB gain, measured just off centre. It exceeds a 0.05 dB comparison target. Keep this optional corner under review. These figures describe the digital model and the listed sample points. They do not bound arbitrary cascades, update transients or analog performance.

## Live edit limits

A [Verilog comparison](../reports/audio_quality/edits.json) changes a single bell from 18 kHz, +15 dB and Q 12 to 24 Hz, −15 dB and Q 0.4. The signal is a 17.49 kHz sine at just 0.06 of full scale. Both endpoints pass the static pole test. Carrying the first filter's state directly into the second can cause severe overshoot.

| Rate | Instant replacement, post-EQ peak / FS | Limited samples | Fade, clear and restore peak / FS | Incremental peak / FS |
| --- | ---: | ---: | ---: | ---: |
| 48 kHz | 3.8664 | 951 | 0.0866 | 0.1281 |
| 96 kHz | 6.3463 | 1,907 | 0.1560 | 0.1855 |
| 192 kHz | 14.9629 | 3,831 | 0.1755 | 0.2261 |

These are **internal** peaks. The post-dynamics PCM output is limited. Neither controlled transition triggered the limiter in these nine runs. The [test](../audit/edits.v) advances by logical samples and includes configuration cycles between events. It does not demonstrate simultaneous writes across twelve independent automation streams.

The [control planner](../reference_models/eq_update.py) defaults to `0x0800` with a 32-sample fade down, state clear and 32-sample restore. It permits `0x0801` for a drag of one existing point with unchanged rate and surrounding controls. It compiles the entire motion before returning any writes. This test takes 230 steps with a minimum of four samples between commits. Send at most one outstanding bank transaction. Wait for hardware acceptance and completion, then update the known state. On a lost acknowledgement or changed rate use a muted reload. Do not expose arbitrary direct live uploads. The test shows a failure mechanism and two bounded cases. Listening tests and worst-case cascaded edits remain open.

## Preset precision

Use the [whole-curve check](FIXED-POINT-STRATEGY.md#checking-a-whole-eq-curve) to examine a proposed set of eight bell settings. The 0.05 dB study flagged eight of 2,058 individual settings at 192 kHz. Stacking cuts at one narrow frequency exceeded that comparison target at every rate. Keep all eight points available and flag the actual combination. A static magnitude check cannot authorize a rapid preset change.
