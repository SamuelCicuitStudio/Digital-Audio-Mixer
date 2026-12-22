# BETTY engineering handoff · 22 December 2026

## Current work

**Redesign in progress** · Follow the [current work order](hardware/WORK-PLAN.md) before editing any schematic. The [CORE controller](hardware/controller/README.md) carries the STM32 and FPGA on a removable two-array mezzanine above MAIN. Keep spare GPIO inactive. Terminate the six unused GTP receiver contacts on MAIN and leave spare TX and reference pairs open. The [two-port front](mechanical/board-fit.html#front) puts dedicated AC-only PCIe audio on the left and STM32 USB audio, PD and peripherals on the right. The [installed plug check](mechanical/board-fit.html#access) uses 21.5 mm socket spacing. Move RV1 and the W04 header from USB to HP. Recheck W08 contact side and the 26.5 mm audio pitch against both row projects. The C1 KiCad drawings remain the electrical comparison baseline until the new physical, firmware and FPGA contracts pass review.

**Single design** · Replace the previous build in place once the electrical projects pass review. Keep recovery copies outside the published tree. The active design uses two front ports, CORE on MAIN, a single switched IEC inlet and the same compact control messages over wired and wireless links.

**Current checks** · [Package and contact checks](hardware/controller/README.md) cover 709 balls and 600 mating sites. CORE takes 159 existing components including C353 and C758. Verify the connector escape and obtain assembly quotes before choosing the stackup. The [front access checks](mechanical/BOARD-FIT.md) cover plug envelopes. XLR and NETWORK seats still need mechanical review.

**Electrical projects** · The [CORE project](hardware/studio/CORE/README.md) is available for review. Run `python -B hardware/controller/netlist.py` to check the saved export. Verify both mating arrays in the revised MAIN before releasing the pair. Recheck the other six projects individually. Match the active pin maps, AC-only bridge supply enable and STM32 permissions. Never infer the bridge pinout or operating image from the community studies.

**Local TraceForge work** · While the upstream checkout is under development, use the isolated snapshot in `fpga/build/c2/tf30` for BETTY. Its local Python dependencies are in the copy. Keep the build directory intact. The TraceForge patch for overlapping rail and ground markings is staged separately in `fpga/build/c2/tf-power-fix`. Neither local folder belongs in the public repository.

## Published C1 baseline

**MAIN Ethernet** · [Pages 44–46](hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=44) use 1.8 V oscillators and explicit reset dividers. The [startup review](hardware/REVIEW.md#ethernet-startup) covers the 25 MHz input limits, three address-zero buses, FPGA leakage and verification conditions. The routed proof still holds the ports in reset. Leave all three G contacts isolated pending connector and magnetics review.

**MAIN I²C1** · U5 and U83 previously shared address 0x21. The [new AUX 01–06 drawing](hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=3) ties U83 pin 2 to 3V3 for 0x23. Only this pad changed nets. Keep U5 at 0x21, U84 at 0x22 and U82 at 0x20. Check [U40 and U85 separately](hardware/MAIN-POWER-REVIEW.md#i2c1-addresses-and-usb-startup). The [USB controller manual](https://www.ti.com/lit/ug/slvucr8b/slvucr8b.pdf#page=92) shows two possible 45 W contracts. The offline test requires confirmation for 15 V at 3 A and denies 20 V at 2.25 A. Keep GPIO0 and the input path disabled until the contract can be qualified before the STM32 starts.

**C1 baseline** · The [redesign sequence](hardware/WORK-PLAN.md) applies to new work. Fresh KiCad checks on all seven projects matched the published electrical assignments. All seven projects have updated native drawings, handoff PDFs and review files. The 74 sheets contain 1,650 parts and 7,212 terminal assignments. [MAIN sheets 35 and 48](hardware/MAIN-POWER-REVIEW.md#stm32-supervisor-supply) now agree with the STM32 LDO startup and the 910 Ω FPGA configuration pull-up. C772–C774 are unplaced. [MAIN sheets 36 and 53](hardware/MAIN-POWER-REVIEW.md#usb-controller-capacitance) show 330 pF on each CC leg, a 68 µF reservoir before U91 and a polarized 220 µF C687 at U5. D14 and U86 remain excluded. The USB-only study cannot establish the native bridge pairing. The 130-contact system audit found no stale or unmapped projects. USB U1, protected power, Ethernet G contacts, TOP/BOT J7 fit and incomplete placement remain open. Keep the MAIN project settings saved in KiCad.

The [role map](docs/architecture/RESPONSIBILITIES.md) and [protocol](protocol/README.md) describe the software boundary. STM32 Boot and Appli and the ESP32-C5 radio rebuilt successfully. The update policy, 60 MCU pins and 2,270 protocol vectors passed. Both SPIFFS images matched the 44 packaged Windows and Android assets. The [host reference inventory](third_party/host_transport/inventory.csv) verifies 442 upstream files. The [Infineon archive](third_party/VD-USB-THUNDERBOLT-REF/README.md) restored all 28 files from GitHub. The new route retains all MAIN pin assignments. The schematic publication pass is complete. Resolve the electrical holds in the work plan before firmware or application feature work. Leave PCB density, placement and routing to Samuel.

**PCIe receiver verification** · The updated FPGA rejects malformed playback padding. Simulations checked 192 padding faults, four further framing errors and 768 frames through repeated FIFO wraps. Windows fixtures and SPI grant states remained identical. Fresh synthesis passed. Incremental placement failed with Place 46-13. Fresh placement and routing from the matching synthesis checkpoint passed with the original constraints. Keep physical release on hold.

The [integrated FPGA](fpga/docs/LIVE-C1.md#current-combined-build) passed the Vivado 2025.2 route and timing checks at 125 MHz. All 131,803 routable nets connected. Worst setup slack was +0.021 ns and hold was +0.033 ns. The 96 LVCMOS18 pins and six dedicated GTP pins match MAIN. Review the two critical generated PCIe clock crossings, reset logic and external delay coverage before release. LINK, NETWORK and the RAM PHY are parked. The local routed checkpoint is `fpga/build/pcm7/route.dcp`. Verify with `python -B fpga/audit/live_c1.py`. No bitstream was generated or loaded. Keep heavy work sequential.

Edit the mixer once in [control-ui](control-ui/README.md). The [shared Flutter project](software/BETTY-Control/README.md) hosts the generated web files. [Portable sessions](docs/architecture/SESSIONS.md) work in the simulator. U88 persistence and real control are open. The Windows Flutter release passed its hidden startup test. [BETTY Audio](software/BETTY-Audio/README.md#windows-audio-backends) passes 11 standalone and 14 integrated checks. The Windows WASAPI worker uses simulated audio clients in tests. Winsock uses local loopback. The PCIe transfer tests replay RTL vectors and check reordered completions, cancellation and a stale active flag after STM32 withdrawal. No hardware audio, installable driver or ASIO support has been verified.

## MAIN and USB in KiCad

Open the [schematic review](hardware/README.md#main-and-usb-review) for both projects. Start with MAIN sheets 42, 47 and 49–51 and the single USB sheet. Cross-probe W08 in the [placement viewer](hardware/studio/placement.html) and compare the GTP supply pads in the [model viewer](hardware/studio/models.html). The board and enclosure share H2 at PCB (139.3, 80) mm. The 87.4 mm W13 guide passes below NET, outside the right edge of MAIN and then underneath. Verify the 0.45 mm nominal clearance from W08 to P2.

The exported netlists match the FPGA synthesis pin report and the STM32 pin configuration. USB U1 on C1 is a held 16-signal JHL8440 study. **The next board study uses ASM2464PDX.** Its 100 MHz output requires a change to MAIN. Use the [seven-signal comparison](hardware/source/ASM2464PDX-review.csv) for review only. The [front review](hardware/USB-REVIEW.md) identifies ten intentionally open port connections and the six wired lane and clock signals. Hold PERST# low and leave U95 unpopulated. The router still needs the complete supplier design, power and management paths, clocks, reset and a verified footprint. The boards are unrouted.

## New transport and front panel review

Start with the [software feature freeze](docs/architecture/WINDOWS-AUDIO.md) and [Windows x64 tests](software/README.md). USB and native serve one unit. NETWORK serves a group. The DAW must remain operational with the console closed.

Read the [host transport proposal](docs/architecture/HOST-TRANSPORT.md) before changing MAIN. The two-port decision supersedes the single-port study. The native device port requires local AC. Only the STM32 port accepts PD input and supports AC-powered charging or peripherals. Keep USB 2.0 on STM32 and Ethernet independent. The combined design synthesized in Vivado and the live mixer passed the simulated SPI and DMA handover. Use the [current ABI](docs/architecture/HOST-TRANSPORT.md#driver-and-supervisor-contract). No controller pairing, native PD threshold or driver is approved. C1 limits below stay in place.

Open the [front view](mechanical/board-fit.html#front) for the RGB colour preview. W14 runs directly to MAIN. [Panel and lead checks](mechanical/BOARD-FIT.md#status-and-w14) cover the mechanical reserve. U2 F12 / PA8 is assigned. Keep TIM1 inactive until the LED waveform, DMA and level translation are proven. Select the pixel.

## Review order for C1

**Live mixer first** · Read [the live implementation and PCIe integration](fpga/docs/LIVE-C1.md) and its [MAIN handoff](fpga/docs/LIVE-C1.md#main-schematic-handoff). MAIN keeps house audio on U33 OUT5/6. OUT7/8 feed U244/U245, U243 and the PHONES jack. Check the [separate requests and shared veto](hardware/MAIN-POWER-REVIEW.md#house-and-private-listening) before implementing the firmware sequence. Check U15, U10, U40–U43 and the two SAI clock directions. The local mixer uses internal effects RAM. External memory and the three physical networking interfaces remain disabled in this build.

**Keep mechanical relays out of the audio path.** [U313 through U423](hardware/MAIN-POWER-REVIEW.md#solid-state-flex-switching) select line or dual-mono headphone drive. Check VP, VN and exposed pad routing, off-state protection, pump noise and load limits. Keep SEL and ARM low at startup. U117 through U227 are PhotoMOS switches for the DC phantom feed.

Begin with [the feature list](docs/FEATURES.md), [the USB-to-P48 walkthrough](hardware/MAIN-POWER-REVIEW.md) and [the MAIN review brief](hardware/MAIN-REVIEW-PROMPT.md). One qualified PD input must support every valid FLEX split including twelve P48 inputs. USB-only LINK and USB output are inhibited. The source rating and hardware remain open. Keep the switched IEC mock-up unpowered.

The [pin register](firmware/stm32/pins/pin-evidence.csv) separates assignment, build coverage and hardware evidence. Boot, Appli and ESP-IDF 5.5.1 build separately. The [C1 FPGA diagnostic](fpga/projects/vivado/c1_pins.tcl) routed all 95 fabric ports with the reviewed bank and ball assignments. It leaves the physical outputs disabled. Product audio, networking, memory timing and final pin approval still require separate review. Keep the existing CubeMX project under firmware/stm32/BETTY.

Use [the component register](hardware/studio/3dmodels/placements.csv) to check the clock, controller and private cue positions on MAIN. The two THN converters still need space. Preserve the KiCad layout of Front_R_Cable when regenerating MAIN. Check the new native export against the Studio netlist before publication.

## C1 power and cooling review

[Start with the PD decision](docs/architecture/USB-POWER.md). 20 V / 3 A targets full local operation. At 15 V / 3 A, confirm limited mode for up to four powered FLEX positions total across P48 and mono headphone AUX. Hold all other contracts, including 20 V / 2.25 A. LINK and USB export require local AC. W08 is signal-only. W13 carries VBUS. D14 and U86 stay out. No approved U85 image exists.

Start with [the power drawing](docs/architecture/visuals/31-power-map.svg), [rear panel](mechanical/board-fit.html#ac), [supply bay](mechanical/board-fit.html#bay) and [schematic gallery](hardware/studio/index.html). C1 uses six custom boards, a purchased RPS-65-24 and one SCHURTER KEB2 4302.2002 switched C14 candidate. Each linked mixer requires its own AC cord. No mains distribution between mixers. Keep the mock-up unpowered.

[MAIN](hardware/studio/MAIN/BETTY-MAIN.kicad_pro) has 62 sheets. Read U2 on 35, STATUS on 42, the host interface on 49–51 and cooling on 56. The [RPS assembly](hardware/studio/RPS/BETTY-RPS.kicad_pro) documents the purchased supply and W09. The [rear inlet](mechanical/board-fit.html#ac) is a fit study. No mains wiring is released. The STM32 reads U82 P14, the 5 V exhaust tachometer and the inlet probe. Its full-speed command is independent of the proof of airflow. USB power paths and firmware grants stay disabled. [Firmware build instructions](firmware/README.md#cooling-and-admission) cover the pin map, separate images and host tests. Keep one low-priority Python job active at a time.

The [review register](hardware/REVIEW.md) tracks the remaining prototype work. Review the nine provisional power footprints, three shield contacts, USB harness rating and DC monitors before releasing MAIN. Prove tolerance, retention and safety independently. The placement study contains no copper routing. The following entries describe earlier revisions only.

## Historical record through 18 December

## 18 December 2026 · B2 schematic redraw

Open hardware/navigator.html and hardware/CABLES.md. Nine active boards. MAIN has 55 sheets. TOP, BOT, USB, LINK, NET, VOL, HP and PWR each have one sheet. RF now uses a direct U.FL to bulkhead lead W10 on U3. The original mechanical WiFi blank is historical. Use hardware/tools/draw.py with the sibling TraceForge Studio environment for the native drawings. Work serially at idle priority. The previous diagrams were archived locally under fpga/build/sheets-before-redraw. Keep the nine PCB layouts unchanged.

## 18 December 2026 · TraceForge board projects B

Baseline d7b6dfe pushed before hardware work. Review hardware/index.html and hardware/README.md. Ten projects, 66 schematic pages, no placement or routing. MAIN adds E22 FRAME_SRC and handles both passive rows. Use hardware/harness.csv and hardware/BETTY-MAIN/design-notes.md. Resolve hardware/pending.csv, clock boot, RTL, magnetics, thermal and power reviews before layout. The isolated DC interface is the PWR boundary. No hardware work. Keep processes serial at idle priority. See hardware/tools/README.md before regenerating.

## 18 December 2026 · Physical board proposal A

Open DOCUMENTATION.html → Start here → Start the BETTY board schematics. Source docs/architecture/BOARD-HANDOFF.md. Preserve AE as a regression target only. The user wants separate board shapes and interface review before schematic design in TraceForge. No external FPGA RAM, 1.8 V banks. The 89 allocated positions in fpga/contracts/physical-pins.csv are a proposed alternative to the 187-signal wrapper and 112-pad study. Adapter RTL, product placement, routing, CDC and timing remain open. No hardware work.

Run one low-priority process at a time. The routed peer audit reproduced identically. audio_clean passed both TDM rates under estimated external budgets. Read fpga/reports/audit/vivado-AE-audio.json. 48 kHz first. 96 requires clock tolerance and phase closure. 41 MCU mux positions checked with CubeMX 6.13.0. Preserve the independent inhibit. P48 and jack magnetics remain held. Electrical design and component qualification are incomplete.

electronics/outlines has 10 1.6 mm envelopes. electronics/sheets has 11 separate Studio drafts, each J1 Main to J2 carrier, logical contacts only. Reviewed local run fpga/build/signals. Start with JLEVEL. Do not synchronise abstract interface symbols to blanks or overwrite working boards with prepare.py --write. Check using python -B electronics/prepare.py then python -B electronics/check.py signals. No changes to sibling TraceForgerouter.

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
7. If adopting Z, make the normal launcher and docs select the validated revision while retaining Y replay. Update the handbook catalog for new evidence, stage only intended files before generating the handbook, then run `python tools/build_handbook.py`, `python tools/build_handbook.py --check`, `python tools/handbook/tests/check.py` and `git diff --cached --check` from the repository root. Keep build outputs, local paths and this local handoff out of public commits. Report what is on GitHub versus local, and verify the remote hash after any authorized push.
