# Engineering audit checks

Run from `fpga` on the revision under test. The baseline is `a8a760f`. To reproduce the baseline, use an isolated checkout of that revision with this `audit` directory and `simulation/system/tb_interrupted.v` copied in. Keep distinct build directories for old and new designs. The system UCF covers internal periods only.

```sh
python3 scripts/prepare.py
bash scripts/verify_all.sh iverilog >build/auditBaseline.log
python3 audit/recheck.py reports/implementation/S028-regression.json build/auditBaseline.log build/rechecked.json
bash audit/structure.sh build/structure
```

The last command uses Verilator and Yosys. It compares the ISE and HDL manifests, counts the specialized hierarchy, runs structural checks and performs an independent hierarchical xc7 mapping. Older Verilator recognizes `mailbox` as a reserved name. Only the temporary lint copies rename that identifier. The Yosys passes use the actual project sources. Neither the cell counts nor lint warnings represent a routed implementation.

## Network and host timing

Run `python3 audit/network_study.py build/host-model.json` with Python 3.11 or newer, then `bash scripts/verify.sh iverilog jitter priority network duplex system linked`. Use the run directory printed by the script with `python3 audit/subset.py build/network.json build/iverilog.XXXXXX`. The host test binds to localhost and generates deterministic packet and clock scenarios. The same subset command can export `meters guard mono strip_live strip roles system linked` from one or more disjoint passing runs.

## Interrupted frame

```sh
grep '^rtl/' simulation/system.f >build/dut.f
iverilog -g2001 -Wall -s tb_interrupted -o build/race -f build/dut.f simulation/system/tb_interrupted.v
vvp build/race >build/race.log
cat build/race.log
grep -q '^PASS interrupted ' build/race.log && ! grep -q FAIL build/race.log
```

Expect the final check to fail on `a8a760f`. Verilog `$finish` alone does not set a nonzero process status. Inspect the test sentinel. See the [issue register](../docs/FPGA-ENGINEERING-AUDIT.md) for the observed failures.

## Six mixers and the audio comparison

Use a Linux shell, Python with NumPy, SciPy and Matplotlib, Icarus 12 and Verilator 5.020 with a C++ compiler. Replace the two example line directories with those printed by the scripts. Use the same revision for data generation and analysis.

```sh
python3 scripts/prepare.py
bash audit/line.sh verilator
bash audit/line.sh iverilog 7 8
python3 audit/line_report.py build/line.VERILATOR build/line.ICARUS build/full-line.json
python3 audit/numeric.py build/number1
bash audit/numeric.sh build/number1
python3 audit/analyze_numeric.py build/number1 build/quality
```

Check the [nine scenarios](../reports/audit/full-line.json) against [the testbench](full_line.v). PC positions are zero-based. The independent Icarus check covers scenario 7 only. The [quality report](../reports/audio_quality/README.md) separates the fixed-point oracle from the response calculations. Clock edges in the fixtures register the configuration writes and launch serial data before the sampling edge. This avoids dependence on delta-cycle ordering between simulators.

## Clock behavior and rate changes

```sh
bash audit/structure.sh build/rev_structure
bash audit/drift.sh build/drift2
python3 audit/clocks.py build/rev_structure build/drift2 build/clocks.json
python3 audit/restart.py build/restart.json
python3 audit/fifo_proof.py build/fifo_proof
```

The simulator comparison requires identical event traces. Unlock events in the first two models are findings. Only the third model requires sustained lock. A PASS sentinel means the experiment completed and its checks held. [Interpret the results](../docs/CLOCK-ARCHITECTURE.md#frequency-offset-experiment).

The [FIFO proof](fifo_proof.py) runs separately in Yosys. It exposes the original pointer, reset and memory signals after elaboration and applies `clk2fflogic`. The generated scripts and logs stay under the requested output folder. Compare `fifo.json` with the [recorded result](../reports/audit/fifo-proof.json). Expect two successful induction checks on the full 384-bit width and two deliberate counterexamples on a one-bit instance. The latter use `-falsify` and must reach the specified overflow and wrap states from reset. The runner checks the RTL hash against the integrated clock inventory.

## Storage and package inventory

Run `python3 audit/history_test.py build/history.json` from `fpga`. For the installed ISE 14.7 catalog, run the following on a machine with Python 3.10+ and read access to the indicated files. The exporter accepts either the data root or an isolated directory containing the four XML files named by the [inventory](../reports/audit/mig-catalog.json). It reports bank counts without assigning pins.

```sh
python3 audit/mig_inventory.py "$XILINX/coregen/ip/xilinx/other/com/xilinx/ip/mig_7series_v2_0/data" build/mig-catalog.json
```

## Placement, timing and area

Run `bash scripts/ise.sh system` in the licensed ISE terminal from a frozen revision. Before launching, save `sha256sum $(grep '^rtl/' simulation/system.f) constraints/ise/system.ucf scripts/ise.sh > build/system.sources`. Replace the directory in these commands with the corresponding build. Use a separate output location for each revision.

```sh
python3 audit/map_review.py build/system.XXXXXX build/system.sources . build/map.json
python3 audit/timing.py build/system.XXXXXX build/timing.json
python3 audit/costs.py reports/audit/baseline-structure.json reports/audit/guarded-structure.json build/costs.json
```

The timing reader also accepts the original `betty_strip` implementation directory. It requires completed routing and a TRCE report. If PAR returned a timing error after completing all routes, run `trce -v 10 -u 10 routed.ncd design.pcf -o timing.twr` in that directory and retain the failure in the review. Never substitute a synthesis estimate for placed timing.

### Restart after MAP

The timing revision used the [frozen launcher](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/8461e05/fpga/scripts/ise.sh). During an operator-requested stop, the first PAR process left a copy of the placed design called `routed.ncd`. It had the exact SHA-256 digest of `mapped.ncd`. The launcher proceeded to TRCE. We stopped that invocation and excluded the unfinished run. The current launcher saves digests before PAR and checks the routing completion line before invoking TRCE.

Both retries retain the original single-CPU MAP result and constraints. A fresh run of `ise_parallel.sh` also changes MAP parallelism. To repeat the single-CPU retry, source the Linux ISE 14.7 settings first and set `saved` to the absolute path of the preserved implementation directory. The steps below check the placement and constraints in both locations. They also preserve the reports needed for the timing review.

```bash
(
    set -eo pipefail
    (cd "${saved:?}" && sha256sum -c map.sha256)
    work=$(mktemp -d)
    echo "$work"
    cd "$work"
    cp "${saved:?}"/{mapped.ncd,design.pcf,map.sha256,design.syr,design.bld,mapped.mrp,map.log} .
    sha256sum -c map.sha256
    nice -n 6 par -w -ol high mapped.ncd routed.ncd design.pcf >par.log 2>&1
    test -s routed.ncd
    grep -Fq 'All signals are completely routed.' routed.par
    nice -n 6 trce -v 10 -u 10 -tsi interactions.tsi routed.ncd design.pcf -o timing.twr >trce.log 2>&1
    grep -q '^Analysis completed' timing.twr
)
```

The [interrupted four-CPU experiment](../../docs/progress/SESSION-LOG.md#s031a) used `par -mt 4 -w -ol high mapped.ncd routed.ncd design.pcf` in a separate directory. Record the actual PAR flags and distinguish host elapsed time from the virtual machine clock.

A completed analysis can contain negative slack. Use the timing reader above and retain failed constraints. For a historical MAP review pass the frozen source tree as the third argument of `map_review.py` so the launcher digest is also checked.

Run `python3 audit/launcher_test.py -v` under Linux or WSL to exercise the single and multiple CPU launchers in an isolated temporary directory. Stub commands simulate interruption, empty NCD, truncated timing, inconsistent error counts and thread limits. These tests verify shell behavior only. Set `ISE_PASS_DIR` to a completed, passing probe, DSP, foundations or strip directory to include the exporter test. This checks the original reports, then corrupts temporary copies to verify rejection of a missing footer and a contradictory error total.

## Equalizer range and updates

```sh
python3 audit/stability.py build/stability.json
python3 audit/edits.py build/edits
bash audit/edits.sh build/edits
python3 audit/edits.py build/edits build/edits.json
python3 -m unittest discover -s tests/regression
```

Read [the update test](../docs/MONO-INPUTS.md#live-edit-limits) before interpreting the outcome. It deliberately exercises an uncontrolled state transfer. It requires that the limiter activate in the abrupt case and stay idle in the two controlled cases.

## Full load and latency

```sh
python3 scripts/prepare.py
bash audit/soak.sh
python3 audit/lanes.py build/lanes
bash audit/lanes.sh build/lanes
bash audit/impulse.sh build/impulse
python3 audit/latency.py build/lanes build/impulse build/latency.json
```

The extended run prints a unique directory containing its report. The [isolation test](lanes.v) checks all gains and routing results. The [impulse test](impulse.v) compares slot offsets on ideal serial controllers. [Delay interpretation](../../docs/architecture/LATENCY-BUDGET.md#serial-impulse-and-mixer-scheduling) separates observations from estimates.

### LINK delay sweep

Use checkout `7b3ffe8` for the historical before/after commands below and for the timing revision T commands, including the original transport exporter. For current sources see [USB acquisition on U](#usb-acquisition-on-u).

From `fpga/`, use the same harness with the original and revised RTL. Put each result under a different path. For the published comparison the original checkout was `08768f2`. Copy only `audit/flight.sh` and `audit/flight.v` into that checkout before running the first command there. The middle command uses the revised checkout. Adjust paths to the first tree for the final command.

```bash
bash audit/flight.sh build/flight0 +audio=22 +grant=67
bash audit/flight.sh build/flight1 +audio=134 +grant=147
python3 audit/flight_report.py /path/to/original/fpga /path/to/original/fpga/build/flight0 build/flight1 build/flight.json
```

### Checking local channel order

From `fpga/` after [vector preparation](../README.md#run-without-the-gui), run `bash audit/local_duplex.sh` with Icarus and Verilator. Both run the [same ten local audio cases](../docs/FPGA-INTERFACES.md#local-usb-admission). The script compares results, checks the source hashes and writes `evidence.txt` in the printed directory. Compare the [U result](../reports/audit/local-duplex-U.txt) with the [V result](../reports/audit/local-duplex-V.txt).

To repeat the negative controls, replace only the `rtl/top/betty_system.v` entry of the generated `files.f` with a scratch copy. Repeat the Icarus compile and simulation from the script for each independent substitution. Leave the implementation files unchanged.

| Original expression | Substitute in scratch copy | Expected first failure |
| --- | --- | --- |
| `tx({96'd0,raw})` | `tx({120'd0,raw[263:0]})` | Capture slot 11, frame 10 |
| `bypass,inputs,raw,usb[287:0]` | `bypass,inputs,raw,{usb[263:240],usb[287:264],usb[239:0]}` | Mixer slot 10, tick 10 |

### Interrupting live USB audio

Run from `fpga/` after [vector preparation](../README.md#run-without-the-gui), with Icarus, Verilator, a C++ toolchain and Python 3.11 or newer. Use a new output directory for each simulation.

```sh
bash audit/usb_resume.sh build/usb-resume
python3 audit/usb_resume.py build/usb-resume build/usb-resume-rechecked.json
cmp build/usb-resume-rechecked.json reports/audit/usb-resume-V.json
```

Both simulators run the same whole-box RTL. The script compares the raw traces before the decoder checks each wire and fourteen deliberately damaged traces on V. The report includes tool versions, source hashes and trace digests. For an exact comparison use the recorded versions and inputs. Inspect each engine's `compile.log` for warnings, including unconnected status outputs and width conversions. See [how to interpret the reconnect frames](../docs/FPGA-INTERFACES.md#losing-usb-during-a-live-mix). This test ends at the TDM pins.

### Rechecking the recording boundary

Start from `fpga/` with the prerequisites and generated vectors above. Run the two-engine reconnect test above in the V checkout. Use a separate checkout of [9ed1daf](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/9ed1daf/fpga) for the same command on U. Supply the old checkout's complete output folder as `USB_U`. Each `build/` output directory below must be new.

```sh
python3 audit/capture_delta.py "$USB_U" build/usb-resume build/capture-delta-V.json
python3 audit/capture_proof.py build/proof-V build/capture-proof-V.json
bash audit/usb_fresh.sh build/fresh-V
python3 audit/usb_fresh.py build/fresh-V build/rechecked-fresh-V.json
cmp build/rechecked-fresh-V.json reports/audit/usb-fresh-V.json
bash audit/usb_handoff.sh build/handoff-V
python3 audit/usb_handoff.py build/handoff-V build/usb-handoff-V.json
```

The proof uses Yosys SAT. [The phase test](usb_fresh.v) checks recording identity, order and padding on the actual TDM pins. The [reader](usb_fresh.py) derives the first live sample from the last complete sample and the length of the uninterrupted run. It compares all 62 common cases and rejects mutations of tag, run length, slot count or depth. As a negative control, compile this V testbench using the U RTL list and Icarus. The original design fails the first trial with a frame that was already underway at attachment. See [what each test covers](../docs/FPGA-INTERFACES.md#recording-after-a-new-grant).

### Recording during monitor mixing

With Python 3, NumPy, Icarus and Verilator on Linux, run from `fpga/` with an unused output directory. Use the U RTL for the [published comparison](../reports/audit/live-recording-U.json). The source hashes are in the report. The one-box test creates its own settings.

```sh
bash audit/live_recording.sh build/show
python3 audit/live_recording.py review build/show
cmp build/show/report.json reports/audit/live-recording-U.json
```

The [testbench](live_recording.v) runs simultaneous USB capture, NETWORK transmission and six separate analog output slots. The [checker](live_recording.py) compares complete simulator traces, derives the processed signal with the fixed-point Python strip and rebuilds all 48 Ethernet frames, including checksums. It requires rejection of a wet sample on either recording path and a nonzero muted Main sample. Two additional runs start without host service or drop both hosts on tick 12. Every DAC slot must agree with the connected run. Twelve negative checks flip a payload bit on each of the six active outputs in both scenarios. The connected trace digest also matches the [original recording experiment](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/46e375c/fpga/reports/audit/live-recording-U.json). See [recording during a show](../docs/FPGA-INTERFACES.md#recording-dry-tracks-during-a-live-mix) for the patch and exclusions.

### One DAW return in two AUXes

From `fpga/` with Python 3.11 or later, NumPy, SciPy, Bash, Verilator 5.020, a C++ toolchain and Icarus 12, use a new output path. Set `PYTHON` if the interpreter is outside the search path. Use the U design for the [published result](../reports/audit/daw-sends-U.json).

```sh
bash audit/daw_sends.sh build/daw
python3 audit/daw_sends.py review build/daw
cmp build/daw/report.json reports/audit/daw-sends-U.json
```

The [fixture](daw_sends.v) loads the two scenes generated by the [checker](daw_sends.py). The checker calculates the expected AUX contributions separately, using signed 24-bit samples, quantized gains, the fixed-point vocal strip and an explicit sixteen-step fade. It verifies USB and DAC frames from each engine, compares traces, then rejects 144 single-bit changes at selected slots and times. See the [patch and timeline](../docs/FPGA-INTERFACES.md#one-daw-return-in-two-monitor-mixes).

### USB and NETWORK traffic

Use `python3 audit/usb.py build/usb.json` for the [High-Speed microframe budget](../docs/FPGA-INTERFACES.md#local-usb-admission). Compare it with the external queue experiment in [Phase 4](../docs/PHASE-4-RESULTS.md).

Run `bash audit/receiver.sh` from `fpga/` to generate the 277 in-memory receiver cases and an Icarus result with input digests. No network access or physical hardware is involved. The [interpretation](../docs/FPGA-INTERFACES.md#control-isolation-and-receive-limits) lists the checks and open boundaries.

### Complete single-simulator check

Generate the [required vectors](../README.md) first. From the FPGA directory, the following records all RTL and bench files before the run. The exporter checks those same files again, reads both log sets and rejects a missing case. The [Q report](../reports/audit/regression-Q.json) used `abb5b5b` RTL. An independent rerun on the same revision supersedes the earlier six-device evidence for that schedule in [full-line-Q](../reports/audit/full-line-Q.json).

```bash
sha256sum $(find rtl simulation -type f | sort) >build/revQ.sources
bash scripts/verify_all.sh iverilog >build/revQ.log 2>&1
python3 audit/solo.py iverilog build/revQ.log build/revQ.sources build/regression-Q.json
```

### Failed timing and coverage

Keep the failed exit code of `bash scripts/ise.sh system`. For a fully routed study with a completed TRCE report, `python3 audit/timing.py build/system.XXXXXX build/timing.json` exports constraint and error details including sampled unconstrained holds. For the original design, use `a8a760f` for the implementation and the updated reader for analysis. The reader accepts a failed constraint for diagnosis. The passing evidence exporter still rejects it.

Check the [timing reader](timing.py) with `python3 -m unittest discover -s tests/regression -p test_timing_consistency.py`. The tests use small synthetic fragments and never touch the active routing directory. The reader compares the reported part, design, paired PAR rows, TRCE group counts and summary. Keep the original MAP and routing input hashes as separate provenance checks. Identical part names and clock targets alone cannot establish that two files came from the same run.

### Capacity and the timing-focused revision

The [failed-route budget](../reports/audit/baseline-limits.json) joins only matching pre-audit source, regression and MAP evidence. It cannot return a qualified result. The earlier [passing budget exporter](../scripts/system_budget.py) still requires a clean route. From `fpga/` run the following commands. Generate the Q structure report in a separate checkout at `abb5b5b` with `bash audit/structure.sh build/Q`. For the published comparison the archived Q file is already available.

```bash
python3 audit/limits.py reports/audit/baseline-map.json reports/audit/baseline-timing.json reports/implementation/S028-regression.json build/baseline-limits.json
bash audit/prefetch.sh build/prefI iverilog
bash audit/prefetch.sh build/prefT verilator
bash audit/flight.sh build/flightT +audio=134 +grant=147
bash audit/structure.sh build/T build/structure-T.json
python3 audit/changes.py reports/audit/structure-Q.json build/structure-T.json build/prefI build/prefT build/flightT build/changes-T.json
```

Repeat the full Icarus suite and the six-device pair for each change. The T results are [regression](../reports/audit/regression-T.json) and [full line](../reports/audit/full-line-T.json). The [extra word checks](prefetch.v) use absolute sample numbers to avoid reimplementing the delay queue as their oracle.

### Directional bandwidth and deadline verification

Reuse the timing revision `build/flightT` above. The exporter checks the measured delays, RTL hashes and log before evaluating both directions of every segment. Run `python3 audit/transport.py build/flightT build/transport.json` and `python3 -m unittest discover -s tests/regression` from `fpga/`. The [result](../reports/audit/transport.json) excludes unmeasured physical delays.

### USB acquisition on U

Start in `fpga/` in a checkout with revision `8461e05` in its history. Keep the original ISE work directory separate. Require the published [T inventory](../docs/FPGA-VALIDATION-REPORT.md#engineering-dashboard) to match its own archived sources.

```bash
set -eo pipefail
python3 scripts/prepare.py
sha256sum $(find rtl simulation -type f \( -name '*.v' -o -name '*.f' \)|sort) scripts/{verify_all,verify,sim}.sh build/vectors/* >build/run-U.sources
bash scripts/verify_all.sh iverilog >build/run-U.log 2>&1 || { tail -10 build/run-U.log; exit 1; }
sha256sum -c --quiet build/run-U.sources
python3 audit/solo.py iverilog build/run-U.log build/run-U.sources build/regression-U.json --simulation-inputs
bash audit/structure.sh build/structure-U build/structure-U.json
cmp build/structure-U.json reports/audit/structure-U.json
bash audit/idle_scan.sh | tee build/idle-U.log
idle=$(head -1 build/idle-U.log | cut -d' ' -f4-)
vvp "$idle/bench" >"$idle/full.log"
grep -Fx 'PASS idle_scan claims=90 idle=20 faults=280 restores=560 frames=21140 slowest=10' "$idle/full.log"
sha256sum -c --quiet "$idle/sources"
bash audit/line.sh iverilog 7 8 | tee build/line-iv.log
bash audit/line.sh verilator | tee build/line-vl.log
python3 audit/line_report.py "$(head -1 build/line-vl.log | cut -d' ' -f4-)" "$(head -1 build/line-iv.log | cut -d' ' -f4-)" build/full-line-U.json
bash audit/flight.sh build/flight-U +split +audio=134 +grant=147
python3 audit/transport.py build/flight-U build/transport-U.json
```

[Ownership test](idle_scan.v) · [Result](../reports/audit/idle-scan-U.txt). The negative control substitutes T’s gateway. With all six units present, leader 3 and PC 6, T incorrectly enables leader USB on round zero. Verilator and the additional full Icarus run each checked 21,140 frames. U must pass 90 single-PC and 20 no-PC cases on lines of two through six boxes. Each leader and link also sees suppression or a corrupted CRC on the report traveling toward the leader, with a PC beyond the break or no PC. Each fault is applied at startup and again under load. Check one-hot ownership on every falling edge and bounded recovery after restoration. This bench assumes trusted topology and synchronized clocks. The line test exercises six full tops. Repeat the [separate stage trial](../experiments/main_pair/README.md#reproduce-the-stage-test) to check serial FLEX output from startup.

The original equal-delay check failed its grant expectation on U. At 135 added cycles a late audio byte enters the grant window and invalidates the round even when a valid grant follows. The [two sweeps](../reports/audit/transport-U.json) measure a shared limit of **134 cycles** (1,072 ns at the proposed 125 MHz) and an independent grant limit of **147 cycles** with audio held at 134. Each value is tested in both directions at three rates on two ideal byte interfaces. The slower grant allowance requires audio to arrive on time. No physical link has been measured.

### Review and hardware gate

Run `python3 audit/review.py` from `fpga/`. It checks the [topic index](../docs/FPGA-ENGINEERING-AUDIT.md#review-index), [decision gates](../docs/FPGA-DEVELOPMENT-ROADMAP.md#hardware-selection-gate), local references and agreement between finding IDs, effort, severity and status in the register and tracker. It checks consistency only. Decisions about implementation or qualification require the linked tests and measurements.

### Comparing the independent simulator runs

Use the exact checkout in [Phase 7](../docs/PHASE-7-RESULTS.md#scope-by-revision). For [checkpoint I](../reports/implementation/S028I-regression.json) use [961d8b9](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/961d8b9/fpga). The [full report reader](../scripts/full_report.py) hashes all source files in its own checkout including tests, scripts and models. Later changes to any of these files can change the manifest without changing the design. Generate vectors once and present identical copies to both simulators.

```bash
python3 scripts/prepare.py
bash scripts/verify_all.sh iverilog >build/all-iverilog.log
bash scripts/verify_all.sh isim >build/all-isim.log
python3 scripts/full_report.py build/all-isim.log build/all-iverilog.log build/paired.json
```

Use an ISE 14.7 environment for the ISim step. If using separate hosts, keep the four run directories named in the logs under the same frozen checkout's `build/` directory when comparing. Transfer status files, individual log files and vector copies unchanged. Do not pool output from different RTL revisions. The report compares PASS records, saved traces and bench vector hashes. It contains no implementation timing or hardware measurements.

### Timing revision T

The [paired timing-revision report](../reports/implementation/S028T-regression.json) has 155 source entries. Its Verilog, file lists, scripts and vector builders match [8461e05](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/8461e05/fpga). The frozen folder also includes the **offline** [scene checker](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/4201bbf/fpga/reference_models/control.py) and [its Python unit test](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/blob/4201bbf/fpga/tests/regression/test_control.py) at 4201bbf, before the crossfade changes. These two files contribute to the archive identity. Neither file drives an HDL bench. Use the current checkout to test the current controller policy.

From `fpga/` in a full Git clone, run the [identity checker](checkpoint.py). This compares raw blobs independent of worktree line endings. For T it also checks every Verilog file, file list, PASS record, bench vector hash and saved trace against the separately exported Icarus run.

```bash
python3 audit/checkpoint.py I reports/implementation/S028I-regression.json
python3 audit/checkpoint.py T reports/implementation/S028T-regression.json
```

For an exact T rerun, create a new scratch directory from the repository root on Linux. This exports the recorded versions into a fresh tree and leaves the active checkout alone.

```bash
scratch=$(mktemp -d)
git archive 8461e05 fpga | tar -x -C "$scratch"
git archive 4201bbf fpga/reference_models/control.py fpga/tests/regression/test_control.py | tar -x -C "$scratch"
cd "$scratch/fpga"
```

Use the paired simulator commands above in that scratch tree. Check the resulting `build/paired.json` using the current checkout's script from `fpga/`. An altered `betty_system.v` digest in a disposable report was rejected by this check.

### All timing leaders and PC positions

Use a fresh folder with Verilator 5.020, a C++ toolchain and Python. From `fpga/` run the following steps.

```bash
python3 scripts/prepare.py
bash audit/roster.sh build/roster
python3 audit/roster_negative.py build/roster
python3 audit/roster.py build/roster build/roster-summary.json
```

The [shell runner](roster.sh) builds a Verilog-2001 fixture derived from [the six-box bench](full_line.v). It checks all active sizes, preserves the wire and simulation logs, and runs the packet comparison. The final command independently rereads all five folders. Keep the generated fixture and stimuli alongside the logs. For the [original matrix](../reports/audit/roster-T.json), use [the original T matrix checkout](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/fb7a34a/fpga). Raw log hashes in that report include the path printed by Verilator.

The [U full-system results](../reports/audit/roster-U.json) record acquisition histograms and normalized observation hashes for all 270 cases. The [negative control](roster_negative.py) also requires five matching capture digests against T. Compare the summary with the report from the same checkout. The source manifest binds the RTL version.

The updated generator also observes grant and USB enable at every core cycle of the 76 sample intervals after configuration. With zero-based positions L for leader and P for PC on U units, expect both permissions first in sample 6 for P = L. Otherwise the expected sample is `6 + max(L, U - 1 - L) + abs(P - L)`. This fixture applies the roster at sample 5. One report travels each branch before a remote grant propagates back to the PC. The test checks the FLEX 8 mixer word once per sample on each box that has the socket assigned as an output. No other box may play that return. The recording controller pins have a [separate test](#interrupting-live-usb-audio).

The updated reader hashes only the case, acquisition and success lines. The negative control compares settled packet hashes with T. For each size it edits a copy of the log to inject an early grant, early USB, one short run and one absent observation. It also requires rejection of a six-box packet whose checksums were recomputed after exchanging channels.

### Standalone capture and controller feedback

From `fpga/` in a full clone, use Python 3.11 or later, Icarus Verilog and Bash. The earlier checker is verified against its known Git blob content before it is imported. The shell fixture adds a saved logical block and byte recording to the original integrated test without changing the RTL. Use a fresh output path.

```bash
python3 scripts/prepare.py
git show dff75cf:fpga/reference_models/control.py > build/control-before-B29.py
bash audit/standalone.sh build/standalone
python3 audit/standalone.py build/standalone build/control-before-B29.py build/standalone.json
python3 -m unittest discover -s tests/regression
```

The [reader](standalone.py) checks the test inputs, normal system completion, per-tick packet length and 366 audio frame bytes. The 72 bytes of interleaved management traffic contribute to the length. Their content is outside this comparison. The policy check separately declares one input and compares closed and open paths for standalone NETWORK, grouped NETWORK and standalone USB. See the [slot example](../docs/AUDIO-FABRIC.md#capture-paths-after-leaving-a-chain).

### External route admission

From `fpga/` with a full clone and Python 3.11+, export the old file in Bash to preserve the exact bytes. The [comparison](route_endpoints.py) checks its SHA-256 before importing it. It exercises both a static load and a fade for each position and verifies the exact processed-input and DAW weights in the AUX row.

```bash
mkdir -p build
git show 42270d9:fpga/reference_models/control.py > build/control-before-B36.py
python3 audit/route_endpoints.py build/control-before-B36.py build/route-endpoints.json
cmp reports/audit/route-endpoints.json build/route-endpoints.json
python3 -m unittest discover -s tests/regression
```

See the [address rules](../docs/AUDIO-FABRIC.md#declaring-external-connections) and [results](../reports/audit/route-endpoints.json). Older scene and transport reports keep the compiler digest from their own run. After B36, [Verilator](../reports/audit/scene-commit-B36.json) and [Icarus](../reports/audit/scene-commit-iverilog-B36.json) replayed the partial delivery procedure below. Both produced the same command stream, 384 matching register snapshots and the same 64 supervisor decisions as the [earlier run](../reports/audit/scene-commit.json). Only mask 63 delivered the commit to all six units. The reference supervisor requested inhibition for the other 63 masks. Both readers rejected all seven corrupted or incomplete log cases. The physical mute action remains untested. The test exercises a separate six-mixer fixture with local signals. It does not simulate an external DAW.

### Partial scene delivery

Start from `fpga/` with the current checkout, Python 3.11+, the vector dependencies, Verilator 5.020 with a C++ toolchain, and Icarus Verilog 12.0. Use two new folders. The four-state run exercises six mixer instances over 64 separate resets and can take much longer than the compiled simulation.

```bash
python3 scripts/prepare.py
python3 -m unittest discover -s tests/regression
bash audit/scene_commit.sh build/banks
bash audit/scene_iverilog.sh build/banks build/banksiv
python3 audit/scene_commit.py build/banks build/banks-summary.json
python3 audit/scene_commit.py build/banksiv build/banksiv-summary.json
python3 audit/scene_negative.py build/banks
python3 audit/scene_negative.py build/banksiv
```

The [first run](scene_commit.sh) emits a command stream and records the RTL, fixture, configuration and controller source hashes. The [second](scene_iverilog.sh) checks that manifest before compilation and after comparing the 384 register snapshots byte for byte. The reader also requires one record for each unit in order, the expected generation, sample stamp, flags and no deadline misses. The [controller example](../reference_models/scene_session.py) requires an external inhibit on unconfirmed activation. See [what partial delivery did to the audio](../docs/AUDIO-FABRIC.md#coordinated-scene-changes).

### Scene authority and strip readiness

The [controller comparison](../reports/audit/scene-authority-B37.json) exercises the same nine [regression tests](../tests/regression/test_scene_authority.py) with both versions of the supervisor. The [mixer test](../reports/audit/scene-ready-B37.json) uses exactly the same command words for both models and reads each simulated status after the fade. It also checks Main L, Main R and the partial count independently. See [what the status bits establish](../docs/AUDIO-FABRIC.md#verifying-a-processed-route).

Run from `fpga/` with a full Git checkout including commit `5fafad5`, Python 3.10 or later, Icarus, Verilator and the usual build dependencies. The runner checks the digest of the previous controller before loading it. Choose a fresh output directory.

```sh
python3 scripts/prepare.py
python3 -m unittest discover -s tests/regression
bash audit/scene_ready.sh build/ready
python3 audit/scene_ready.py build/ready build/rechecked.json
cmp build/rechecked.json build/ready/report.json
python3 audit/scene_authority.py build/ready build/authority.json
```

The [Verilator delivery run](../reports/audit/scene-commit-B37.json) and [independent Icarus run](../reports/audit/scene-commit-iverilog-B37.json) used the partial delivery commands above and matched all 384 snapshots. Its command and log digests and 64 supervisor decisions are unchanged from [B36](../reports/audit/scene-commit-B36.json). These six mixers use raw sources. They exercise release losses separately from the one-mixer preset test. The [DAW return sent to two AUX mixes](../reports/audit/daw-sends-B37.json) also matched the W trace at both tested rates. Only the controller digest changed from [W](../reports/audit/daw-sends-W.json).

## Feedback during a live change

Start in the FPGA directory. Use a fresh output directory for the two-mixer test. Python 3.10 or newer, Icarus and Verilator with timing support are required.

```sh
mkdir -p build
python3 audit/scene_rings.py build/rings.json
bash audit/scene_loop.sh build/loop
python3 audit/scene_loop.py build/loop build/loop-rechecked.json
cmp build/loop/report.json build/loop-rechecked.json
```

The [ring sweep](../reports/audit/scene-rings.json) uses one on/off send on each of two to six mixers. The independent check selects the old or new switch on each unit for every delivery subset. It compares each transition with the reference supervisor's decision. It does not simulate audio.

The [digital return test](../reports/audit/scene-loop-W.json) runs two W mixers for four wiring choices and four commit masks. Bit 0 means A (block 0) and bit 1 means B (block 5). A wiring bit enables that mixer's incoming return. A commit bit delivers its final write. Each mixer receives its shadow table before either commit. The bench issues one register write per cycle on a shared bus. A preliminary parallel stimulus gave inconsistent startup results between simulators and is excluded. No change to mixer RTL was needed for the shared bus test.

The checker reconstructs the commands, checks each generation and counter through the bench and compares [the simulated audio](../docs/AUDIO-FABRIC.md#two-mixers-feeding-each-other) with an independent 24-bit recurrence. It rejects reordered or missing data, a changed sample and a changed clip counter. A closed return is forced only inside the testbench. This test uses neither physical outputs nor an actual controller.

### Completed timing review for T

The single-CPU retry finished routing with the verified MAP and PCF. Keep the PAR, TWR and interaction report even when the target fails. Use the ISE settings in the original VM. Run the bounded report from the route directory, then export the complete failing endpoint XML using the same route and constraints.

```bash
trce -v 10 -u 10 -tsi interactions.tsi routed.ncd design.pcf -o timing.twr
trce -e 1 -n 120000 -nodatasheet routed.ncd design.pcf -o failures.twr
gzip -k failures.twx
```

From the FPGA directory, point the readers at the archived reports.

```bash
python3 audit/timing.py build/system.07par1 build/timing-T.json
python3 audit/endpoints.py build/system.07par1/failures.twx.gz build/timing-T.json build/route-endpoints-T.json
```

The XML reader requires complete endpoint counts for each PERIOD and agreement on the setup and hold minima with the bounded report. It sums setup slack at the reported picosecond precision and records the 15 distinct core hold paths separately. The uncompressed XML digest is recorded in the endpoint report. Unconstrained paths come from the bounded TWR.

### Independent resource and connectivity checks on X

Use the X sources with the matching evidence readers. Repeat the [complete simulation procedure](#usb-acquisition-on-u) through the single-engine report with X in the output filenames. Compare against [regression X](../reports/audit/regression-X.json). Run `python3 scripts/board_view.py --check` after updating the connectivity report. Generate the structural and generic-cell inventories before checking port connectivity and warnings. The reports depend on exact source hashes. See the [cost comparison](../docs/FPGA-RESOURCE-BUDGET.md#usb-flex-and-network-changes-after-t).

```bash
bash audit/structure.sh build/structure-X build/structure-X.json
cmp build/structure-X.json reports/audit/structure-X.json
bash audit/portable.sh build/portable-X
python3 audit/portable.py build/portable-X build/portability-X.json
cmp build/portability-X.json reports/audit/portability-X.json
bash audit/port_map.sh build/ports-X
python3 audit/port_map.py build/ports-X build/port-map-X.json
python3 audit/quality.py build/structure-X build/quality-X.json
```

### NETWORK service interruptions on X

From the FPGA directory in a full checkout, run the following with a new output directory for each command. The comparison uses Git to read the six W sources at `06087d4`. It compiles the same [bench](network_grant.v) against W and the working sources without changing the checkout. The comparison uses Icarus and Verilator by default. Use `--verilator-only` to reproduce just that engine.

```bash
bash audit/network_grant.sh build/grants
python3 audit/network_grant_proof.py build/grant-proof build/grant-proof.json
bash audit/receiver.sh
bash scripts/verify.sh iverilog network duplex priority jitter
```

The [comparison](../reports/audit/network-grant-X.json) matches both engines and covers all three BP1 rate codes, two interruption patterns and a continuous grant. The independent packet generator supplies distinct samples. The bench checks every output word, a retained management message and queue status. The reader requires the exact position, outcome, high-water mark, loss count, drop count and arrival timestamp on both packets of every trial. It exercises six altered traces. [Read the boundary conditions](../docs/FPGA-INTERFACES.md#network-playback-during-a-handoff).

The [proof](../reports/audit/network-grant-proof-X.json) instruments the PCM72 receiver with an observation port. A separate history of consecutive permitted bytes and three final checks tracks qualification. Yosys verifies the invariant after reset and through a single arbitrary next step. Replacing the qualification with unconditional acceptance breaks that step. This negative check tests the invariant. The actual W failure is reproduced separately by simulation. The [parser regression](../reports/audit/receiver-X.txt) holds permission high while testing malformed audio, queue contention and management traffic.

### LINK map numbering on Y

In the FPGA directory, use the unmodified Y sources and a checkout containing X. The [runner](map_limit.py) extracts the previous lease using Git and runs the same [command sequence](map_limit.v) on each implementation. Every legal number is reached from reset by staging, arming and applying a future change. The test never forces an internal generation. It then tries zero, checks status, renews the epoch, tests a stale command, installs the first generation and withdraws topology stability.

```bash
python3 audit/map_limit.py build/map-limit build/map-limit-Y.json
bash scripts/verify.sh iverilog lease group linked
```

The [report](../reports/audit/map-limit-Y.json) also contains a Yosys induction check. A pending change cannot increment 65,535, a staged or active map requires a nonzero lease and an application event must leave a nonzero active number with no pending change. Both revisions pass the reset check. X fails the inductive step. The simulation establishes actual reachability of both failures. See [restart and numbering](../docs/BETTY-LINK-PROTOCOL.md#renewing-a-map-at-the-generation-limit).

## Revision AE controls and parallel interface

Read [the final phase result](../reports/audit/vivado-AE-peer.json) with [the CDC assessment](../constraints/vivado/README.md#clock-crossing-assessment). From `fpga/` run the following in sequence. The equivalence test needs the saved AD RTL. It checks the AD source hash before comparing the two strip configurations.

```bash
python3 audit/prototype.py build/vivado/aereg4/peer2500/io.rpt
bash audit/input_guard.sh
bash audit/strip_equivalence.sh build/vivado/adreg4/inputs
python3 audit/fifo_proof.py build/fifo-ae
grep '^rtl/' simulation/system.f >build/prototype.f
iverilog -g2001 -s tb_prototype_bus -o build/prototype-test -f build/prototype.f projects/vivado/betty_prototype.v audit/prototype_bus.v
vvp build/prototype-test
python3 audit/peer.py build/vivado/aereg4/peer2500 build/checked.json
```

The input guard checked 12 sockets and 3,072 flag combinations. The integrated check injected a known converter frame inside the mixer to verify the FLEX 09 hold and role change. The wrapper compared 98 parallel inputs and 76 outputs over 2,500 cycles. These are digital simulations. The six-unit tests exercise the internal link model. The delayed parallel management handshake, cable and physical PHYs require separate integration.

## Revision AB stream checks

The integrated system streams 72 samples one word per clock through LINK, network storage and mixer alignment. The parallel interfaces remain available for comparison. The [regression](../reports/audit/regression-AB.json) and [six-board traces](../reports/audit/full-line-AB.json) match AA with 11 changed RTL digests. These tests sample behavior and do not prove equivalence for every input.

From `fpga/`, run `bash audit/stream.sh` with Icarus, Verilator and Python. The LINK comparison checked 24,192 slots and 109,200 bytes over 336 frames. Queue tests checked 36,864 slots over 512 frames including full occupancy. The network test checked 371 interruption positions in two modes at three rates. All 2,226 interrupted packets stayed silent and all 2,229 clean follow-ups played. Run `yosys -s audit/ownership.ys` for the integrated grant checks. See the [timing report](../projects/vivado/README.md#revision-ab-routed-result).

## LINK and Ethernet on AA

AA stores three bytes per LINK sample and handles the fourth padding byte on the wire. Each accepted frame completely replaces the receive shift register. The gateway wrapper applies clear to the public grant. While clear is active the forwarding paths suppress writes and launch. The [six assertions](ownership.ys) check reset, grant, injection and control timing. Ethernet sends the UDP checksum scan into alternate RAM banks. Only taking a complete packet transfers bank ownership.

The [34 benches](../reports/audit/regression-AA.json) and [six-board checks](../reports/audit/full-line-AA.json) match Z except for seven RTL digests. Repeat the commands below using AA output names and the AA evidence. With Z's frozen input directory available, run `bash audit/tx_overlap.sh build/vivado/z4/inputs` to compare both transmitters through overlapping traffic, aborted capture and service changes. This comparison matched 6,937 bytes at 12 channels and 8,072 at 72 channels. The test checks the reference hashes before compiling. See the [routed result](../projects/vivado/README.md#revision-aa-routed-result).

## LINK controls on Z

From `fpga/` with prepared vectors, use a new build subdirectory. The [proof](ownership.ys) checks the grant comparison while ready, the scan invariant, the active generation reset and the LINK window. Yosys 0.33 passed reset and induction at length one. These properties cover the changed decisions only.

```bash
set -euo pipefail
out=$(mktemp -d build/check-Z.XXXXXX)
yosys -Q -s audit/ownership.ys >"$out/ownership.log"
sha256sum $(find rtl simulation -type f \( -name '*.v' -o -name '*.f' \) | sort) scripts/{verify_all,verify,sim}.sh build/vectors/* >"$out/sources"
bash scripts/verify_all.sh iverilog >"$out/sim.log" 2>&1
python3 audit/solo.py iverilog "$out/sim.log" "$out/sources" "$out/regression-Z.json" --simulation-inputs
bash audit/line.sh verilator | tee "$out/v.log"
bash audit/line.sh iverilog 7 8 | tee "$out/i.log"
python3 audit/line_report.py "$(awk 'NR==1 {print $4}' "$out/v.log")" "$(awk 'NR==1 {print $4}' "$out/i.log")" "$out/full-line-Z.json"
bash audit/structure.sh "$out/structure" "$out/structure-Z.json"
bash audit/portable.sh "$out/portable"
python3 audit/portable.py "$out/portable" "$out/portability-Z.json"
bash audit/port_map.sh "$out/ports"
python3 audit/port_map.py "$out/ports" "$out/port-map-Z.json"
python3 audit/quality.py "$out/structure" "$out/quality-Z.json"
for file in "$out"/*-Z.json; do cmp "$file" "reports/audit/${file##*/}"; done
python3 scripts/board_view.py --check
python3 -m unittest discover -s tests/regression
```

The [regression](../reports/audit/regression-Z.json) and [six-system results](../reports/audit/full-line-Z.json) match Y except for three management RTL hashes. The [port map](../reports/audit/port-map-Z.json) and [generic cell checks](../reports/audit/portability-Z.json) also match under that comparison. The [structural inventory](../reports/audit/structure-Z.json) retains 206 instances and the [lint audit](../reports/audit/quality-Z.json) records 127 warnings. See the [Vivado comparison](../projects/vivado/README.md#revision-z-placement) for physical estimates.

## Architecture review on Y

The [review](../docs/FPGA-ARCHITECTURE-REVIEW.md) compares two historical routes with a fresh simulation of `0175849`. Use a clean snapshot of that commit for the following functional checks. From its `fpga` folder, run the existing commands below. Use the two actual directories printed by `line.sh` in the final command.

```sh
python3 scripts/prepare.py
bash scripts/verify_all.sh iverilog >build/y.log
python3 audit/recheck.py reports/audit/regression-Y.json build/y.log build/recheck-Y.json
bash audit/boot_profile.sh
bash audit/drift.sh build/drift
bash audit/line.sh verilator
bash audit/line.sh iverilog 7 8
python3 audit/line_report.py build/line.VERILATOR build/line.ICARUS build/full-line-Y.json
```

The [recheck](../reports/audit/regression-recheck-Y.json) matches all 131 named input hashes and compares result records, vector hashes and traces. The [line comparison](../reports/audit/full-line-Y.json) covers nine runs and an independent repeat of case 7. The two boot logs each reported 24,576 saved masks. `audit.clocks.trials(Path("build/drift"))` matched the `experiments` field in [clocks.json](../reports/audit/clocks.json) exactly. Only the drift fixture and its controller were rechecked against that report. This review does not refresh its pre-map synchronizer inventory.

From the current `fpga` folder in a checkout with history, supply the original and T compressed endpoint exports, in that order. ISE build directories are local. Use Bash or a terminal that preserves plain UTF-8 for redirection.

```sh
python3 audit/architecture_review.py build/system.cg61mD/failures.twx.gz build/system.07par1/failures.twx.gz >build/review.json
python3 -c 'import json, pathlib; read=lambda p: json.loads(pathlib.Path(p).read_bytes()); assert read("build/review.json")==read("reports/audit/route-endpoints-review.json")'
```

The [origin table](../reports/audit/route-endpoints-review.json) is reproducible from those specific raw exports. The script checks the archived inputs against Git, connects the MAP digest to each timing summary, verifies the endpoint export digest and compares worst slack, total slack and endpoint count. Each row contributes to one source group and one longest-wire group. Summing across both views duplicates the same failures. The compact published summaries support inspection without the large exports. No place-and-route command is involved.
