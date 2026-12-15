# Phase 1 · DSP foundations

**14 December 2026 · S022** · [Reproduction](../README.md) · [Implementation and test records](../reports/implementation/S022.json) · [Precision study](../reports/audio_quality/S022.json) · [Phase gates](FPGA-DEVELOPMENT-ROADMAP.md)

## Scope and decision

Use the 64-bit accumulator for further mixing studies. Retain per-stage convergent rounding, saturation and overflow reporting. Preserve the biquad rounding remainder across accepted samples and qualify every coefficient set before loading it. The [test circuit](../rtl/top/betty_foundations.v) carries one independent stream. It establishes arithmetic behaviour, a sample schedule and a routed cost for a representative configuration.

### Arithmetic test pipeline

**Phase 1 study** · This earlier single-stream fixture also computes a parallel 64-bit dot product from the input. The output latency below belongs to this fixture.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["PCM24 at sample n"] --> B["Signed gain and ramp"]
    B --> C["8-tap FIR in Q5.27"]
    C --> D["Biquad with fraction saving"]
    D --> E["Round, saturate and flag"]
    E --> F["Peak and RMS<br/>window"]
    E --> G["PCM24 sample n<br/>25 clocks later"]
```

### Transaction contract

- A rising edge accepts audio when `valid && ready`. A synchronous reset cancels work, clears state and the tag counter, restores both filters to identity and sets gain to mute. Gain uses the pre-update value. A maximum unsigned step loads the target for the next accepted sample. Use a silent priming sample or bypass gain for immediate unity.
- While idle, pulse `write_coeff` for one full clock per signed Q3.29 word. Addresses 0–7 are FIR taps starting with the current sample. Addresses 8–12 are normalized b0, b1, b2, −a1, −a2. Higher addresses are ignored. A write blocks audio acceptance. Finish the set before sending audio. Busy writes are ignored. This bench interface has no scene transaction or live coefficient interpolation.
- `bypass[0]` passes the unscaled input. Bits 1 and 2 pass the FIR and biquad inputs respectively. Both filters still compute wet history. A switch preserves timing. Crossfading, state migration, and safe scene transitions remain integration work.
- `first` starts a new raw MAC sequence with the current product. The signed 64-bit total uses the ramped gain even with audio bypass enabled. `word_select` reads successive 16-bit slices from least to most significant while the result is stable. The output clip flag combines active audio-stage clipping with parallel MAC overflow. Bypassed filters suppress their wet-path clip flags.
- The meter consumes final PCM samples. It reports unsigned peak magnitude and integer RMS every 64 accepted outputs with the 16-bit index of the last sample, starting at 0 and wrapping modulo 65,536. The magnitude of −8,388,608 is representable. Use a longer epoch-aware sample identity for group synchronization.

### Measured simulation schedule

| Edge relative to acceptance | Operation |
| ---: | --- |
| 0 | Latch input, control and current ramp coefficient |
| 1 | Gain and independent MAC results available |
| 2 | FIR accepts the widened sample |
| 14 | FIR output valid |
| 15 | Biquad accepts FIR output |
| 24 | Biquad output valid |
| 25 | PCM result and clip flag valid |
| 26 | Earliest next input. Meter accepts previous PCM. |
| 53 | Snapshot available if the sample ended a window |

At 125 MHz, 25 clocks equal **200 ns** and the minimum launch spacing is **26 clocks**. Stalls between accepted inputs do not change pipeline latency. At 96 kHz the 64-sample meter window spans 0.667 ms. Its processing is off the audio path. The 16-tap linear-phase case would have additional group delay of 7.5 samples, independent of implementation clocks. The actual eight-tap symmetric test kernel adds 3.5 sample periods, about 36.46 µs at 96 kHz. Biquad group delay varies by frequency. None of these figures measures the analog path.

## Arithmetic evidence

A 192-term run of positive near-maximum products followed by the same negative terms generated 64 clips in the 48-bit accumulator and left a nonzero sum. Alternating their signs avoided that loss. The 64-bit path returned exactly zero in both orders. These are diagnostic overload cases. A wider sum preserves information until the destination's controlled conversion.

The FIR and direct-form I biquad each use a [sequential dot product](../rtl/dsp/filters/filter_dot.v) with four partial multipliers. Each 32 × 32 product is exact. Keep 56 fractional bits through accumulation and use 64 + ceil(log₂ N) signed bits for N terms. Round once per result, ties to even. For 16 all-minimum operand pairs the sum is +2⁶⁶. A signed 68-bit sum is required. The biquad retains the difference between pre- and post-rounding amounts for the next operation, clearing it on saturation. The previous two wet outputs remain in the feedback loop during bypass.

The [meter](../rtl/dsp/analysis/peak_rms.v) sums 48-bit squares with log₂(window) additional bits. A 24-step integer square root follows division by the window length. The output is the floor of the RMS in PCM codes. The minimum supported window is 32 samples. A smaller window could overlap an unfinished square root at one sample per clock.

## Numerical validation

The [Python study](../scripts/precision.py) compares against SciPy. At each rate it checks 12 second-order Butterworth filters and four resonant sections, using 4,096 logarithmically spaced frequency points from 5 Hz to 0.49 Fs. Quantized poles must lie strictly inside the unit circle. The low-pass numerator is adjusted for exact DC unity and the high-pass numerator for exact DC rejection. The first two error columns are maximum absolute complex response differences for the Butterworth family. The last column uses one PCM24 code as its unit.

| Rate | Largest pole radius | Before DC correction | After DC correction | Largest sample error |
| ---: | ---: | ---: | ---: | ---: |
| 48 kHz | 0.999345715318 | 0.00026946 | 0.00003673 | 0.06117 |
| 96 kHz | 0.999672804516 | 0.00108173 | 0.00006345 | 0.07493 |
| 192 kHz | 0.999836388630 | 0.00430720 | 0.00051392 | 0.17580 |

The time-domain study compares the eight-tap FIR and a 4.2 kHz low-pass biquad separately, before PCM conversion, on a 4,096-sample impulse record, mixed sine/sweep and tiny signed sequence. The engineering checks require a maximum of one PCM code for those reference cases and complex error below 0.001 for the section sweep. These thresholds are screening choices. They do not establish system SNR, distortion, jitter or inaudibility.

For 20, 80 and 4,200 Hz low-pass impulses, inspect the last 1,024 samples of a quarter-second record at each rate. At 20 Hz, rounding alone left peaks of 72,544, 291,015 and 1,164,952 internal Q5.27 codes respectively. Fraction saving reduced the final window to zero in all nine model cases. The 20 Hz test also ran in RTL at all three rates. Arbitrary coefficient updates or cascades still need their own stability study.

## Implementation

ISE 14.7 completed synthesis, translation, mapping, place and route and TRCE on **xc7a200t-2-fbg484**. The 8 ns internal constraint covered 523,553 paths and 10,284 endpoints. There were zero timing errors. The reported minimum period was 7.631 ns. Setup slack was **+0.369 ns** and hold slack was **+0.034 ns**. The critical path ran from biquad accumulator bit 7 to fraction-saving register bit 12. Recheck the small margin after any placement, clocking or pipeline change.

| Configuration | LUTs | Registers | DSP48E1 | Evidence |
| --- | ---: | ---: | ---: | --- |
| FIR, 3 taps | 496 | 399 | 4 | XST, no pads |
| FIR, 8 taps | 823 | 882 | 4 | XST, no pads |
| FIR, 16 taps | 1,339 | 1,652 | 4 | XST, no pads |
| Combined 8-tap lane with gain, MAC, biquad and meter | 2,397 | 2,285 | 13 | MAP and routed PAR |

The standalone FIR reports list no inferred BRAM. The combined design uses zero RAMB18/36 blocks, one BUFG, zero MMCM/PLL and 214 test IOBs. Multiplier reuse keeps the FIR DSP count fixed. A longer filter increases register and LUT use and adds one clock per additional tap. The test I/O exposes internal values in parallel. It cannot be used for board pin planning.

XST produced 54 constant-register trimming warnings for FIR dry, history and operand bits after widening PCM by four zero bits. MAP produced 216 warnings covering software subscription status and the intentionally missing LOC and IOSTANDARD definitions. External paths have no timing contract yet. No bitstream, board sign-off or measured analog performance follows from the internal clock result.

## Remaining verification

The next gate is one configurable channel strip, with headroom across cascaded sections, dynamics envelopes, coefficient transitions and aligned dry and wet paths. Prove timing with realistic clock constraints and simultaneous traffic before admitting a production profile. No complete mixer, converter interface, LINK, USB, Ethernet path or external memory has been implemented in this experiment.
