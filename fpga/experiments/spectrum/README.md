# Selected meter tap for the EQ spectrum

**Isolated feasibility test · 14 December 2026** · [Measured results](../../reports/audit/spectrum-tap.json) · [Operator requirements](../../../control-ui/FEATURES.md#spectrum-proposal)

A peak and a mean-square level cannot identify the frequencies that produced them. Copy a selected stream of signed 24-bit samples before the [meter](../../rtl/dsp/analysis/meter_bank.v) discards the sign and accumulates its 64-frame statistics. An external observer could then run a windowed FFT. This experiment leaves the [issued mixer](../../rtl/mixer/system_mixer.v) unchanged.

## Observed behavior

[The fixture](tb_selected_tap.v) instantiates the unmodified meter bank. It reads its internal scan phase, lane and queue in simulation. Phase 1 visits one of 50 words. Phase 5 of lane 49 completes the scan. The [observer](selected_tap.v) latches the requested lane and tag at frame start. It copies the sample when that lane passes and publishes only after the scan completes. A restart invalidates a partial copy. Requests 50–63 and disabled acquisition produce no samples.

A stalled reader retains the old word, source and tag. New samples are dropped and counted with saturation. Simultaneous consumption and replacement are allowed. No observer output drives the scanner or audio path. On a tag gap the FFT client must discard its partial window. On a source change or stop the consumer must discard retained data from the previous session.

| Test | Result in both simulators |
| --- | --- |
| Scanning | 50 active lanes, 14 invalid requests, disabled selection, request change mid-scan, positive and negative sample extremes |
| Restart and reset | One interrupted scan discarded. Reset cleared valid and drop count during a partial scan. |
| Display blocked | 63 completed samples dropped in addition to the interrupted scan. The earlier sample stayed stable and the meter still published tag 129. |
| Ordered samples | All 7,168 words and their lane and tag fields agreed, including wrap through zero. |
| External FFT | 1,500 Hz at −6.0206 dBFS and 6,000 Hz at −18.0618 dBFS in all three captures. |

The stimulus enters **lane 12**, the position allocated to the first post-EQ sample. It does not pass through a biquad in this fixture. Frame spacing is 2,604 / 1,302 / 651 simulation clocks for 48 / 96 / 192 kHz. A periodic Hann window over 1,024 / 2,048 / 4,096 samples gives 46.875 Hz spacing. The Python analysis normalizes coherent gain and measures bin-centred sinusoids. A production display needs low-frequency resolution and leakage tests with arbitrary tones and noise.

The standalone Yosys XC7 mapping of the observer inferred 49 LUT primitives and 159 FDREs with no DSP48 or block RAM. This excludes the existing scan, an asynchronous queue, FFT, transport, filters and the consumer. Hierarchical signal references are test-only. Integration would require explicit signals, load and timing checks, a safe clock crossing, bounded bandwidth, access control and unit/epoch identification. No new production pins are implied.

## Reproduce

From `fpga/` use Python with NumPy, Icarus, Verilator and Yosys. The shell step requires Bash and a C++ build toolchain. The last command writes a fresh report for comparison.

```sh
python3 experiments/spectrum/check.py build/selected-tap
bash experiments/spectrum/run.sh
python3 experiments/spectrum/check.py build/selected-tap build/selected-tap/report.json
```

The simulation traces must match byte for byte. The validator also checks tag progression, PCM stimulus, detected frequencies and levels independently. Tool versions and source hashes are in the linked result.
