# Isolated Main L/R processor

**Simulation candidate · 14 December 2026** · [Evidence](../../reports/audit/main-pair.json) · [Group policy](../../../docs/architecture/LINKED-MIXERS.md#one-console-for-the-entire-line)

[This Verilog-2001 candidate](main_pair.v) accepts two signed 24-bit words representing the stereo sum. A 585-word configuration feeds two independent filter histories, each with DC block, high-pass, eight parametric sections, low-pass and a detector section. One linked gain computation drives both sides. Left and right therefore retain separate filter memories while gain reduction follows the louder side. This is a proposed **output** stage. The twelve independent mono input paths are unchanged.

## Results and schedule

Icarus and Verilator produced identical output words, applied gain and overload flags for all 768 stereo frames. [The bench](tb_main_pair.v) uses 256 frames each at 48, 96 and 192 kHz with the existing eight-band test profile, left-only excitation from rest, right-only excitation, opposite and identical inputs, unequal random peaks and a complete bypass ramp in both directions. [The oracle](check.py) enables the second input in a temporary copy of the fixed-point reference. The peak-driven gain path engaged at every rate. The result does not cover all settings, live edits, saturation before the sum or actual acoustics.

| Sample rate | Minimum clocks at target | Current mixer peak | Pair after accept | Margin if serialized |
| --- | ---: | ---: | ---: | ---: |
| 48 kHz | 2,604 | 616 | 199 | 1,789 |
| 96 kHz | 1,302 | 616 | 199 | 487 |
| 192 kHz | 651 | 616 | 199 | −164 |

These are optimistic arithmetic margins before handoff and any additional buffering. At 192 kHz a serial extension cannot fit. A separate pipeline could consume the prior complete Main sum while the next input frame runs. That would require explicit latency, relative AUX/PHONES alignment, frame tags, a safe mute path, bypass handling and a new integrated route. A single master across boxes also needs processed transport or synchronized partial sums, with final gain reduction applied exactly once.

Yosys XC7 mapping of the isolated module estimated 30 DSP48E1s, 1 RAMB18E1, 102 RAM32M, 3,747 FDRE/FDSEs and 3,387 LUT1–6 primitives. No combined resource, clock or power result follows from these counts. Verilator reported 27 width expansions, four truncations and four missing output pins, including unused trim clip indications. The simulation keeps these warnings visible in `lint.log`. Yosys reported inferred RAM port resizing. Review them before integration.

## Reproduce

From `fpga/` with Python, NumPy, SciPy, Bash, Icarus, Verilator, a C++ toolchain and Yosys, run the following. The script leaves the system target and ISE inputs alone.

```sh
python3 experiments/main_pair/check.py build/main-pair
bash experiments/main_pair/run.sh
python3 experiments/main_pair/check.py build/main-pair build/main-pair/result.json
```

Compare the result with the [saved JSON](../../reports/audit/main-pair.json). The pair is outside the system source list and has no physical output assignment.

## Parallel timing experiment

[Simulation fixture](tb_main_pipeline.v) · [Reference check](pipeline.py) · [Results](../../reports/audit/main-pipeline.json)

Can the pair work on a finished stereo sum during the next mixer frame? The fixture observes the unchanged [full-system bench](../../simulation/system/tb_system.v). On a sample tick with a complete mix it accepts the previous Main pair. The processor produces a result after 199 clocks and a separate register captures it on clock 200. The next tick consumes this register only when the data is fresh, the mixer is complete and mute is clear. This costs one extra sample period relative to the original Main handoff. It adds about 20.83, 10.42 or 5.21 µs at 48, 96 or 192 kHz respectively. Analog conversion and other buffers are excluded.

For each rate the original bench ran 20 frames with its 86-term routing transition, USB and Ethernet traffic and its own DAC checks. The observer accepted 19 completed sums, then showed 18 delayed outputs before the original bench stopped for mute. The first two tick observations were silent. The final observation during mute was zero. The two simulations agreed on every observed sample, gain, overload bit, frame order and summary. The integer model independently checked the two channels against the original expected DAC words. Each rate retained the 616-clock mixer peak.

An initial run gave inconsistent summaries under Verilator when reading stimulus loop counters hierarchically. The revised fixture timestamps actual tick edges independently and checks host totals at mute. The runner uses `--public-flat-rw` to retain visibility of the host counters. The verifier requires matching positive frame counts, the intact original PASS signature, complete traces and reference words. It rejects a zero count.

Reproduce after the isolated steps above with the following commands from `fpga/`.

```sh
python3 tests/vectors/system.py
bash experiments/main_pair/pipeline.sh
python3 experiments/main_pair/pipeline.py build/main-pair build/main-pair/parallel.json
```

This test uses a parallel observation destination. The original serial DAC still carries the original words. The experiment does not prove a modified converter path, recovery after mute, atomic reconfiguration, multi-box partial sums, combined resource use or timing closure. Real integration needs an output validity fence through reset, bypass and group epoch changes. Decide whether the AUX paths also need a matching delay before enabling any output stage.
