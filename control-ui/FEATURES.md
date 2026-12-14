# BETTY control features under review

**14 December 2026 · Offline prototype.** Use this inventory for operator review. A control visible here does not freeze an FPGA register, a controller model or an electrical design. The [current implementation](../fpga/docs/PHASE-7-RESULTS.md) has simulation evidence and unresolved timing work.

| Surface | What the operator can try | Device boundary |
| --- | --- | --- |
| Patch | Name and assign twelve FLEX sockets. Choose mic or line. Confirm 48 V on mic XLR. Fixed Main and Main-only phones remain separate. | The FPGA gates sample directions. External preamps, break-before-make switching, settling, inhibit, verification and fault handling remain essential. Browser selections have no electrical effect. |
| Input | Trim, polarity, DC block, cut filters, eight independent parametric bells, bypass and signal tap | Twelve independent mono paths in [the strip design](../fpga/docs/MONO-INPUTS.md). The graph is floating-point. Knob ranges and exact coefficient conversion still need validation. |
| Dynamics | Gate, expansion, soft-knee compression, de-essing, limiting, AGC or ALC. Select the detector and edit shared timing. | The design shares gain control within a strip. The static curve illustrates selected behavior. It does not predict transient response or measured gain reduction. |
| Faders | Level, pan, mute, solo in place, two software groups, two-finger changes | Panning and send gains require compiled coefficients. Solo in place changes the simulated destination mix. Dedicated PFL and AFL buses are absent. |
| Main L/R | Independent stereo master on every box. Open its EQ or dynamics from the master strip. The pair shares the settings. | **Proposed output processor.** Current RTL sums the pair without separate output EQ or dynamics. The prototype applies an illustrative common dynamic gain to the meter pair. Input processing remains independent. |
| Monitor mixes | Select one wired AUX. Adjust each source, tap, level and mute. Set a common pre/post mode or individual exceptions. | Each enabled FLEX output consumes a bus row. Post-fader gain combines channel and send levels. A pre-fader send ignores the channel level. A remote raw tap has a separate destination fader. |
| Chain | Set output unit, source bank and PC endpoint separately. Mix local strips and remote raw inputs. Recall without unmuting. | The prototype uses fixed numbered logical blocks, one clock leader and up to six units. Real discovery, loss handling and authoritative slot mapping must come from the controller. USB is local to the serving unit. |
| Scenes and presets | Browser snapshots, undo, redo and processing-only presets | Topology changes clear computer returns and release phantom. Role changes clear affected routes. Actual staging, readback, transition limits and recovery remain open. The [group trial](../fpga/docs/AUDIO-FABRIC.md#coordinated-scene-changes) found partial activation possible. |
| Spectrum | Off, synthetic trace or a single browser mic, peak frequency, hold and estimated post-EQ trace | Raw, post-EQ, processed and Main **level** observers exist. Their aggregate values do not contain FFT bins. No live device spectrum transport exists. |
| Additional processing | Only the controls listed above are exposed | Shared time effects, inserts, speaker processing and other [Phase 8 studies](../fpga/docs/PHASE-8-RESULTS.md) need separate admission and verification. |

## Main processor proposal

Process the selected output pair after summing. Apply the same EQ coefficients to two independent filter histories. Use one stereo gain decision for dynamics so a loud transient on one side does not pull the stereo image sideways. Keep separate channel detectors on the twelve mono inputs. Test the location of final limiting relative to master gain, output rounding and mute ramps. Test left-only impulses, antiphase material, unequal peaks, bypass transitions, clipping and matching PHONES.

At 125 MHz a 192 kHz frame has at least 651 clocks. The current peak consumes 616 in simulation. The 35-clock difference is scheduling headroom at a target frequency. It gives no assurance of timing closure. Compare a pipelined parallel output path with a separately admitted schedule. Budget both sides, transition work, added delay and alignment with other outputs. Prove all rates under a maximum scene before enablement.

## Spectrum proposal

Use a read-only, selected observation point on the unit that owns the signal. A request must identify the unit, slot, tap, sample rate and epoch. Offer raw or post-EQ on an input, and a defined L or R tap on Main. The [existing meter interface](../fpga/docs/INTEGRATION-INTERFACE.md) publishes aggregate levels across 64 frames. A [separate FPGA experiment](../fpga/experiments/spectrum/README.md) recovered the ordered samples in simulation. The device still needs a buffered path to the analyzer or a local FFT. Level history alone is insufficient.

Start with one observer. Transfer tagged samples to a bounded buffer. At 192 kHz, a single 32-bit word per sample is 768,000 bytes/s before framing. Measure the transport and processor load. Apply anti-alias filtering before any downsampling. Transform a window, reduce it to log-spaced bins and send only the display data over control Wi-Fi. For example, 192 two-byte levels at 20 updates/s cost 7,680 bytes/s before headers. Require a declared window, scaling, latency and drop counter. On missed samples discard the incomplete window. Never stop audio to catch up with the analyzer.

The demo trace is synthetic. Local mic uses a browser FFT with 8,192 samples or 16,384 above 60 kHz. Each log interval shows its strongest bin. The right axis is relative digital magnitude, independent of the left EQ gain scale. Post* adds the modelled response in dB. This is neither a measured post-filter tap nor a calibrated acoustic SPL instrument.

## Admission and control

The UI budgets 14 rows per destination unit. A stereo route reserves two terms. A mono route reserves one. Empty rows consume one silence term each. For example, 36 inputs panned to one pair and twelve silent FLEX rows use 84 of 86 terms. A full 72-input stereo fan-in would require 144 terms plus the other rows. A visible slot is not a promise of simultaneous fan-in. The warning allows exploration beyond the limit in this offline mock.

The controller must validate the entire proposed graph, including both transition banks, against [compile_line](../fpga/reference_models/control.py). Check source ownership, availability, gain bounds, physical masks and host feedback before accepting a request. Return the applied generation or a specific rejection. Resynchronize from readback after reconnect. Never infer that a command reached every unit from a UI animation.

## Verification scope

[Browser checks](tests/check.py) cover stored settings, gestures, layouts, patch and transport choices. [Scenario checks](tests/scenarios.py) exercise two contacts, linked routing, a synthetic 1 kHz browser audio stream, a denied microphone and a role change with existing remote sends. The 441 enumeration cases cover every ordered combination of source, destination and PC for one to six units. The 22 landscape sizes cover 568 × 320 through 1911 × 851 including short desktop windows. These are Chromium viewport tests. Physical touchscreens, RF conditions, actual computer drivers, complete state combinations and live hardware remain unverified.
