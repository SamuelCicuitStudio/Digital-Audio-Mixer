# Sample formats and arithmetic

[RTL](../rtl/dsp/arithmetic/) · [Integer model](../reference_models/fixed_point/arithmetic.py) · [Float model](../reference_models/floating_point/signals.py) · [Tests](FPGA-TEST-PLAN.md)

Use two's complement. Qm.n counts the sign in m. A 32-bit transport slot describes framing. The proposed wire representation left-aligns a 24-bit PCM code and zeroes eight spare bits. Unpack once, then apply the numeric format for each stage. Confirm serial alignment with the converter and USB models before freezing it.

| Boundary | Format and rule | State |
| --- | --- | --- |
| External PCM | Q1.23, codes −8,388,608 through +8,388,607 | Exercised as integers |
| Signed gain | Q3.15, unity 32768, range −4 to 4 − 2⁻¹⁵ | Tested probe |
| Product | Full 24 × 18 → 42 bits, Q4.38 | Tested probe |
| Gain output | Divide product by 2¹⁵, round nearest ties to even, clamp to signed 24 bits | Tested probe |
| MAC | 48 or 64 bits with 38 fractional bits, one overflow guard bit, saturate each addition | [Cancellation test](PHASE-1-RESULTS.md) |
| Working sample | Q5.27, ±16 range, 4 integer guard bits above PCM. Shift a PCM code left 4 after widening. | Used by Phase 1 filters. Q1.31 comparison open |
| Biquad | Begin Q3.29 coefficients × Q5.27 samples → 64-bit products, 67-bit five-term sum before rescaling | Tested one section. Bound state growth for cascades. |
| FIR | W sample bits + C coefficient bits + ceil(log₂ T) for T terms | Tested T = 3, 8 and 16. Tighten from sum of absolute tap weights and crest factor |
| Dynamics | 32-bit square → 64 bits. Add ceil(log₂ N) guards for an N-sample energy window before division. | Compare scaled accumulators and wider state |
| Mixer | 32 × 18 → 50 bits. Allow 58 bits for a 192-way sum or test a 64-bit accumulator. | Proposed. Quantize once per destination. |

For the probe, the largest product is 2⁴⁰ when both inputs are most negative. A 48-bit signed sum overflows on the 128th such product. A 192-way full-scale mix needs at least 49 bits for these operands. Overflow is intentionally exercised. Saturating each step can make a sum order dependent. Bound levels and accumulate wide before choosing a production bus.

## Tested transaction contract

`betty_dsp_probe` accepts one transaction on a rising edge with `valid=1`. Reset has priority, clears the ramp to mute, zeroes outputs and flushes pending products. The transaction uses the gain present **before** the edge. The same edge moves the ramp toward `target` by at most unsigned `step`. Zero holds, 262143 reaches any target. Invalid cycles pause the ramp. Advance once per sample per channel, with separate state for multiplexed channels.

At the next rising edge, `out_valid` marks both the scaled 24-bit sample and the updated raw 48-bit MAC. A bubble holds both data registers, clears output validity and clears the per-result clip flags. `first` starts a new dot product with this term. `bypass` passes dry PCM at the same latency while the independent MAC still receives the gained product. Negating the most negative PCM code clips at positive full scale.

## Precision gate

The integer model divides by a power of two using a signed floor quotient and nonnegative residue. Increment above half, or on a half with an odd quotient. Compare against independent floating rounding and absolute-magnitude test vectors. Track signed bias, peak and RMS error, spectra, SNR, THD+N, clip counts and truncation versus convergent rounding for each reduction. Evaluate triangular dither at final output only, with reproducible independent channel seeds and a documented noise budget.

For each quantized IIR check pole radius, swept gain, internal state maxima, coefficients near extreme Q and cutoff, interpolation stability, impulse decay, silence after excitation and limit cycles. Fixed-point values have no floating denormals. Test zero and ±1 LSB explicitly. Validate tiny signals in the float reference separately. The [precision study](PHASE-1-RESULTS.md) reports error against SciPy and measured digital impulse tails for selected filters. Converter and listening tests remain open.

## End-to-end error

[Measured strip response](../reports/audio_quality/README.md#digital-input-strip) compares Verilog output with a floating-point cascade, including quantized input. Flat-tone comparisons instead include input quantization. The [vectors](../audit/numeric.py) use deterministic seeds. A matching integer model verifies rounding and saturation decisions for the exercised samples. It cannot independently prove adequate precision. Retain the 192 kHz narrow-cut caution from the [coefficient sweep](../reports/audio_quality/S027C-eq.json).

## Coherent sums and stability

The integrated [bus MAC](../rtl/mixer/bus_mac.v) multiplies signed Q5.27 by Q3.15 and accumulates with **42 fractional bits** in 61 bits. Negative full scale times −4 reaches positive four exactly. For N coincident full-scale PCM inputs the minimum signed width is `1 + bit_length(4 × N × 2^42)`. Allowing the entire Q5.27 range raises the four to 64. Each 86-term, fourteen-row scene must leave at least thirteen terms for the other rows. A single row can therefore contain at most 73 terms. It requires 52 bits for PCM at maximum gain, or 56 for full internal range. Even the generic 1,023-term bound needs only 59 bits for that range. The multiplier and sum have room before rounding. The Q5.27 row result, PCM strip return and final 24-bit physical outputs can still saturate. Preserve headroom through the graph, especially between cascaded rows. Count and inspect clip events.

For feedback codes `f,g` with stored signs and `S = 2^29`, the normalized characteristic polynomial is `z² − (f/S)z − g/S`. The [upload guard](../rtl/dsp/dynamics/strip_bank.v#L30) requires `g > −S` and `−(S−g) < f < S−g`. The strict interval also implies `g < S`. This is the second-order Jury test on the quantized coefficients. It proves the static denominator condition for accepted rows. It cannot bound state transients at a coefficient change.

The [additional grid](../reports/audio_quality/stability.json) tested nine shapes from 10 Hz to 0.4999 times the sample rate, including experimental shelves, notch, bandpass and allpass. All 3,303 representable cases had radii below one. The largest observed radius was 0.99999425. Another 324 shelf configurations exceeded Q3.29 and were rejected before upload. The narrowest settings can sustain measurable tails. Half a second into the edit experiment, the final 1,024 samples at 192 kHz retained up to 12 Q5.27 codes with small steps and 5,388 with an abrupt replacement. A finite tail does not prove a permanent limit cycle. See [live edit evidence](MONO-INPUTS.md#live-edit-limits).

## Independent rounding proof

[Yosys SAT](../reports/audit/round-sat.json) proved the [rounding and clipping primitive](../rtl/dsp/arithmetic/round_sat.v) equivalent to [a magnitude-based calculation](../audit/round_miter.v) on every binary input of the seven distinct integrated formats. The production circuit rounds a signed floor quotient using its positive remainder. The comparison expands the sign by a bit, takes the absolute value, rounds a positive integer, caps the magnitude separately for each sign and restores the sign. Both the final bits and the clipping flag must match. Substituting ties away from zero in the comparison produced a counterexample for each format. This check does not cover X states, scaled operands before rounding, downstream saturation, analog noise or mapping equivalence.

From `fpga/` run `python3 audit/prove_round.py build/round-proof build/round.json` with Yosys on the path. [The driver](../audit/prove_round.py) extracts the parameter triples from the current top. It requires a proof and a failing negative control for every combination. Improvements to the proof do not change the released Verilog.

## Checking a whole EQ curve

[Continuous magnitude check](../reference_models/eq_precision.py) · [Measurement script](../audit/bell_bounds.py) · [Results, settings and failing frequencies](../reports/audio_quality/bell-bounds.json)

Checking the error at each bell centre can miss a narrow peak on the slope. Checking one band at a time can also miss a large total error. The reference tool accepts the current rate and up to eight `Bell` settings. It compares the cascade of quantized coefficients against the corresponding binary64 design coefficients. The earlier 0.05 dB comparison target is the default. A second trial uses 0.10 dB. Both use conservative rational bounds on the ratio of squared magnitudes. Neither is a product specification.

| Rate | Individual bells within 0.05 dB | Within 0.10 dB | Mixed eight within 0.05 dB | Eight identical low cuts, sampled peak error |
| --- | ---: | ---: | --- | ---: |
| 48 kHz | 2,058 / 2,058 | 2,058 / 2,058 | Yes | 0.12249 dB |
| 96 kHz | 2,058 / 2,058 | 2,058 / 2,058 | Yes | 0.35289 dB |
| 192 kHz | 2,050 / 2,058 | 2,056 / 2,058 | Yes | 1.05238 dB |

The last column stacks eight **bell** cuts at 23.09564 Hz, −15 dB, Q 12. It is an extreme stress case. The sampled maxima use 8,193 frequencies from 20 Hz to 20 kHz. Exact sign tests find a violation at all three rates. The 33 probes per individual bell in the [old sweep](../reports/audio_quality/S027C-eq.json) caught the same violations at these two thresholds. Other shapes and parameter values can behave differently. The two individual errors above 0.10 dB were both at 192 kHz, 23.09564 Hz, Q 12 and ±15 dB.

### How to reproduce the bound

Set `x = sin²(πf/Fs)`. From DC through Nyquist, x fills [0,1]. For a real three-tap row (a, b, c) the squared magnitude is `(b + (a+c)(1−2x))² + 4(a−c)²x(1−x)`. Treating the supplied coefficient values as exact rationals, multiply these polynomials across the cascade. Use the stored signs for feedback and check stability first. Compare both cross-products against the allowed power ratio. After conversion to the Bernstein basis, nonnegative coefficients certify a nonnegative polynomial over that interval. A negative endpoint supplies a counterexample. Subdivide mixed intervals at the midpoint using integer de Casteljau steps. Stop as unresolved when the work limit is reached. The reader independently evaluates counterexamples with a tangent-domain target and a complex frequency response.

Use `screen(rate, points)` before offering a precision guarantee for a static curve. Only `within` certifies that comparison. Show an offending frequency for `outside` and require further analysis for `unresolved`. Preserve the requested settings. This optional controller calculation does not change HDL parameters or block direct writes. It omits HPF, LPF, DC filtering, sample rounding, headroom and changes in state during motion. Keep the [live edit policy](MONO-INPUTS.md#live-edit-limits) and the measured PCM checks separate.

Run `python3 audit/bell_bounds.py build/bell-bounds.json` and `python3 -m unittest discover -s tests/regression` from `fpga/` with NumPy installed.
