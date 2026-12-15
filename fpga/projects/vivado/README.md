# Native Vivado build and checkpoints

Use Vivado ML Standard 2025.2 with Artix-7 support on Windows. The [batch driver](build.ps1) builds `betty_system` for `xc7a200tfbg484-2`. The comparison is pinned to revision Y (`0175849`). The existing ISE project, VM and archived results remain independent.

## Migration status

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
.\fpga\projects\vivado\build.ps1 -Run y4 -Threads 4 -Until inspect
```

The driver creates `fpga/build/vivado/y4/` and copies [the system source list](../../simulation/system.f), its 31 RTL files and both clock descriptions. It verifies source hashes against the [Y regression](../../reports/audit/regression-Y.json) and checks the UCF and XDC against their recorded digests. The testbench stays outside synthesis. No new sources, bitstream, pin assignments or device programming are part of this procedure.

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
.\fpga\projects\vivado\watch.ps1 -Run y4
```

Use `-Once` for a single snapshot. Press Ctrl+C in the monitor to stop watching. The last write time can stay unchanged during a long optimization. The router initially counts all outstanding nets as failed. Check the final route status and timing separately.

## Resume after an interruption

```powershell
.\fpga\projects\vivado\build.ps1 -Run y4 -Resume -Threads 4
```

The driver locks the run, verifies the frozen inputs, Tcl scripts and completed artifacts, then starts the first incomplete step. A partial route restarts from `place.dcp`. Keep the complete folder together. Use a new run for a new comparison. Resuming uses the frozen inputs even if the working tree has changed. The optional `-Until place` stops after placement. Changing `-Threads` affects only future steps.

The [step runner](step.tcl) logs thread limits, completion and elapsed seconds. Inspect each stage's own log for the tool command time and warnings. A completed route can still fail timing. Check setup, hold, pulse width, unconstrained I/O and CDC separately. The independent-clock diagnostic never affects the routed checkpoint.

## Inspect the result

From `fpga/`, use `python audit/vivado_baseline.py build/vivado/y4 build/vivado/y4/summary.json` after inspection. It checks the input hashes, Tcl and checkpoints, clock waveforms and reported path totals. Add `--routed` only after both route and report complete. To repeat the separate memory check, run `yosys -Q -s audit/rx_control_ram.ys > build/vivado/y4/rx_ram_verified.log` in Bash before exporting. The last case deliberately removes the reset assumption and must find a counterexample.

The current [routing step](route.tcl) uses [RuntimeOptimized](https://docs.amd.com/r/2025.2-English/ug904-vivado-implementation/Using-Directives) to limit routing effort. Compare placements directly. Routing time with this directive is a different experiment from the first default attempt. The driver accepts only a fully routed checkpoint without routing errors.

Open `gui/betty.xpr` to browse the sources. For the actual routed design, enter `open_checkpoint D:/path/to/route.dcp` in a fresh Vivado Tcl session, substituting the local checkpoint path. The inspection project has no duplicate implementation run. The evidence comes from the checkpoint flow.

To go back to ISE, follow [the original commands](../../README.md#keep-the-ise-reference-available). Keep ISE's own MAP and PAR files with the UCF. A Vivado DCP belongs to this native build only.

[Architecture review](../../docs/FPGA-ARCHITECTURE-REVIEW.md) · [Validation status](../../docs/FPGA-VALIDATION-REPORT.md) · [Roadmap](../../docs/FPGA-DEVELOPMENT-ROADMAP.md)
