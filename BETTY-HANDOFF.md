# BETTY engineering handoff · 22 December 2026

## Current work

COMPUTER stereo capture follows MAIN L/R. The [GPIF frame](fpga/docs/LIVE-C1.md) carries that pair alongside twelve FLEX samples. USB Direct compacts channels in BETTY Audio while preserving physical socket positions on the wire. The simulation checks both profiles against FPGA output. FX3 endpoint service, GPIF II hardware and USB enumeration remain open.

The [system book](hardware/system/BETTY-system-C3.pdf) covers power limits, sequencing, clocks, buses, individual audio paths and connector disagreements. See the [page index](hardware/system/README.md) and [audit](hardware/system/BETTY-system-C3.audit.json) before using it for design review.

The second USB implementation snapshot predates the NETWORK integration. The subsequent live top connects the front RGMII port, MDIO, a management mailbox and a separate timed audio grant. Rear LINK PHYs remain disabled. The [adapter tests](fpga/rtl/ethernet/README.md) passed in Icarus with behavioral DDR and Vivado 2025.2 primitive models, including 72-slot timestamped playout and corruption rejection. The live simulation also looped a management frame through the pins while muted. The STM32 bench service defaults off. It expects U20 address zero, verifies STRAP_STS1 and handles ARP and ICMP on the isolated test address. A full build with the new constraints, authenticated management above the STM32 ARP and ICMP service, DAW session negotiation and hardware tests are still required.

**The latest decision supersedes the earlier transport plan.** COMPUTER is USB 3.0 with USB 2.0 High Speed fallback on FX3 and a separate PD sink. HOST is USB 2.0 on STM32 with AC-budgeted 5 V output. Remove the Intel router, its configuration and application driver, FPGA endpoint and associated nets from all active designs. Keep Ethernet audio and Wi-Fi or NETWORK mixer control. Do not reinstate a tunnel requirement from older task descriptions.

Use [requirements](docs/REQUIREMENTS.md), [transport](docs/architecture/HOST-TRANSPORT.md) and [features](docs/FEATURES.md) as the current product contract. CORE retains STM32 and the Artix FPGA. Keep the original PCBs untouched during schematic work. Use the current TraceForge directly on each studio project, one at a time. Treat existing drawings and reports as incomplete until audited against the USB-only targets.

### C3 integration checkpoint

The [system book](hardware/system/BETTY-system-C3.pdf) spans the entire mixer. MAIN, CORE and the USB front schematic are C3. TraceForge regenerated the 62-sheet MAIN project on 23 December in native KiCad 10 files. All 132 harness contacts on nine cables match the board exports, including the 31 W08 contacts. W13 carries COMPUTER input only. W15 carries the separate HOST output from U103 through J115 and stays open until USB J6 is fitted. The board files predate C3, so hold fabrication.

The [CORE source](hardware/source/BETTY-CORE.json) and contact tables target C3. Run `python -B scripts/hardware/controller/check.py --main hardware/studio/MAIN` to check both exports. It covers 140 CORE parts with 1,839 terminals, 1,585 MAIN parts with 6,733 terminals, both 300-site arrays, 116 FPGA constraints, 62 STM32 assignments, the FX3 package and all 35 USB cable connections. The [contact review](hardware/controller/contact-guide.pdf) finds no differences at the 600 array sites. MAIN has zero ERC errors and eight isolated-label warnings, listed in its [README](hardware/studio/MAIN/README.md). Both PCB files are unchanged.

The initial USB run in `fpga/build/usb_only_01` routed all 106,444 routable nets with zero routing errors. Setup failed at −6.090 ns from FIFO storage to FX_DQ[8] and −0.722 ns on the core register bus. Worst hold slack was +0.053 ns. The 92-load data replica feeding the live coefficient banks spent 8.240 ns in routing. Its synthesis fanout target is now 32. Check the fresh synthesis snapshot in `usb_only_02` for this change and the revised GPIF register, lease and SAI diagnostics. Do not treat the first route as timing closure.

Use `python -B scripts/hardware/controller/check.py --intent-only --io fpga/build/usb_only_01/live_io.rpt` to reproduce the initial pin comparison. It matched all 484 package positions, 116 fixed assignments, 62 CubeMX pins, 21 GPIF assignments and two HOST data contacts against the C3 targets. Repeat on the latest report. Use `--main hardware/studio/MAIN` for the full check now that MAIN is C3. Run one heavy job at a time. Rebuild system evidence when exports change.

## Historical record through 18 December

## 18 December 2026 · B2 schematic redraw

Open hardware/navigator.html and hardware/CABLES.md. Nine active boards. MAIN has 55 sheets. TOP, BOT, USB, LINK, NET, VOL, HP and PWR each have one sheet. RF now uses a direct U.FL to bulkhead lead W10 on U3. The original mechanical WiFi blank is historical. Use hardware/tools/draw.py with the sibling TraceForge Studio environment for the native drawings. Work serially at idle priority. The previous diagrams were archived locally under fpga/build/sheets-before-redraw. Keep the nine PCB layouts unchanged.

## 18 December 2026 · TraceForge board projects B

Baseline d7b6dfe pushed before hardware work. Review hardware/index.html and hardware/README.md. Ten projects, 66 schematic pages, no placement or routing. MAIN adds E22 FRAME_SRC and handles both passive rows. Use hardware/harness.csv and hardware/BETTY-MAIN/design-notes.md. Resolve hardware/pending.csv, clock boot, RTL, magnetics, thermal and power reviews before layout. The isolated DC interface is the PWR boundary. No hardware work. Keep processes serial at idle priority. See hardware/tools/README.md before regenerating.

## 18 December 2026 · Physical board proposal A

Open DOCUMENTATION.html → Start here → Start the BETTY board schematics. Source docs/architecture/BOARD-HANDOFF.md. Preserve AE as a regression target only. The user wants separate board shapes and interface review before schematic design in TraceForge. No external FPGA RAM, 1.8 V banks. The 89 allocated positions in fpga/contracts/physical-pins.csv are a proposed alternative to the 187-signal wrapper and 112-pad study. Adapter RTL, product placement, routing, CDC and timing remain open. No hardware work.

Run one low-priority process at a time. The routed peer audit reproduced identically. audio_clean passed both TDM rates under estimated external budgets. Read fpga/reports/audit/vivado-AE-audio.json. 48 kHz first. 96 requires clock tolerance and phase closure. 41 MCU mux positions checked with CubeMX 6.13.0. Preserve the independent inhibit. P48 and jack magnetics remain held. Electrical design and component qualification are incomplete.

electronics/outlines has 10 1.6 mm envelopes. electronics/sheets has 11 separate Studio drafts, each J1 Main to J2 carrier, logical contacts only. Reviewed local run fpga/build/signals. Start with JLEVEL. Do not synchronise abstract interface symbols to blanks or overwrite working boards with prepare.py --write. Check using python -B scripts/electronics/prepare.py then python -B scripts/electronics/check.py signals. No changes to sibling TraceForgerouter.

## 18 December 2026 · AE parallel prototype

Start in DOCUMENTATION.html under Product & planning → Start here → FPGA build status and next steps. Read docs/architecture/CONTROL-PLAN.md and fpga/constraints/vivado/README.md. The user chose a new board, 187 connections at 1.8 V and no external RAM. Use prototype.csv for active pads and reservations.csv for 63 held positions and 35 proposed future uses. Preserve all prior evidence.

The passing checkpoint is fpga/build/vivado/aereg4/peer2500/route.dcp. All 81,270 nets routed with zero errors at 125/50/50 MHz. Margins are +0.015 ns setup and +0.044 ns hold under a proposed 2.50 ± 0.10 ns external parallel clock phase. The parent aereg4/route.dcp at 3 ns failed 76 output holds. Use python fpga/audit/peer.py fpga/build/vivado/aereg4/peer2500 fpga/build/vivado/aereg4/checked.json to verify both from the repository root. The summary is fpga/reports/audit/vivado-AE-peer.json.

All 92 Python tests, 34 benches, six-box simulations, FIFO induction, both strip equivalence checks, 2,500 wrapper cycles, FLEX 09 system check and 3,072 input guard flag cases passed. Offline handbook checks passed for 369 entries and 2,076 references. All eight Gray pointer skew checks passed. The 624 critical CDC entries trace to stored FIFO payload reads. Keep the warnings visible. Review two decoded async reset assertions, ten opposite-edge TDM alerts, control RAM, clock recovery and the proposed phase before physical use. No MTBF, analog or hardware certification.

Manual P48 is proposed per channel in the app. The FPGA guard holds digital sources and reports intent and confirmation from supervisor commands. It cannot measure voltage or drive switches. Independent hardware veto, actual feedback, secure command transport and physical adapters remain design tasks. Keep physical P48 off pending the connector rating review. Hardware validation is deferred by the user. No bitstream, programming or publishing. All work staged locally except this private handoff. Keep Python and heavy jobs sequential and low priority. The notes below are historical.

## Revision AB completed 17 December 2026

Routing and timing closure are complete for the three existing clock constraints. Run .\fpga\projects\vivado\build.ps1 -Run absp4 -Revision AB -Spread -Resume to verify the saved build. Preserve Y, Z, AA and AB checkpoints. See fpga/reports/audit/vivado-AB-routed.json and fpga/projects/vivado/README.md. All 79,434 nets routed with zero errors. Worst margins were +0.087 ns setup, +0.020 ns hold and +2.870 ns pulse width. USB flush release gained one core cycle. The AB stream tests, 34 benches, six-board runs, 88 Python tests and offline handbook checks passed. Local changes staged, no commit or push.

Board sign-off is pending. Review 1,176 CDC-1 and 27 CDC-10 findings, 131 lint warnings, 104 missing input and 80 missing output delays and 187 unassigned logical ports. No bitstream or programming. Keep Python and heavy tools sequential and low priority. Everything below is historical.

## Update 17 December 2026

AA is staged locally. It is the first fully routed native build, with 120,891 nets and zero route errors. Both AA placements and the successful route remain frozen under fpga/build/vivado/aa4 and aasp4. Use -Run aasp4 -Revision AA -Spread -Resume -Until report to verify. Preserve them along with Y and Z. The spread route took 17 h 26 min. Overall setup WNS −2.430 ns with 33,176 failing endpoints including six reset recovery checks. Hold +0.012 ns passed. See the AA reports and fpga/projects/vivado/README.md. All 86 Python tests, 34 Icarus benches, full lines, six formal checks, TX differential and handbook tests passed. The Git index holds AA including the Z evidence. No push or commit. Do not restage over this snapshot before validating a successor.

Goal loop is active. Continue toward 125 MHz timing closure with the clocks and functionality unchanged. Run one heavy process at a time with low priority and no parallel Python tests. Other projects may have independent Python workers. Preserve them. No bitstream, hardware, UI work or VM. Treat the rest of this note as history.

## Update 16 December 2026

The earlier resume plan below is historical. Revision Z has passed 84 Python tests, 34 Icarus benches, all nine six-board scenarios and the independent repeat, Yosys induction and the handbook checks. Only the three expected management RTL hashes differ. The local changes are staged, with no commit or push. Preserve the owner's work. Run one Python command at a time and keep heavy tools at below-normal priority.

Z is now the default. The temporary -Candidate switch is gone. Use -Revision Y with -Run y4 for Y replay and --revision Y for the Python exporter. The frozen z4 placement and inspection succeeded. See fpga/projects/vivado/README.md for the comparison. The 4-thread RuntimeOptimized route failed with Route 35-2 after 10 h 16 min, leaving 3,306 overlapping nodes and 3,482 nets with resource conflicts. No routed timing. Do not export it as routed. No jobs left running.

The failed_route.dcp and failed_route_status.rpt in fpga/build/vivado/z4 are diagnostic evidence. Keep them. Reopened status was identical. Local congestion.rpt and complexity.rpt are under fpga/build/resumeZ.8fI31I. Investigate the LINK and Ethernet datapaths in congested windows and the 6,804 failing setup paths starting at group/sync/running_reg. Use a fresh run for changes. No new route has been started.

## Prompt for the next agent

Continue the BETTY digital audio mixer project from the saved Windows workspace at `D:\Freelancer\PersonalProject\Digital-Audio-Mixer`. Start only when the owner asks you to resume. The owner requested an intentional stop during revision Z. Read this entire file, inspect `git status --short --branch`, `git diff`, untracked files and local run markers before starting anything. Keep the user's other changes and applications intact.

**Goal.** The native Windows Vivado migration is complete and published. Finish functional verification of the local revision Z, measure it against unchanged revision Y, and try routing the improved candidate. Report actual results, regressions and limitations. Keep the original ISE project, UCF, licensed VirtualBox VM and archived ISE builds available. Leave the VM off. Work from terminals with one BETTY implementation at a time. Keep the control UI and hardware selection out of this task.

**Important.** Work from this checkout or a copy including its uncommitted files. GitHub alone contains the migration, not the Z edits or the ignored build directory. Do not reset the worktree or overwrite Y. Use a new run name if any frozen input or completed stage script changes.

## Published baseline

- GitHub `SamuelCicuitStudio/Digital-Audio-Mixer`, branch `main`. The remote was verified at `1f0bdbe` after push. Its parent `0175849` is the unchanged Y RTL. Read [the build guide](fpga/projects/vivado/README.md), [architecture review](fpga/docs/FPGA-ARCHITECTURE-REVIEW.md), [validation report](fpga/docs/FPGA-VALIDATION-REPORT.md) and [Y evidence](fpga/reports/audit/vivado-Y.json).
- Vivado ML Standard 2025.2 build 6299465, Artix-7 `xc7a200tfbg484-2`, `betty_system`, 31 Verilog files from `fpga/simulation/system.f`. Four threads. Keep the three clocks at 125/50/50 MHz. Preserve all 12 independent mono strips, eight EQ bands per input, FLEX direction changes, six-board LINK, Ethernet chain access and local USB peer behavior. The USB interface in this top is a TDM boundary. A complete USB device stack remains outside this build.
- Y passed 81 Python checks, 34 Icarus benches and 11 trace comparisons. The six-board simulation passed nine Verilator scenarios at 48/96/192 kHz plus an independent Icarus repeat. The offline handbook passed its browser and diagram checks.
- Local `fpga/build/vivado/y4/` contains the inspection project, synthesis, optimization and placement checkpoints plus inspection reports. The first default routing attempt reported congestion (Route 35-447) and ended without a routed checkpoint. Its last 61,809 overlapping nodes are neither a net count nor a completion percentage. An eight-thread retry was stopped while loading placement. Neither attempt established routed timing.
- Y **placement estimates** show core setup WNS −1.520 ns, TNS −9,202.489 ns and 16,663 failing endpoints. Core hold WHS −0.153 ns with 288 failures. The overall groups differ. Y used 59,388 LUTs, 72,901 registers, 23,610 slices, 159.5 block RAM tiles and 251 DSPs. Command times for synthesis, optimization and placement were 714, 105 and 990 seconds.
- Of those core setup paths, 9,685 started at the elected ID, 3,765 at the active generation and 944 at the gateway phase counter. See `y4/place_core_max.tsv`, `place_core_max.rpt`, `place_hierarchy.rpt` and `place_fanout.rpt`. The worst path from elected ID to LINK PCM had 7.618 ns estimated wire delay out of 9.638 ns.
- No approved pin assignments, 104 missing input delays, 80 missing output delays. The independent-clock diagnostic flagged 1,200 CDC-1 and six CDC-10 findings. Review FIFO and reset crossings separately. Do not relax constraints, hide failures with false paths, reduce features, create a bitstream or program hardware.

## Local revision Z

The uncommitted changes below are intentional. Review them before doing more RTL work.

1. [system_group.v](fpga/rtl/betty_link/management/system_group.v) registers the coordinator comparison before the line map becomes ready, forwards a same-edge UID write and uses the map lease's existing `applied` pulse instead of comparing the previous 16-bit generation. Inactive links already clear the gateway.
2. [gateway.v](fpga/rtl/betty_link/management/gateway.v) registers the next LINK control window with the same boundaries and reset/tick behavior. [line_map.v](fpga/rtl/betty_link/management/line_map.v) adds a proof-only invariant. Proof code in all three files is guarded by `BETTY_CONTROL_PROOF`.
3. The new untracked [ownership.ys](fpga/audit/ownership.ys) is essential. Yosys 0.33 checked all four assertions after a reset edge and proved induction at length one. The successful log is `fpga/build/ownership-z.log`. These properties cover the modified decisions, not end-to-end audio equivalence. The earlier failure in the temporary harness omitted synchronization dependencies and was corrected in the current script.
4. [build.ps1](fpga/projects/vivado/build.ps1) adds explicit `-Candidate` for a separate RTL snapshot while keeping the source list and both constraints fixed. [vivado_baseline.py](fpga/audit/vivado_baseline.py) now supports `--revision Z` once validated regression evidence exists. It reproduced Y byte-for-byte from the frozen snapshot. [test_vivado.py](fpga/tests/regression/test_vivado.py) adds a baseline consistency check.

## Resume in this order

**Stop verified.** The Z Vivado process tree and Linux test group were stopped on request. Only the project stage has a completion marker. The regression log ends at `Building tb_gateway`. No new full-line result was collected. The separate negative-control checks finished and rejected all three deliberate errors (stale UID, ignored map application and late window). The changes and handoff remain local.

1. Confirm no previous BETTY jobs are active. Inspect `fpga/build/vivado/z4/*.sha256`, `*.out`, `*.err` and `synth.log`. At the stop request only `project.sha256` existed. The project opened and Vivado parsed the XDC during synthesis. No completed Z synthesis, placement, routing or timing result was available. The run targets `inspect` and does not automatically route. A partial stage starts over from its previous verified checkpoint.
2. Repeat the functional checks. The interrupted Linux simulation was under `/tmp/betty-controlZ.nkF3HV` in Ubuntu-24.04. Temporary files may vanish. Use a fresh snapshot of the current `fpga/` including `reference_models/`, `scripts/`, `tests/`, `audit/`, `rtl/`, `simulation/` and the prepared `build/vectors/`. Prefer Linux-local storage for speed. The ignored `fpga/build/run-z-sim.sh` was a one-off helper with an incomplete archive. Use the commands below instead. On this machine the tools are in the WSL user's cache.

```bash
# In fpga/ under Ubuntu-24.04
set -euo pipefail
export PATH=~/.cache/betty-tools/usr/bin:~/.cache/betty-s021/usr/bin:/usr/bin:/bin
export LD_LIBRARY_PATH=~/.cache/betty-tools/usr/lib/x86_64-linux-gnu
export YOSYS_DATDIR=~/.cache/betty-tools/usr/share/yosys
export VERILATOR_ROOT=~/.cache/betty-tools/usr/share/verilator
mkdir -p build
yosys -Q -s audit/ownership.ys >build/ownership-repeat.log
sha256sum $(find rtl simulation -type f \( -name '*.v' -o -name '*.f' \) | sort) scripts/{verify_all,verify,sim}.sh build/vectors/* >build/z.sources
bash scripts/verify_all.sh iverilog >build/z.log 2>&1
python3 audit/solo.py iverilog build/z.log build/z.sources build/regression-Z.json --simulation-inputs
bash audit/line.sh verilator | tee build/line-v.log
bash audit/line.sh iverilog 7 8 | tee build/line-i.log
python3 audit/line_report.py "$(awk 'NR==1 {print $4}' build/line-v.log)" "$(awk 'NR==1 {print $4}' build/line-i.log)" build/full-line-Z.json
```

3. Compare all bench results, vector digests and traces against [regression-Y.json](fpga/reports/audit/regression-Y.json) and [full-line-Y.json](fpga/reports/audit/full-line-Y.json). Only the three management RTL hashes should differ. Verify the results correspond to the Z snapshot before adding the new JSON files to `fpga/reports/audit/`. Preserve the historical Y reports.
4. **Known failing test.** On Z, 81 of 82 Python tests passed. `test_board_view.test_live_view` correctly rejected the changed hashes because [board_view.py](fpga/scripts/board_view.py) still reads Y evidence. After the Z evidence passes, update the viewer's evidence references and revision labels, regenerate its tracked output and rerun `python -m unittest discover -s tests/regression` from `fpga/`. Keep the digest checks. Check for other Y-only references that describe the current build. Do not relabel historical results.
5. Resume the saved build using the following PowerShell commands from the repository root. The second command is an optional read-only check in another terminal. The installed launcher is `D:\AMD\2025.2\Vivado\bin\vivado.bat`.

```powershell
.\fpga\projects\vivado\build.ps1 -Run z4 -Candidate -Resume -Threads 4 -Until inspect
.\fpga\projects\vivado\watch.ps1 -Run z4 -Once
```

If the run folder is absent, choose a fresh name and omit `-Resume`. If editing RTL, do the same. Once inspection and functional verification finish, run the following from `fpga/`.

```powershell
python audit/vivado_baseline.py build/vivado/z4 reports/audit/vivado-Z.json --revision Z
```

6. Compare like-for-like core setup and hold, total failing endpoints, worst data path, fanout, area, control sets, CDC and unconstrained coverage. Report regressions as well as gains. If Z is suitable, continue from the placed checkpoint using the same PowerShell command with `-Until report`. The current router uses `RuntimeOptimized`, unlike Y's interrupted default run. Keep post-route evidence separate with `--routed` and a different output name. Never infer a timing pass from placement or routing alone.
7. If adopting Z, make the normal launcher and docs select the validated revision while retaining Y replay. Update the handbook catalog for new evidence, stage only intended files before generating the handbook, then run `python scripts/build_handbook.py`, `python scripts/build_handbook.py --check`, `python scripts/handbook/tests/check.py` and `git diff --cached --check` from the repository root. Keep build outputs, local paths and this local handoff out of public commits. Report what is on GitHub versus local, and verify the remote hash after any authorized push.
