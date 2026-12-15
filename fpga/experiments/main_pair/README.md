# Isolated Main L/R processor

**Simulation candidate · 15 December 2026** · [Evidence](../../reports/audit/main-pair.json) · [Group policy](../../../docs/architecture/LINKED-MIXERS.md#one-console-for-the-entire-line)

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

## Collecting one group Main

[Results](../../reports/audit/group-main.json) · [Arithmetic and packet model](group.py) · [Isolated final adder](group_sum.v) · [Bench](tb_group_sum.v)

A single engine would need 156 jobs to pan 72 sources to L/R and preserve twelve empty rows. The installed schedule holds 86. Instead, each box could make two partial sums **after local input processing and pan, before clipping or Main processing**. With 12 local sources and twelve empty rows that costs up to 36 jobs on each box. This estimate excludes other sends, returns, effects and fades. The existing bus output already rounds, so use a wide tap or an independent MAC. Two boxes contributing +12,000,000 and −11,999,000 PCM units should leave +1,000. Clipping each box to PCM24 first leaves −1.

For one signed PCM24 word and one signed Q3.15 coefficient per side, a product has 38 fractional bits and magnitude at most 2⁴⁰. A signed 45-bit partial holds twelve such products. Signed 48-bit totals hold six partials. These bounds exclude additional sources, crossfade factors and extra gain. Keep the totals wide if the final stage needs headroom before limiting. The trial rounds once to PCM24 at its exit and reports saturation.

The Python study assigns a test version of 2 to a copy of the 325-byte record. The 72 low padding bytes, in slot order, carry an owner byte, a two-byte scene number, six zero bits, six presence bits and twelve signed 45-bit sums ordered by unit and then L/R. Fields run most significant bit first. Recompute CRC over the changed body. Both codecs reject the other version. **This is a sizing experiment.** The actual [protocol](../../docs/BETTY-LINK-PROTOCOL.md) still requires zero padding. The model checks matching epoch, sample, map, scene, owner and branch positions. It walks both branches toward the chosen owner for a single logical sample at a time. No elapsed clocks, buffering, authority transfer or hardware forwarding were simulated by the packet model.

One through six boxes and all 21 owner placements produced 1,008 stereo results. The model recovered every raw slot in 3,360 hop records, rejected twelve negative cases and matched a flattened rational sum on both sides. Early rounding or clipping changed 568 of 2,016 side results on these deliberately extreme vectors. This is a sensitivity test, not an expected field error rate.

Icarus and Verilator checked the isolated adder against those same vectors. After start it consumes six ordered positions, then emits one valid pulse on cycle seven. Missing, extra or nonzero absent entries, invalid sizes, permission loss, overlapping start and reset caused nine cancellations. Upstream must check the order, bounds and tags and hold permission. Yosys mapped the adder alone to 328 LUTs, 153 flip-flops and 53 CARRY4s without DSP or block RAM. Verilator reports three signed width extensions in the existing rounder. The result excludes I/O, MAC, clocking, buffers, codecs and Main effects. No placement or timing result exists for the adder.

Run from `fpga/` in a Linux environment with Python 3.10+, Icarus, Verilator and Yosys.

```sh
bash experiments/main_pair/group.sh
cat build/group-main/group-main.json
```

## One to six boxes on two byte links

[Source](main_node.v) · [Stream adapter](main_stream.v) · [Fixture](tb_main_line.v) · [Reference](main_line.py) · [Results](../../reports/audit/main-line.json)

At dispatch `s`, each box has the raw audio for `s` and a finished stereo contribution for `s − 1`. A pair of signed multipliers walks the twelve wet inputs over twelve cycles. Disabled inputs contribute zero. Missing enabled data or a second start invalidates that contribution. The two directions keep eight-entry histories indexed by the frame number. A chain of `N` units delivers the contributions for `s − N` together. At the owner, the left branch supplies all positions up to and including the local box. The right branch supplies only the higher positions. The adder reports its result seven clocks after dispatch. The local box is counted once.

Two ordinary `link_path` instances per unit carry the raw samples. The adapter changes the version byte and the 72 padding bytes on the way out. It reverses this operation on reception. It XORs the CRC of the byte differences, computed from zero without complement, into the trailer. This preserves a transmission error through translation. The existing receiver decides whether the record passed. The test observes that decision through a hierarchical probe. The candidate also checks owner, scene, reserved bits, branch membership and numeric bounds. A bad contribution prevents a complete Main sum. Correct raw audio can still pass when only Main metadata is invalid. Profile changes, loss of permission and skipped local dispatch numbers require a coordinated reset.

The fixture synthesizes processed input values and drives both directions simultaneously. Icarus 12 and Verilator 5.020 each matched the reference on all 4,600 records, 165,600 aligned raw slots, 397 stereo pairs and 1,903 silent unit intervals. The stress cases clipped 113 pairs. The 642 dispatches include all 21 owner placements and 35 negative runs at periods of 2,604, 1,302 or 651 clocks. The negative runs cover corruption, dropped records, incompatible versions, altered tags, invalid membership, missing or repeated local work and loss of authorization.

Run from `fpga/` and compare the JSON in the printed build directory with the saved results.

```sh
bash experiments/main_pair/main_line.sh
```

The script compares every byte from both simulators. On Verilator 5.020 without `--public-flat-rw`, the first raw mask was zero in this fixture with dynamically indexed stimulus. The dispatch count still passed. The script uses the option and requires exact trace equality. Investigate that simulator difference before relying on a different invocation.

Yosys XC7 mapping of the contribution logic and adapters alone used 7,212 LUT1–6 primitives, 6,184 FDRE, 199 RAM32M and two DSP48E1s. This excludes the existing link paths, twelve input processors, final Main processor and board I/O. The links here share a clock, with no cable or PHY delay. The design still needs a consistent scene and membership protocol, live failover, PHONES distribution, physical output inhibition and new integrated timing evidence. Revision T continues to use version 1.

## Six boxes with processed audio at the DAC

[Stage](stage.v) · [Connections](stage_probe.vh) · [Generator](stage.py) · [Offline checker](stage_check.py) · [U results](../../reports/audit/main-stage-U.json)

A disposable variant of the [full-line fixture](../../audit/full_line.v) exercises two layouts. One has five boxes with six inputs and six outputs each, plus a sixth box with twelve inputs. The other has 72 inputs and no FLEX outputs. Both retain dedicated Main L/R. Each layout runs nine 76-frame scenarios at 48, 96 and 192 kHz with the PC on box 1, 3 or 6. Box 3 leads the clock. The simulated PA owner varies across all six positions between resets and is always different from the PC gateway.

The experiment connects both LINK directions through the candidate, bypasses the gateway window unchanged and substitutes the processed pair at the input to the DAC queue in a generated copy of the top. All fourteen original rows still run. Pan coefficients vary by position but stay fixed. The output pair starts with the first local strip's profile and uses independent state. Only the PA owner runs the final stereo processing. Other boxes send zero in both Main slots. The test uses internal observation points and common clocks. It does not change the ISE design.

| Per layout | Mixed | All inputs |
| --- | ---: | ---: |
| Active input positions | 42 | 72 |
| Input sample, processed sample and gain comparisons | 49,248 | 49,248 |
| Original mixer rows checked, including startup | 57,456 | 57,456 |
| Processed FLEX sends within those rows | 13,680 | 0 |
| Stereo sums and processed pairs | 585 | 585 |
| Pairs with gain reduction | 576 | 573 |
| Serial DAC words decoded, including padding | 64,800 | 64,800 |
| Complete NETWORK audio and management intervals of 438 bytes | 468 | 468 |
| ADC and USB queue snapshots | 4,104 | 4,104 |

Frame numbers start at zero. The line becomes active on frame 5. The owner accepts the first aligned sum on frame 11. In every active interval with a complete sum, the sum is visible at core cycle 10 and the stereo result at cycle 210. The original mixer still peaks at 616 in parallel. A strip sample launched at frame `s` reaches the serial Main frame at `s + 8`, starting at frame 13. This is 166.67 / 83.33 / 41.67 µs at the three rates, excluding converter delay, analog paths, PHY and cable. A same-frame local processed FLEX send takes two frames from strip launch to serial output here. The six-frame difference needs alignment if the feeds are combined acoustically. The last two processed frames in each run have no subsequent serial observation.

The checker reconstructs the input stimulus, simulates all mono strips, sums all active sources with one rational rounding operation per side, models the stereo processor and decodes both DAC lanes on every unit. It checks USB and NETWORK returns, the original polarity transition and all transmitted Ethernet bytes after acquisition. The mixed layout deliberately returns playback slot 6 in the capture packet. A host must apply the return mask before admitting recorded tracks. Ten corrupted trace copies were rejected for the expected reasons. These test the checker. The separate two-way fixture above injects faults into RTL.

### USB during startup

The [T run](../../reports/audit/main-stage.json) started with active USB sources on all units and mute released. While a PC requested service from box 1, the idle timing leader on box 3 drove FLEX 8 on frame 7. With the PC on box 6, the leader drove frames 7 and 8. The serial output followed two frames later. That made nine unintended USB words across three rates. All-input layouts have no FLEX playback. The [original checker](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/7b3ffe8/fpga/experiments/main_pair/stage_check.py) records that behavior.

The [U run](../../reports/audit/main-stage-U.json) used the same audio stimulus. The leader now waits for [complete reports](../../docs/BETTY-LINK-PROTOCOL.md#gateway-grant) before using fallback USB. Only the serving box activated USB. It received the grant on frame 11, 6 or 12 for PC positions 1, 3 or 6 respectively. The checker required **zero unintended words** on every mixed-layout FLEX 8 from reset and checked the serial stream. All eighteen runs passed. This fixture preloads samples and has no physical enumeration. Hold returns inhibited during live owner changes and queue priming until the supervisor verifies the graph, owner and fresh audio.

Every converter reports two empty reads at startup. On each USB activation there is one empty outgoing transfer and one empty core read. Cumulative counters survive USB ownership changes. No further increment occurred in the 52 steady frames of any run. There was no overload in this fixture. The earlier stress test exercises clipping. Live scene changes to the group sum, output handoff during playback, loss and rejoin, real clock recovery and PHONES synchronization remain open. The fixed-owner stage latches a fault after a missing result once running. It cannot revoke samples already queued in hardware.

### Reproduce the stage test

Generate the [ordinary system vectors](../../README.md) first. From `fpga/` with Python, NumPy, SciPy, Verilator 5.020, Bash and a C++ compiler, run the following in a fresh build directory.

```sh
python3 experiments/main_pair/stage.py build/pa-stage
bash experiments/main_pair/stage.sh build/pa-stage
python3 experiments/main_pair/stage.py build/pa-stage build/pa-stage/result.json
```

Compare the generated JSON with [the U evidence](../../reports/audit/main-stage-U.json). The offline check repeats source generation and validates input and source hashes. The Verilator log records 79 width expansions, 18 truncations and 18 missing pins across the fixture and design. This is one simulation engine on the combined test. It supplies no combined area, routing or rated clock result.

## One Main pair with a fixed PA owner

**W experiment** · Each mixer contributes its processed inputs once. Only the unit assigned to the PA sends the final pair to its Main outputs. The PC can connect to a different unit.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Local mono strips<br/>and pan gains"] --> B["Local L/R sum"]
    C["LINK<br/>Remote L/R sums"] --> D["Aligned group sum"]
    B --> D
    D --> E["PA owner<br/>Stereo processing"]
    E --> F["Main L/R DAC slots"]
```

The [generator](pa_system.py) builds a disposable copy of revision W. It connects processed samples and LINK acceptance signals through internal Verilog ports. The external interface still has 36 ports. The [output selector](pa_wires.vh) keeps standalone Main and the local FLEX outputs. On a line, the selected pair replaces Main at the DAC queue. The original local mixer rows still run and feed the existing meters. Those meters cannot establish the level of the final group output. The standard ISE project still builds the original per-box Main path.

### Loading a fixed PA configuration

Use the existing 16-bit address and 32-bit data bus before the first sample tick. The [loader](pa_profile.v) accepts one ordered upload per reset. The values in this table apply only to the experiment.

| Address | Data |
| --- | --- |
| `0x0A00` | Bits 31–16 hold a nonzero scene ID. Bits 15–9 are zero. Bits 8–6 hold this unit's position, 5–3 the unit count from two to six and 2–0 the PA owner's position. Positions start at zero. |
| `0x0A01–0x0A0C` | Twelve left gains in input order. Store signed Q3.15 in the low 18 bits, with the high 14 bits clear. |
| `0x0A0D–0x0A18` | Twelve right gains in the same format. |
| `0x0C00–0x0E48` | 585 consecutive words for the stereo processor. The test copies one preset and gives the output its own state. |
| `0x0A19` | Digest of the preceding 610 data words. Start at `0x42545901`, rotate the 32-bit accumulator left by five for each word, then XOR that word. |
| `0x001A` read | Scene ID in bits 31–16, position, count and owner in 15–7. Bits 6 through 0 report permit, topology match, preset configured, stage fault, upload rejected, armed and upload started. |

The [upload fixture](pa_upload.vh) checks the status at each position. Rejected or late uploads require reset. The digest only checks the local data sequence. It cannot establish a common physical owner or authorize a live handover.

### Combined results and limits

The [W evidence](../../reports/audit/pa-system-W.json) compares both full layouts with the [earlier stage traces](../../reports/audit/main-stage-U.json). Verilator repeated nine rate and PC combinations with 42 inputs and another nine with 72. Both layouts matched their reference sample and queue records. The checker rejected ten damaged traces. Icarus independently repeated the 42-input case at 192 kHz with PC index 0 and matched 456 strip records and 1,034 PA records. Each simulator also exercised 90 permitted and 28 denied loader cases.

| Independent xc7 synthesis | [W](../../reports/audit/structure-W.json) | With fixed PA path | Added |
| --- | ---: | ---: | ---: |
| LUT | 97,902 | 108,965 | 11,063 |
| Flip-flops | 90,380 | 101,414 | 11,034 |
| DSP48 | 264 | 296 | 32 |
| RAMB18 | 16 | 17 | 1 |
| RAMB36 | 24 | 24 | 0 |

Yosys checked the combined hierarchy for structural errors and latches. The Verilator fixture emitted 83 width expansion, 20 truncation and 16 missing-pin warnings. These counts need review before integration. This experiment has no placement, route or timing result. Coordinated scene changes, loss and rejoin, live PA handover, synchronized PHONES and group output meters remain open.

### Reproduce the W experiment

Prepare the normal [system vectors](../../README.md#run-without-the-gui). From `fpga/`, use a fresh directory and the stage dependencies above, plus Icarus 12 and Yosys 0.33.

```sh
python3 experiments/main_pair/pa_system.py build/pa
bash experiments/main_pair/pa_run.sh build/pa
bash experiments/main_pair/pa_iv.sh build/pa
bash experiments/main_pair/pa_map.sh build/pa
bash experiments/main_pair/pa_profile.sh build/pa
python3 experiments/main_pair/pa_check.py build/pa build/pa/iv build/pa build/pa/result.json
```
