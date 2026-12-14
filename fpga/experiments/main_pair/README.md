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
