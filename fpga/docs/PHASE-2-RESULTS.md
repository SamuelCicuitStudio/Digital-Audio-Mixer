# Phase 2 · BETTY stereo channel strip

[ISE project](../projects/ise/strip.xise) · [Verilog](../rtl/top/betty_strip.v) · [Numerical and routed evidence](../reports/implementation/S023.json) · [Live switching](../reports/implementation/S023-live.json)

**Historical test design.** The [integrated mixer](MONO-INPUTS.md) now has one independent EQ and detector per input. This paired design remains available for regression. Its channel controls and resource figures describe only the Phase 2 build.

## Audio transaction

Accept a pair of signed PCM24 samples and an optional external key on `valid && ready`. For a mono input use a zero right channel. After 223 clocks, `out_valid` identifies the two results, `overload` and the applied processing gain (32768 is unity). This includes automatic gain and limiting. The meter precedes dry blending and the preset fade. There is no downstream ready. Reset cancels an unfinished result, clears valid history and requires a new configuration.

The signed trim includes polarity. The [filter sequencer](../rtl/dsp/filters/strip_eq.v) runs seven independent direct-form I sections on each side with one shared arithmetic unit. The test chain uses a DC blocker, HPF, low shelf, parametric peak, high shelf and LPF. Section seven feeds a separate de-esser detector from the post-EQ signal. Alternate coefficients support notch, all-pass and band-pass. States are Q5.27. The first four sections feed back twice the last rounding residue minus the previous residue. The final three retain one residue. Saturation clears residue. An earlier first-order-only run exceeded the 0.05 dB limit at 96 kHz.

The [linked detector](../rtl/dsp/dynamics/linked_dynamics.v) takes the greater absolute level or an external key. RMS mode uses the last completed 32-sample window. The gate has open and close thresholds and a hold. The main gain table combines expansion and hard or soft knee compression. The second table attenuates the full signal on sibilant peaks. Attack and release limit the gain change per sample. Hold delays recovery. AGC follows RMS, ALC follows peaks. Both default off and freeze below the configured noise floor. A 17-step division limits the linked signal against a sample ceiling. Inter-sample peaks and dry bypass are outside this limiter.

## Control interface

Write the inactive bank in address order with `cfg_write`. Address zero restarts an upload. Pulse `cfg_commit` separately. The [bank](../rtl/dsp/dynamics/strip_bank.v) checks order, length, field ranges and pole stability after quantization. A bad request pulses `fault`. The first valid load enables processing. A later load fades to silence over 32 accepted frames, switches once, invalidates histories and returns over 32 frames. This produces a brief dip. Ordinary bypass slews the aligned dry/wet blend by 1/32 per accepted sample and keeps filters running.

| Word | Packed value |
| --- | --- |
| 0–34 | Seven rows of signed Q3.29 b0, b1, b2, −a1, −a2 |
| 35 | Bits 0 to 4 select external key, RMS, gate, automatic gain and peak mode for automatic gain |
| 36–38 | Gate open, close and hold samples |
| 39 | Release step in high half, attack step in low half |
| 40–43 | Noise floor, automatic target, step and maximum gain |
| 44–47 | Peak ceiling, dynamics hold samples, signed 18-bit trim with 15 fraction bits, reserved zero |
| 48–303 and 304–559 | Two unsigned gain tables, eight interpolated bins per octave, unity 32768 |

Use the [control compiler](../reference_models/floating_point/strip.py) and [integer reference](../reference_models/fixed_point/strip.py) together. A 32-sample hold at 96 kHz lasts 333 µs. Step controls specify gain increments per sample, so the control layer must scale time settings with sample rate.

## S023 results

16 Python tests passed. The [vector bench](../simulation/integration/tb_strip.v) matched the integer oracle for 4,167 stereo transactions across six profiles in both ISim and Icarus. Seed 0xB379 covers random PCM and keys alongside level steps, extremes, bypass, configuration rejection and transitions. The [live bench](../simulation/integration/tb_strip_live.v) checked 70 frames with a concurrent update, polarity reversal and reset. Both engines also passed the previous nine benches after the shared filter change.

The [study](../tests/vectors/strip.py) compares 8,192 samples with a double-precision SciPy cascade using the same quantized coefficients. Spectral checks include bins above 1/8 of the impulse amplitude. The limits are eight PCM codes, 0.05 dB and 0.01 radians. A separate half-scale impulse decayed to zero in all 1,024 samples tested after a quarter second at each rate. The largest internal peak in that test was 73,833,818 Q5.27 codes (0.5501 full scale). Boosted presets can still saturate.

| Rate | Peak error in PCM codes | Magnitude error, dB | Phase error, rad | Whole clocks at 125 MHz | Spare after 224 clocks |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 48 kHz | 0.26849 | 0.000700 | 0.0000970 | 2604 | 2380 |
| 96 kHz | 0.12615 | 0.000223 | 0.0000458 | 1302 | 1078 |
| 192 kHz | 0.13516 | 0.000186 | 0.0000250 | 651 | 427 |

Hard and soft knee gain errors stayed below 0.0380 and 0.0237 dB over 2,048 levels (limit 0.25 dB). A separate analytical attack, hold and release reference differed by at most 9.894 gain codes (limit 128). The linked test retained the 2:1 amplitude ratio within one PCM code. These are digital tests of specific presets. They exclude analog noise and listening tests.

## XC7A200T-2FBG484 implementation

ISE 14.7 completed XST, NGDBuild, MAP, PAR and TRCE. All signals routed. The 8 ns internal constraint covered 1,655,602 paths with zero errors. Minimum period 7.901 ns, worst setup slack +0.099 ns from controls/group_105 into the settings memory, hold +0.010 ns. Recheck both small margins after integration. MAP used 3,120 LUTs, 2,178 registers, 26 DSP48E1 blocks, two RAMB36 and two RAMB18 blocks and one global clock buffer.

XST reported 233 warnings including disconnected trim clip flags (legal trim fits Q5.27), unused meter tag and ready, bounded LUT indices and interpolation truncations, constants and unused bits. MAP reported 194 warnings for omitted pin locations and standards. The 192 IOBs expose parallel simulation signals. No board I/O timing, real connector count, analog latency, temperature qualification or production programming file follows from this run.

The 223-clock path takes 1.784 µs at 125 MHz. Reserve at least 224 clocks between starts plus one for the bank clear at a switch. The lane retains one pair's state. Sharing across more pairs requires additional context storage and scheduling. The measured strip alone cannot establish the full mixer capacity.

## Reproduction

Run [host preparation](../README.md) on a clean checkout. Under `fpga/` with the ISE environment loaded, run these terminal commands. Run the Icarus step on a Linux host with Icarus installed. Substitute the build directories printed by each command.

```bash
bash scripts/verify.sh isim strip strip_live
bash scripts/verify.sh iverilog strip strip_live
bash scripts/ise.sh strip
python scripts/evidence.py strip build/isim.XXXXXX build/iverilog.XXXXXX build/check.json --study build/strip_study.json --routed build/strip.XXXXXX
python scripts/evidence.py strip_live build/isim.XXXXXX build/iverilog.XXXXXX build/live.json
```

Use `xtclsh ../../scripts/project.tcl strip` from a clean `projects/ise` directory without an existing strip project to regenerate the XISE file. The build needs no Project Navigator window. Keep at most one session when inspecting the design interactively.
