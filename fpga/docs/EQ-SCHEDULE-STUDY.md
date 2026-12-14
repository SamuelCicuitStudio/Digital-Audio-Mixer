# Does BETTY need to drop to six EQ bands?

[Current strip](MONO-INPUTS.md) · [Simulation and cost comparison](../reports/audit/eq-schedule.json) · [Original routed bottlenecks](FPGA-RESOURCE-BUDGET.md#where-the-original-route-missed-setup)

**Keep eight bands on the twelve mono inputs.** The original routing failures concentrate on distributing group state. Reducing the band count did not remove the EQ multiplier hardware or bring the output deadline forward under the current schedule. Six remains a fallback if a future workload requires more free clocks.

## What changed in the experiment

The [EQ engine](../rtl/dsp/filters/strip_eq.v) works through a channel's sections in sequence. Each of the twelve independent strips has its own engine. The six-band experiment skips bell slots 7 and 8 while preserving DC rejection, both cuts, the detector, dynamics and the 585-word control format. The six-point reference loads identity filters into the unused slots and exercises edits on bell 6. An extra control case compares it with the unchanged engine programmed with the very same six bells. Limiting only the number of points in the app leaves all eight slots in the processing schedule.

The [mixer](../rtl/mixer/system_mixer.v) starts all twelve strips at phase 2. Meanwhile the ordinary source loader runs through phase 188. Revision T waits until phase 230 to snapshot the processed samples. The experiments moved that capture, the subsequent twelve writes, the live-flag window, the fabric launch and the corresponding early-tick check together. The routing graph still has fourteen rows and 86 terms. No change was made to the implementation running in ISE.

| Engine | Programmed points in strip test | Strip clocks | Capture phase | Steady clocks | Two-pass peak | Spare at 192 kHz |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Current | 8 | 199 | 230 | 432 | 616 | 35 |
| Current, earlier capture | 8 | 199 | 206 | 408 | 592 | 59 |
| Current | 6 | 199 | 230 | 432 | 616 | 35 |
| Skip last two bells | 6 | 175 | 230 | 432 | 616 | 35 |
| Skip last two, earlier capture | 6 | 175 | 190 | 392 | 576 | 75 |

A shorter strip saves 24 clocks **in parallel**, once per sample. Eight bands with earlier capture also recover 24 clocks at the mixer. Dropping to six recovers another 16 clocks compared with that earlier eight-band schedule. The ordinary loader still needs its time. These comparisons use the shortest 651-clock frame under an assumed 125 MHz clock. The earlier eight-band peak requires at least 113.664 MHz for the mixer work alone. The original route's 11.517 ns worst period rules out relying on either schedule for 192 kHz. A byte-wide gigabit interface still has its own clock requirement.

## What the tests establish

Each of five Icarus cases ran a twelve-strip test with 3,456 PCM and gain comparisons, twelve live edits and checks on the completion vector every cycle. Each also ran a separate 60-frame integrated test at 48, 96 and 192 kHz with the original unity processing, two route banks, USB and NETWORK. The schedule must finish at the checked clock and deliver the expected DAC samples.

| Isolated mono filter, Yosys xc7 | Eight slots active | Six, two skipped |
| --- | ---: | ---: |
| DSP48E1 | 4 | 4 |
| FDRE | 965 | 965 |
| RAM32M | 51 | 51 |
| LUT1 through LUT6 primitives | 906 | 971 |

The skip logic changed the synthesis result. The storage dimensions were held constant. A redesign with a different wire format or memory layout could have different costs. These are isolated primitives with no pads or clock buffers. They cannot be subtracted directly from the ISE placement count. No physical clock or measured power saving follows from fewer cycles.

## Replay with six complete mixers

[Linked comparison](../reports/audit/eq-line.json) · [Reference trace](../reports/audit/line-dsp-T.json)

A separate Verilator test replaced only `system_mixer.v` with the eight-band phase-206 version. In the bench only the expected high-water count changed. All nine combinations of three sample rates and PC positions 0, 2 and 5 passed. Each reached 592 clocks in the two-pass test. The 4,104 end-of-frame snapshots matched the reference file byte for byte, including launch samples, processed samples, gains and DAC words. That covers 49,248 processed sample and gain pairs. The reference fixture checks the values with the fixed-point model. This comparison excludes intermediate cycles, control cutoffs, real link delay and clocks.

## Before changing the default

The frame boundary still controls DAC service. Earlier completion would increase the processing margin while leaving that boundary in place. Moving the trigger also changes which late writes and aborted frames can participate. Repeat the fault, meter, handover and full paired regressions against a new explicit contract before adopting a change. Require a new synthesis, route, timing and clock crossing review.

## Repeat in a scratch directory

From `fpga/` use Python 3.11+, the existing NumPy and SciPy dependencies, Bash, Icarus and Yosys. Use Verilator and a C++ toolchain for the six-system comparison. Use new output paths. All alternate modules are created under the build folder.

```bash
python3 scripts/prepare.py
python3 audit/eq_fallback.py prepare build/eq-study
bash audit/eq_fallback.sh build/eq-study
python3 audit/eq_fallback.py report build/eq-study build/eq-study.json
python3 audit/line_dsp.py build/eq-line
bash audit/eq_line.sh build/eq-study build/eq-line
python3 audit/eq_line.py build/eq-line build/eq-study.json build/eq-line.json
```

[Case builder and verifier](../audit/eq_fallback.py) · [Simulation runner](../audit/eq_fallback.sh) · [Linked test](../audit/eq_line.sh) · [Trace comparison](../audit/eq_line.py)
