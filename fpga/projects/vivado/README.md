# Native Vivado build and checkpoints

**Current mixer and PCIe target** · Run [endpoint.tcl](endpoint.tcl) from `fpga/build/pc` to generate the exact XDMA IP. Next run [c1_live.tcl](c1_live.tcl) in a fresh directory such as `fpga/build/pcmain` under Vivado 2025.2. Use one process at a time. The [implementation guide](../../docs/LIVE-C1.md) covers the 96 LVCMOS18 pads and six dedicated PCIe contacts. Run `bash scripts/pcie.sh` from `fpga` after IP generation and vector preparation. This uses the emitted stub and cannot test electrical link training. No bitstream or programming command runs.

Use fresh placement for the playback padding revision. The incremental run with `pcm5/route.dcp` as a reference failed during detailed placement (Place 46-13). The new `pcm6/synth.dcp` was written before optimization or loading the previous layout. It can be used to retry placement after checking the build inputs.

To evaluate physical reuse separately, pass the absolute path to a previous `route.dcp` after `-tclargs`. The script runs fresh synthesis and loads the placement and routing reference after optimization using [AMD’s non-project incremental flow](https://docs.amd.com/r/2025.2-English/ug904-vivado-implementation/Using-Incremental-Implementation-in-Non-Project-Mode). Review `incremental_reuse.rpt`, the complete timing report, route status and all clock and reset warnings.

A run saves its HDL, constraint files, scripts, source list, XDMA configuration and IP checkpoint under `build_inputs`. To retry placement with a saved `synth.dcp`, pass that file as the sole argument. The script compares its original inputs byte for byte before restoring it. The audit also rejects missing, extra or changed build inputs when capturing the result. Older checkpoints without a snapshot qualify only as physical references.

The updated [combined implementation](../../reports/audit/host-c1.json) passed the 125 MHz constraints on 21 December 2026. The new route lives in `fpga/build/pcm7/route.dcp`. It was implemented from `fpga/build/pcm6/synth.dcp` with fresh placement and routing after the playback check. Both hashes are in the evidence file. The combined target still has [external timing and PCIe IP review items](../../docs/LIVE-C1.md#current-combined-build).

Use Vivado 2025.2 with Artix-7 support on Windows for `xc7a200tfbg484-2`. [Current status and next steps](../../../docs/progress/FPGA-NEXT.md) · [Pin and clock contracts](../../constraints/vivado/README.md) · [Control architecture](../../../docs/architecture/CONTROL-PLAN.md).

After routing, run the [offline PCIe inspection](inspect_pcie.tcl) from the completed implementation directory. Keep the implementation log intact. From a directory such as `fpga/build/pcm7`, run `vivado -mode batch -nojournal -log probe.log -source ../../projects/vivado/inspect_pcie.tcl`. The inspection reads `route.dcp` and writes `pcie_paths.tsv`. The audit checks both clock-select polarities, the synchronizer chain and asynchronous preset drivers when capturing a passing route. The inspection leaves the clock and reset findings open for review.

## Revision AE parallel prototype

**The final [2.50 ns evaluation](../../reports/audit/vivado-AE-peer.json) passed setup, hold and pulse width.** Open `fpga/build/vivado/aereg4/peer2500/route.dcp` locally. The proposed 125 MHz external bus phase must be implemented on the board. The [parent checkpoint](../../reports/audit/vivado-AE-routed.json) uses the 3 ns trial that failed hold. The phase evaluation changed only the input and output delay constraints. Physical validation remains deferred.

| Version | What changed | Result |
| --- | --- | --- |
| [AC](../../reports/audit/vivado-AC.json) | 187 fixed pads, shared reset release, digital input hold | Placed setup −5.637 ns. Direct bus routing stopped during hold repair. |
| [AD](../../reports/audit/vivado-AD.json) | Registered bus and asynchronous serial output clear | Placed setup −0.447 ns. Management output registers could not all pack at the pins. |
| [AE](../../reports/audit/vivado-AE.json) | Staged outputs, parallel pole tests and faster TDM output edges | Placed setup +0.024 ns. The two strip configurations passed the [equivalence check](../../audit/strip_equivalence.sh) against frozen AD. |
| AE routed | 81,270 nets, zero overlaps and zero routing errors | Setup +0.015 ns. At 3 ns phase, 76 output hold failures. At 2.50 ± 0.10 ns, hold +0.044 ns. |

The route used 38,671 LUTs, 44,062 registers, 131.5 BRAM tiles and 251 DSPs. No external RAM. Global routing utilization was 11.63% vertical and 13.83% horizontal. The tightest setup path connects FLEX ramp level to the second strip's trim register. Check [the clock review](../../constraints/vivado/README.md#clock-crossing-assessment) before relying on the result.

### Verify saved evidence

Run these sequentially in PowerShell from the repository root. The parent verification reports its original hold failure. The second command checks the full phase evaluation, including input hashes, CDC classification, all 187 pins, bus skew, external timing coverage and DRC.

```powershell
.\fpga\projects\vivado\build.ps1 -Run aereg4 -Revision AE -Spread -Resume
python fpga/audit/peer.py fpga/build/vivado/aereg4/peer2500 fpga/build/vivado/aereg4/checked.json
```

### Rebuild in a fresh directory

Choose an unused run name. Run one job at a time. The driver applies the physical constraints at optimization. The [phase check](peer.ps1) reopens the routed parent and writes a separate checkpoint. It refuses to overwrite an existing scenario.

```powershell
.\fpga\projects\vivado\build.ps1 -Run trialAE -Revision AE -Spread -Threads 4
.\fpga\projects\vivado\peer.ps1 -Run trialAE -Scenario peer2500
python fpga/audit/peer.py fpga/build/vivado/trialAE/peer2500 fpga/build/vivado/trialAE/checked.json
```

The source browser includes the [parallel wrapper](betty_prototype.v). Only the phase evaluation applies the final 2.50 ns model. The initial Tcl runner banner identifies the common mixer core. The actual board synthesis top is `betty_prototype`. The older notes below describe historical builds.

## Revision AB routed result

**AB closed timing at 125/50/50 MHz.** The [routed result](../../reports/audit/vivado-AB-routed.json) records 79,434 of 79,434 nets routed, zero overlaps and zero errors. Explore took 750 seconds. Global routing utilization was 10.24% vertical and 11.44% horizontal with no congestion warning. Routing resolved all 475 [placement](../../reports/audit/vivado-AB-spread.json) hold failures. Worst routed margins were +0.087 ns setup, +0.020 ns hold and +2.870 ns pulse width.

The tightest setup path runs from tag bit 1 to the LINK B local delay RAM address. Routing takes 7.315 ns of its 7.694 ns data delay. The design uses 35,887 LUTs, 42,931 registers, 131.5 BRAM tiles and 251 DSPs. [Streamed transfers](../../audit/README.md#revision-ab-stream-checks) reduce simultaneous writes and fanout. USB flush still asserts asynchronously. Release now waits one core register cycle before the existing synchronizers.

**Board sign-off remains open.** The independent-clock diagnostic flags 1,176 CDC-1 and 27 CDC-10 crossings. It skips ports without input delay. The design lacks 104 input and 80 output delays. All 187 logical ports need approved locations and I/O standards (UCIO-1 and NSTD-1). No clock exceptions or pin assignments were added.

## Revision AA routed result

**Routing passed and setup timing failed.** All 120,891 routable nets were fully connected with zero errors. [Final timing](../../reports/audit/vivado-AA-routed.json) shows 33,170 failing core setup endpoints and six additional reset recovery failures from the core to the USB peer clock. Overall setup slack was −2.430 ns worst and −24,222.242 ns total. All hold and pulse-width checks passed. The clocks remain at 125/50/50 MHz.

| AA result | [Default placement](../../reports/audit/vivado-AA.json) | [Spread and optimized](../../reports/audit/vivado-AA-spread.json) | Routed |
| --- | ---: | ---: | ---: |
| Core setup worst slack (ns) | +0.039 | −0.014 | −2.430 |
| Overall setup failures | 6 | 1 | 33,176 |
| Overall hold worst slack (ns) | −0.397 | −0.249 | +0.012 |
| Overall hold failures | 544 | 437 | 0 |

Both placements used identical synthesis and optimization checkpoints. The alternate [placement](spread.tcl) used AltSpreadLogic_high followed by ExploreWithHoldFix. The [Explore route](explore.tcl) took 17 h 26 min 35 s with four threads. Congestion affected both router passes. The worst path ran from the active map generation to LINK history RAM write enable. Of 9.999 ns data delay, interconnect used 9.180 ns. The enable alone drove 4,800 loads and took 6.697 ns. The final design used 57,119 LUTs, 66,512 registers, 22,887 slices, 160 block RAM tiles and 251 DSPs.

The [functional checks](../../audit/README.md#link-and-ethernet-on-aa) cover the new ownership and packet paths. The diagnostic still reports 1,200 CDC-1 and six CDC-10 crossings. The 104 missing input and 80 missing output delays and the NSTD-1 and UCIO-1 critical warnings remain open. No bitstream was generated.

## Revision Z placement

[Z](../../reports/audit/vivado-Z.json) registers the coordinator decision and control window and uses the lease application pulse to clear ownership. [Simulation and formal checks](../../audit/README.md#link-controls-on-z) support using Z for further timing work. Both placements used four threads and the same 125/50/50 MHz clocks.

| Placement estimate | Y | Z |
| --- | ---: | ---: |
| Core setup worst / total negative slack (ns) | −1.520 / −9,202.489 | −1.010 / −2,691.057 |
| Core setup failures | 16,663 | 8,403 |
| Core hold worst slack (ns) / failures | −0.153 / 288 | −0.204 / 198 |
| Overall setup / hold failures | 16,669 / 620 | 8,409 / 525 |
| LUTs / registers / slices | 59,388 / 72,901 / 23,610 | 59,221 / 72,906 / 23,025 |
| RAM tiles / DSPs / unique control sets | 159.5 / 251 / 1,105 | 159.5 / 251 / 1,105 |
| Highest fanout (reset) | 6,079 | 6,108 |
| Synthesis / optimization / placement command seconds | 714 / 105 / 990 | 509 / 89 / 938 |

Core hold lost 0.051 ns at its worst endpoint. Overall worst hold remained −0.362 ns. The synchronizer's `group/sync/running_reg` now starts 6,804 failing setup paths. The worst ends at `group/to_a/tx_pcm_reg[1296]/R` with 7.402 ns of estimated interconnect in 8.675 ns of data delay. Review how the running state controls LINK transmit registers next.

Both designs have zero unconstrained internal endpoints, 104 missing input delays, 80 missing output delays and the same independent-clock findings below. The Z synthesis log reports 233 warnings and no critical warnings or errors. The Windows launcher separately emitted Common 17-1257 directory errors during synthesis. Both attempts returned design checksum `de4d4d19`. The second completed checkpoint verification.

## Revision Z routing failure

The four-thread [RuntimeOptimized attempt](../../reports/audit/vivado-Z-failed-route.txt) failed after 10 h 16 min 6 s. Vivado verified 3,306 overlapping routing nodes (Route 35-2). Of 127,439 routable nets, 123,957 were fully routed and 3,482 had resource conflicts. Reopening `failed_route.dcp` reproduced the same `report_route_status` output. This diagnostic checkpoint supplies no valid post-route timing. Preserve it separately before any retry.

The placement congestion report identified an eastbound window at 109% with `network/tx`, `group/to_a/receiver` and `group/to_b` among its main contributors. The initial router estimate also shows LINK logic in the north and south windows. Vivado classified `system_group` as high complexity (Rent exponent 0.66). These estimates identify areas to investigate. Test whether localizing the wide LINK and Ethernet data paths reduces conflicts, separately from the synchronizer setup issue. Keep all clocks and channel counts fixed.

To repeat the diagnostic in Vivado Tcl from the run directory, open `failed_route.dcp` with `open_checkpoint`, then run `report_route_status`, `report_design_analysis -congestion` and `report_design_analysis -complexity`. The congestion tables describe placement and initial router estimates.

## Migration status on Y

The Windows migration is complete. Vivado created the project, synthesized the full system, optimized it and placed it with all three clock targets intact. Timing closure, board I/O constraints and device programming remain open. The first four-thread default routing run reported congestion (Route 35-447) and stopped without a routed checkpoint. Its last sample showed 61,809 **overlapping nodes**. That count cannot be converted into a percentage of nets routed. An eight-thread retry was stopped during checkpoint loading.

The [placement record](../../reports/audit/vivado-Y.json) separates estimates from routed timing. The figures below describe the unchanged Y design.

| Measurement | Result |
| --- | --- |
| Synthesis, optimization and placement command times | 714 s, 105 s and 990 s with a four-thread limit |
| LUTs, registers and occupied slices | 59,388 / 133,800, 72,901 / 267,600 and 23,610 / 33,450 |
| Block RAM tiles and DSPs | 159.5 / 365 and 251 / 740 |
| Core setup | −1.520 ns worst, −9,202.489 ns total, 16,663 failing endpoints |
| Core hold | −0.153 ns worst, 288 failing endpoints |
| Coverage | 104 input and 80 output delays missing. The 187 occupied IOBs have no approved package pin map. |

Each failing core endpoint contributes one worst setup path. Of 16,663 paths, 9,685 start at the elected ID and 3,765 at the active map generation. Together those two controls account for 80.7% of failures. The worst path runs from `group/map/elected_reg[3]` to `group/to_b/pcm_reg[1271]`. Estimated interconnect contributes 7.618 ns of its 9.638 ns data delay. Review the ownership and map-change logic before changing the audio algorithm or clock.

The independent-clock diagnostic flagged 1,200 unknown crossings (CDC-1) and six instances of combinational logic ahead of synchronizers (CDC-10). Review the FIFO data paths and reset logic individually. That diagnostic runs last in memory and supplies no timing exemptions to the build. Synthesis logged 233 warnings, zero critical warnings and zero errors. The [receive RAM check](../../audit/rx_control_ram.ys) addresses one write/read hazard under reset. It does not resolve the CDC findings.

## Start a build

From the repository root, choose an unused run name. The default launcher is `D:\AMD\2025.2\Vivado\bin\vivado.bat`. Use `-Vivado` to supply another installation path.

```powershell
.\fpga\projects\vivado\build.ps1 -Run absp4 -Revision AB -Spread -Threads 4 -Until inspect
```

The driver creates `fpga/build/vivado/absp4/` and copies [the system source list](../../simulation/system.f), its 31 RTL files and both clock descriptions. It verifies source hashes against the [AB regression](../../reports/audit/regression-AB.json) and checks the UCF and XDC against their recorded digests. The testbench stays outside synthesis. No new sources, bitstream, pin assignments or device programming are part of this procedure.

If only an input check is needed, run `-Until inputs` with a fresh name. The check works without Vivado. Each subsequent stage starts a separate batch process. The thread count is an upper bound. See [AMD multithreading](https://docs.amd.com/r/2025.2-English/ug904-vivado-implementation/Multithreading-with-the-Vivado-Tools).

| Stop after | Output in the run directory | What to inspect |
| --- | --- | --- |
| `inputs` | `inputs.json`, `inputs/` | Exact revision and constraints |
| [project](project.tcl) | `gui/betty.xpr`, `compile_order.rpt` | Source browser for the same frozen design |
| [synth](synth.tcl) | `synth.dcp` | Clock periods and inferred resources |
| [opt](opt.tcl) | `opt.dcp` | Optimized logic |
| [place](place.tcl) | `place.dcp` | Complete placement and estimated timing |
| [inspect](inspect.tcl) | `place_core_max.tsv`, `place_fanout.rpt`, `place_cdc*.rpt` | Failing core endpoints, fanout, crossings, hierarchy and automatic I/O placement |
| [route](route.tcl) | `route.dcp`, `route_status.rpt` | Fully routed design with zero routing errors |
| [report](report.tcl) | `timing.rpt`, `coverage.rpt`, `utilization.rpt`, `drc.rpt` | Actual timing, design rules and [clock crossings](../../constraints/vivado/README.md) |

## Watch the build

Open a second PowerShell terminal at the repository root. The [read-only monitor](watch.ps1) follows the current log and moves on as stages finish.

```powershell
.\fpga\projects\vivado\watch.ps1 -Run absp4
```

Use `-Once` for a single snapshot. Press Ctrl+C in the monitor to stop watching. The last write time can stay unchanged during a long optimization. The router initially counts all outstanding nets as failed. Check the final route status and timing separately.

## Resume after an interruption

```powershell
.\fpga\projects\vivado\build.ps1 -Run absp4 -Revision AB -Spread -Resume -Threads 4
```

The driver locks the run, verifies the frozen inputs, Tcl scripts and completed artifacts, then starts the first incomplete step. A partial route restarts from `place.dcp`. Keep the complete folder together. Use a new run for a new comparison. Resuming uses the frozen inputs even if the working tree has changed. The optional `-Until place` stops after placement. Changing `-Threads` affects only future steps.

The [step runner](step.tcl) logs thread limits, completion and elapsed seconds. Inspect each stage's own log for the tool command time and warnings. A completed route can still fail timing. Check setup, hold, pulse width, unconstrained I/O and CDC separately. The independent-clock diagnostic never affects the routed checkpoint.

## Inspect the result

From `fpga/`, use `python audit/vivado_baseline.py build/vivado/absp4 build/vivado/absp4/summary.json --revision AB` after inspection. It checks the input hashes, Tcl and checkpoints, clock waveforms and reported path totals. Add `--routed` only after both route and report complete. To repeat the separate memory check, add `-chparam STREAM 1` after `-chparam N 72` in a copy of `audit/rx_control_ram.ys` saved as `build/rx_stream.ys` and run `yosys -Q -s build/rx_stream.ys > build/vivado/absp4/rx_ram_verified.log` in Bash before exporting. The last case deliberately removes the reset assumption and must find a counterexample.

Use `-Run aa4 -Revision AA` without `-Spread` to measure the default AA placement. Keep the same strategy flag on resume. Use `-Run z4 -Revision Z -Resume -Until inspect` for the saved Z placement. Pass `--revision Z` to its exporter.

For a frozen Y replay, use `-Run y4 -Revision Y -Resume -Until inspect` and pass `--revision Y` to the exporter. To start a fresh Y run, use Y RTL from `0175849` with the current scripts and evidence in a separate checkout and choose an unused run name.

The default [routing step](route.tcl) uses [RuntimeOptimized](https://docs.amd.com/r/2025.2-English/ug904-vivado-implementation/Using-Directives) to limit routing effort. Compare placements directly. Routing time with this directive is a different experiment from the first default attempt. The driver accepts only a fully routed checkpoint without routing errors.

Open `gui/betty.xpr` to browse the sources. For the actual routed design, enter `open_checkpoint D:/path/to/route.dcp` in a fresh Vivado Tcl session, substituting the local checkpoint path. The inspection project has no duplicate implementation run. The evidence comes from the checkpoint flow.

To go back to ISE, follow [the original commands](../../README.md#keep-the-ise-reference-available). Keep ISE's own MAP and PAR files with the UCF. A Vivado DCP belongs to this native build only.

[Architecture review](../../docs/FPGA-ARCHITECTURE-REVIEW.md) · [Validation status](../../docs/FPGA-VALIDATION-REPORT.md) · [Roadmap](../../docs/FPGA-DEVELOPMENT-ROADMAP.md)
