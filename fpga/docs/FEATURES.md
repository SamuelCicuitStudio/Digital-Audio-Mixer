# What can I set on each BETTY input?

[Try the EQ](../../docs/architecture/channel-eq.html) · [Mono strip design](MONO-INPUTS.md) · [Routing tests](PHASE-3-RESULTS.md) · [Integrated signal map](INTEGRATION-INTERFACE.md) · [Verification history](FPGA-VALIDATION-REPORT.md)

**Each active FLEX input has its own processing strip.** Raise the threshold on input 1 and input 2 keeps its own threshold. A transient on input 1 does not close input 2’s gate or turn down its compressor. The FPGA retains the current processing settings when the control app disconnects. The app may copy settings between strips.

A 6-in, 6-out scene uses six input paths. All twelve strips can process inputs in a 12-in scene, giving **96 parametric points**, with two additional cut filters per input. That leaves zero FLEX sends. The dedicated Main L/R outputs remain. These are digital design capabilities. See the [validation history](FPGA-VALIDATION-REPORT.md) for FPGA timing and physical test status.

[Try the patch planner](../../docs/architecture/patch-planner.html). A running FPGA can change the [direction mask](INTEGRATION-INTERFACE.md#changing-flex-direction-while-powered) without reset. The analog changeover and external safety checks remain outstanding.

## Live output controls

The [local C1 profile](LIVE-C1.md) adds seven output pairs with separate state, ten biquads per output, level ramps and final sample limiting. Main L/R share peak reduction. Monitor buses retain independent send gains. Two assignable meters suggest ring-out frequencies. A shared stereo delay and four damped combs per side return to Main. All effect state is local. Dry bypass and cue are separate from the physical permission to energize the outputs.

## Each input has its own controls

| Function | Engineer controls | What the current FPGA does |
| --- | --- | --- |
| Digital trim | Level and polarity | Multiplies the digitized sample by a signed coefficient before filtering. Zero mutes the processed signal. Unity is 32,768. Maximum magnitude is 4×, about +12.04 dB. Analog input overload cannot be corrected here. |
| DC rejection | Filter coefficients | First section rejects DC in the example mono preset. |
| Low cut and high cut | High-pass and low-pass frequencies, independent enable by using unity coefficients | Two additional second-order sections outside the eight points. |
| Parametric EQ | Eight bell filters with independent frequency, gain and Q | Separate coefficient and history storage per input. Unused points have unity response. The preview uses 20 Hz–20 kHz, ±15 dB and Q 0.3–12. |
| Gate | Enable, opening threshold, closing threshold, hold | Separate thresholds avoid rapid switching near the boundary. |
| Downward expander | Threshold and ratio | Shares the main gain curve with compression. A 1:1 ratio disables expansion. |
| Compressor | Threshold, ratio, hard or soft knee, peak or RMS detection, attack, hold and release | Controller generates the gain curve. RMS uses the most recent completed 32-sample window. Attack and release are gain steps per sample. |
| De-esser | Detection-band coefficients and attenuation curve | A separate filtered detector reduces the whole channel on sibilant peaks. This is a broadband de-esser. |
| Limiter | Sample ceiling | Restricts the processed sample. Inter-sample peaks, dry bypass and the final bus sum can exceed this limit. |
| Automatic level | Off, RMS-based AGC or peak-based ALC, target, noise floor, speed and cap | Per-input state. The two automatic modes are alternatives. Both default off. |
| Bypass | One bit per input | Blends between dry and processed over 32 accepted samples. Filters keep running. |
| Readback | Applied gain, configuration and bank state | Individual gain includes dynamics, automatic level and limiting. The value is before the dry blend. It is not a separate meter for each processor. |

**What is shared inside one channel?** Gate, expansion, compression and de-essing contribute to a common dynamics gain. The de-esser has a separate detector and curve. Attack, release and gain hold operate on the combined attenuation. The gate also has its own open/close hold. There is no dedicated compressor makeup-gain knob in this build. Use a downstream route gain when the intended level change belongs after compression.

The [mono bench](../simulation/system/tb_mono.v) drives all twelve strips with different EQ and dynamics settings. It compares all twelve output values and gains on every frame against a [fixed-point reference](../reference_models/fixed_point/strip.py). It also changes just one channel during the run. [ISim and Icarus agreed](../reports/implementation/S028-mono.json) on 3,456 channel samples over three rates and twelve live updates. Each mono transaction finished 199 clocks after acceptance. It does not exercise every possible combination of settings.

## Mixing functions and shared resources

| Scope | Features | Current boundary |
| --- | --- | --- |
| Per-source routing | Fader, mute, polarity through signed gain, pan, balance, raw or processed selection | The controller compiles coefficients and routes. There is no separate physical control for each operation. |
| Buses | Stereo Main, mono and stereo AUX, pre/post-fader sends, subgroups, matrices, mix-minus and output gain | Built from weighted sums. All compete for the same route budget. The integrated maximum scene uses 14 destination rows and 86 terms. |
| Control groups | DCA-style faders, mute groups, copied parameters | The control layer computes the effective gains. A group does not create extra processing strips. |
| Live changes | Scheduled table change, 16-sample route blend, preset fade, per-strip live update | The command path must validate the target sample and the controller must pace EQ changes. |
| Monitoring and inserts | PFL, AFL, guarded solo-in-place, insert selection, raw/processed and pre/post-EQ taps | Demonstrated in [routing examples](../reference_models/fixed_point/fabric.py). Some examples use supplied test sources. External keys and arbitrary insert returns still require integrated wiring. [Live C1](LIVE-C1.md) adds a separate stereo selector for Main, PFL or AFL. The schematic now has separate house and cue enables. Verify firmware, load and mute behavior. |
| Metering | Peak, RMS, applied gain, clipping and diagnostic counters | [50 measurement points](INTEGRATION-INTERFACE.md#meter-readout) cover inputs, EQ, strip exits and buses. The host computes RMS from integer mean square. Per-strip readback includes applied and automatic gain, gate state and sample limiting. |
| Computer | Local USB recording and playback, group NETWORK recording and playback | Both can be present on the [same serving box](../../docs/architecture/LINKED-MIXERS.md#when-both-cables-are-connected). USB firmware, the virtual soundcard and the device selector are separate work. |
| Expansion | Two LINK directions, fixed channel IDs, alignment, timing leadership and PC handoff | The digital tests assume a known topology, a distributed tick, PHY status and validated session indications. Real cable and clock tests are pending. |

## Outside the mandatory signal path

- The analog front end must provide microphone preamp gain, input/output switching and independent 48 V phantom on eligible microphone inputs. Digital trim cannot replace that hardware. The headphone amplifier and volume control also require physical implementation.
- The [advanced processing programme](DSP-ENGINE.md#shared-advanced-algorithms) covers delay, intentional echo, reverb, chorus, flanger, multiband compression, speaker crossovers, FIR correction, feedback detection and suppression, automatic mic mixing, noise reduction, acoustic echo cancellation, speech enhancement, FFT, spectrum display and real-time audio analysis. These require their own processing, memory and delay budgets. The mandatory build does not dedicate them to every input.
- The [browser sketch](../../docs/architecture/channel-eq.html) previews EQ interaction. A live console, saved shows, clock supervision and safe analog controls need the full software and hardware stack.

## Twelve independent inputs under test

[Thirty-six distinct presets](../reports/audit/latency.json) exercise all twelve mono engines together at each of the three rates. Every preset uses its own eight bells, cut frequencies, trim, thresholds and timing. The test varies automatic modes, detector types and bypass per strip. Across 25,344 channel samples the wet values, applied gains and fourteen internal row results match the integer reference. Isolated impulses in each input left all 6,336 observed inactive channel samples at zero. This checks digital isolation, including state separation. Analog crosstalk and shared supply noise remain unmeasured.

Only Main L/R leave the mixer in the all-input test. The twelve other row results are checked **inside** the matrix and remain zero at the physical FLEX output gate. A mono strip has one dynamics envelope per input. Stereo behavior is a software control choice. The [live update limits](MONO-INPUTS.md#live-edit-limits) apply even with stable filter endpoints.
