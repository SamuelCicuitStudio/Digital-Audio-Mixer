# BETTY FPGA development

**Current work** · [Native host, supervisor and driver contract](../docs/architecture/HOST-TRANSPORT.md) · [Live C1 implementation, SPI commands and handoff](docs/LIVE-C1.md) · [Live mixer fit, routing tests and memory bandwidth](docs/LIVE-SOUND.md) · [Reference projects](../third_party/live_audio/README.md) · [Resource calculations](reports/audit/advanced-audio.json)

An iPad or Android tablet controls the mixer through the local browser interface or planned installed app. The controller translates requests into FPGA commands. The tablet does not carry the real-time audio stream. See the [illustrated tablet workflow](../docs/FEATURES.md#mix-from-a-tablet) and [monitor mix screenshot](../control-ui/assets/previews/tablet-monitor.png).

[Review by topic](docs/FPGA-ENGINEERING-AUDIT.md#review-index) · [Hardware decision](docs/FPGA-DEVELOPMENT-ROADMAP.md#hardware-selection-gate) · [Concern tracker](docs/FPGA-CONCERNS-TRACKER.md) · [Reproduce checks](audit/README.md)

**One XC7A200T-2FBG484I per unit** · [System wiring and FPGA signals](docs/FPGA-INTERCONNECT.md) · [Architecture](docs/FPGA-ARCHITECTURE.md) · [Phase gates](docs/FPGA-DEVELOPMENT-ROADMAP.md) · [Validation and current status](docs/FPGA-VALIDATION-REPORT.md)

**Current C1 board study.** The [physical register](contracts/physical-pins.csv) records proposed assignments and reserves. [U6](docs/MEMORY-ARCHITECTURE.md#c1-external-memory-on-main) reserves twelve signals for 8 MiB HyperRAM. Tested burst transactions stop at the controller word interface. Pad timing and the DDR PHY remain open. Live effects use internal RAM. The earlier [Phase 9](docs/PHASE-9-RESULTS.md) capacity estimates describe a different interface. Keep hardware selection on hold.

[USB startup correction](docs/FPGA-ENGINEERING-AUDIT.md#b32) · Revision U prevents the timing leader from playing local USB while waiting for the first remote PC request in a synchronized chain. Its simulation results are separate from the ISE run on revision T.

[Open the board UI](board-ui/README.md) · [Interface review](contracts/README.md). Inspect all 36 internal ports, compare the bank reservations with and without optional memory, and export signals to CSV. Use the C1 physical register for the current proposal.

[See the controls and limits for each input](docs/FEATURES.md). [Listen to an actual Verilog routing simulation](docs/HEAR-THE-MIXER.md) and reproduce it on a PC.

**Native Windows build** · [Vivado 2025.2 project and checkpoints](projects/vivado/README.md) · [Clock constraints](constraints/vivado/README.md). The AE parallel prototype wraps 31 mixer sources with registered I/O. It retains 12 mono strips, eight EQ bands per input and the 125 MHz core target. Build outputs stay under `fpga/build/vivado/`.

## C1 package review

The [local mixer target](projects/vivado/betty_c1_live.v) runs the live processing profile behind the SPI and TDM adapters. The [latest combined route](../docs/architecture/HOST-TRANSPORT.md#what-compiles-today) including PCIe passed the 125 MHz timing constraints with +0.103 ns setup and +0.029 ns hold slack. See the [open coverage and IP checks](docs/LIVE-C1.md#current-combined-build) before considering hardware. The [previous local measurement](docs/LIVE-C1.md#local-mixer-measurement) covers the earlier 95-pin design only.

The [C1 diagnostic top](projects/vivado/betty_c1_pins.v) and [constraint file](constraints/vivado/c1-pins.xdc) use 95 application pads. The [integrated build](docs/LIVE-C1.md) adds A13 for reset, bringing application pads to 96. Six are reserved for configuration and 183 remain held. The six [dedicated GTP balls](contracts/gtp.csv) use separate resources. [The register](contracts/physical-pins.csv) is the package contract. The 187-pad parallel prototype belongs to the earlier development experiment. Never combine its XDC files with the C1 pin review.

The diagnostic C1 target is read-only. For the live mixer use the [eight-byte protocol](docs/LIVE-C1.md#supervisor-packets). On the diagnostic target, use a single-byte transaction. Audio outputs stay at zero, the PHYs and HyperRAM stay in reset and bidirectional buffers remain in receive mode. STM32 SPI1 is the host. Use one mode 0 byte per active-low select. Leave at least eight core clocks between transactions and keep SCK at or below one sixteenth of CORE_CLK. A command returns its answer in the following transfer. Send 0xA5 for identity 0xC1 or 0x10–0x17 for the eight bytes of the RTL pads vector, least significant byte first. Unknown, partial and long frames yield zero. Readbacks are neither coherent samples nor permissions.

Run [the pin audit](audit/c1.py) from the repository root. The optional `--write` regenerates the XDC. Run [the Vivado batch file](projects/vivado/c1_pins.tcl) from an empty build directory and pass the resulting `c1_io.rpt` to the audit with `--io`. The [simulation](simulation/tb_c1_pins.v) checks pin defaults, commands, bad lengths and reset. The 2025.2 package run on XC7A200T-FBG484-2 routed 245 of 245 nets and reported zero DRC violations. This result covers the diagnostic target only. Product I/O delays, RGMII interfaces, RAM PHY, physical audio validation and a release bitstream remain open. The separate [integrated target](docs/LIVE-C1.md#current-combined-build) covers the live mixer with PCIe. Do not program this design.

## Current output and power boundary

- [Twelve mono headphone sends](experiments/aux_phones/README.md) use existing FLEX playback slots and a separate simulation build. The default remains balanced line. No control pins are assigned to an unbuilt headphone stage.
- [P48 requests and input hold](docs/INTEGRATION-INTERFACE.md#ac-input-hold-and-p48-status) stay separate from the STM32 and U82 switch requests. The guard cannot sense voltage or safely authorize the physical circuit alone.
- The [single switched C14](../docs/research/POWER.md#local-power-and-service) is a panel part. Each linked unit needs its own AC cord. The FPGA cannot switch mains. USB audio permission conveys no power contract.

## Keep the ISE reference available

The original ISE VM, project and UCF remain a separate fallback. The commands below describe that flow. Vivado runs independently of the guest.

### Run without the GUI

On the Python host, from the repository root, use Python 3.10+ with NumPy and SciPy. The tested versions are listed in the [report](docs/FPGA-VALIDATION-REPORT.md).

```powershell
python -m pip install -r fpga/requirements.txt
python fpga/scripts/prepare.py
```

The preparation script runs Python tests, creates deterministic vectors and writes a budget sweep under `fpga/build/`. Share the **fpga directory** with the ISE Linux VM as `betty`. On the development machine it mounts at `/home/ise/betty`. Other installations may use `/media/sf_betty`. In the guest terminal, from that directory, run the regression.

```bash
cd /home/ise/betty
bash scripts/regress.sh
```

This command loads the ISE environment, runs ISim, then runs XST, NGDBuild, MAP, PAR and TRCE for all three targets. Set `ISE_SETTINGS` if the installation path differs. A valid ISE installation and licence for the target are required. The FPGA build never calls BitGen. Native reports, tool state and vectors stay under ignored directories. Keep the entire tree together including hidden files.

To inspect one step in a terminal with ISE tools initialized, use any of these commands.

```bash
source /opt/Xilinx/14.7/ISE_DS/settings64.sh
bash scripts/sim.sh isim
bash scripts/ise.sh probe
bash scripts/ise.sh dsp
bash scripts/ise.sh foundations
bash scripts/fir_cost.sh
```

For an independent simulation on Linux with Icarus Verilog and vvp on PATH, run `bash scripts/sim.sh iverilog` from the same directory after vector preparation. It needs no vendor libraries. Look for the final PASS marker. Test logs include the failing row on a mismatch.

Back on the host, use the specific `regression.XXXXXX` name printed by the guest, replacing XXXXXX with the actual suffix.

```powershell
python fpga/scripts/summarize.py fpga/build/regression.XXXXXX
```

The summary checks the target, top, complete routing and covered internal timing paths. An optional second file argument exports a portable JSON record with current source hashes. Export before editing sources. The [S021 result](reports/implementation/S021.json) is an example. Avoid publishing raw tool logs, machine paths, licence data and generated pin files.

### Reproduce the Phase 1 evidence

Run the preparation step, both simulators and the foundations implementation above. Run the separate FIR synthesis sweep for the three tap counts. The shell scripts print their own build directories. Substitute their actual names in this command from the repository root. The generated report checks both simulators against the current vectors, then reads PAR, TRCE, MAP and XST reports.

```powershell
python fpga/scripts/phase1_report.py fpga/build/isim.XXXXXX fpga/build/iverilog.XXXXXX fpga/build/foundations.XXXXXX fpga/build/taps.XXXXXX fpga/build/results.json
```

Compare [S022 implementation](reports/implementation/S022.json) and [S022 numerical results](reports/audio_quality/S022.json) against the new report and `fpga/build/precision.json`. Use the same checkout throughout. Each file hash covers the contents at export. Different tool versions may change placement and numerical output.

## Reproduce the integrated console

The [BETTY system project](projects/ise/system.xise) targets `betty_system`. Its [control map](docs/INTEGRATION-INTERFACE.md) describes the clock domains, group startup and source selection. Use the preparation command above. In the ISE guest terminal, from the shared fpga directory, run the following commands. The shell redirection needs the build directory created by preparation.

```bash
source /opt/Xilinx/14.7/ISE_DS/settings64.sh
bash scripts/verify_all.sh isim >build/all-isim.log
bash scripts/ise.sh system
```

Run `bash scripts/verify_all.sh iverilog >build/all-iverilog.log` from the same fpga directory with Icarus Verilog on PATH. Check the final PASS marker in both logs. From the repository root use the **Verification** directories in those logs and the system output directory printed by ISE.

```powershell
python fpga/scripts/full_report.py fpga/build/all-isim.log fpga/build/all-iverilog.log fpga/build/all.json
python fpga/scripts/evidence.py system fpga/build/isim.XXXXXX fpga/build/iverilog.XXXXXX fpga/build/system.json --study fpga/build/system_study.json --routed fpga/build/system.XXXXXX
```

The terminal scripts do not open Project Navigator. One GUI instance is sufficient for inspection. Close an unresponsive instance before reopening. To rebuild the project metadata in a clean checkout without an existing system.xise file, use `xtclsh ../../scripts/project.tcl system` from projects/ise. The compilation list comes from [system.f](simulation/system.f).

### Reusing implementation work

| What changed | Earliest step to repeat |
| --- | --- |
| Report detail only | Run TRCE on the completed routed NCD and its matching PCF. |
| Router effort or router retry, with the same placed design | Restart PAR in a separate directory using `mapped.ncd` and its matching `design.pcf`. Keep the source build intact. |
| Placement settings | Repeat MAP, PAR and TRCE from the matching NGD and constraint inputs. |
| Hardware constraints in the UCF | Repeat NGDBuild and subsequent steps. Check whether synthesis assumptions also changed. |
| Verilog, part or synthesis settings | Start a clean implementation including XST. |
| Operator scenes, channel names or faders within the existing register contract | No FPGA implementation run required. |

Keep checksums and build inputs with each saved result. The launcher records `map.sha256` before starting PAR. An active PAR process can create `routed.ncd` before it finishes routing. Confirm completion in `routed.par` and check the final timing report. An intermediate count in the log cannot resume an in-memory routing iteration. See [restart after MAP](audit/README.md#restart-after-map) for the four-CPU routing-only retry and launcher tests.

For a **new** system run on an ISE machine with multiple CPUs, try `bash scripts/ise_parallel.sh 4` after sourcing the same ISE environment. The [optional launcher](scripts/ise_parallel.sh) accepts 2, 3 or 4 online processors. It requests `-mt 2` for MAP and the requested count for PAR. See [ISE UG628, MAP and PAR options](https://docs.amd.com/api/khub/documents/OxIb6JgZldFkcqM0jPOm9A/content#page=119). It leaves the single-CPU command unchanged. Retain `parallel.txt` and `parallel.sha256` alongside the [source manifest](audit/README.md) for that run. Compare elapsed stage times, resources and final slack against the same input revision. Only command construction has been tested with stand-ins. No measured acceleration yet.

## Inspect the project

The [Phase 1 project](projects/ise/foundations.xise) selects `betty_foundations` for implementation. Use `xtclsh create.tcl foundations` to regenerate it in an empty project directory under the same source tree. Simulate using the scripts to include all generated references.

For the original Phase 0 exercise, open [betty.xise](projects/ise/betty.xise) in ISE Project Navigator. The [counter](rtl/top/betty_probe.v) is the default top. [betty_dsp_probe](rtl/top/betty_dsp_probe.v) exercises the four arithmetic modules. The project lists the probe bench. The scripted simulation also builds the quantizer and arithmetic benches with generated vectors. To recreate project metadata in a clean tree without an existing XISE file, run `xtclsh create.tcl` from `projects/ise`.

| Area | Start here |
| --- | --- |
| Part, workload and clocks | [Resource budget](docs/FPGA-RESOURCE-BUDGET.md) · [Clock architecture](docs/CLOCK-ARCHITECTURE.md) · [Latency budget](../docs/architecture/LATENCY-BUDGET.md) |
| DSP and mixing | [Engine](docs/DSP-ENGINE.md) · [Fixed-point rules](docs/FIXED-POINT-STRATEGY.md) · [Audio fabric](docs/AUDIO-FABRIC.md) |
| Communication and storage | [Interfaces](docs/FPGA-INTERFACES.md) · [BETTY-Link](docs/BETTY-LINK-PROTOCOL.md) · [Memory](docs/MEMORY-ARCHITECTURE.md) |
| Verification | [Test plan](docs/FPGA-TEST-PLAN.md) · [Results](docs/FPGA-VALIDATION-REPORT.md) · [Hardware prerequisites](docs/HARDWARE-REQUIREMENTS.md) |

Reusable RTL is Verilog-2001. Place vendor-specific wrappers under `rtl/platform/xilinx7`. Use XDC for Vivado and retain UCF for ISE. Follow the [repository licence guide](../LICENSE) for RTL, tooling and documentation.
