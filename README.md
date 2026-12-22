# BETTY · Modular digital mixer for live sound

**22 December redesign** · [CORE](hardware/controller/README.md) puts the FPGA and STM32 above the MAIN carrier. In the [front view](mechanical/board-fit.html#front), the left socket is for native PCIe audio with AC and the right socket handles USB audio, PD and accessories. See the [verification order](hardware/WORK-PLAN.md). The current KiCad projects are the baseline for this design.

**Twelve reversible analog sockets, a dedicated stereo house mix and tablet control.** BETTY is designed to let a small band run the room and its own monitors from one compact mixer. The first show we are testing uses eight inputs, four independent mono monitor mixes and stereo USB playback.

[![BETTY BTY-12 enclosure with twelve FLEX connectors, two Main outputs, PHONES and USB-C](mechanical/fit-view.png)](mechanical/board-fit.html)

[Live sound guide · FR + EN](DOCUMENTATION-FR-EN-WIFI.pdf) · [Feature list](docs/FEATURES.md) · [Firmware](firmware/README.md) · [Windows software and drivers](software/README.md) · [Current FPGA build](fpga/docs/LIVE-C1.md) · [Hardware review order](hardware/WORK-PLAN.md) · [Electrical issues](hardware/REVIEW.md) · [3D enclosure](mechanical/board-fit.html) · [Engineering handbook](DOCUMENTATION.html)

**Current stage** · The [assembly](mechanical/board-fit.html#access) has two front USB-C ports and a [removable CORE board](hardware/controller/README.md) above MAIN. The [electrical redesign](hardware/WORK-PLAN.md) starts with CORE and MAIN and covers seven custom boards plus the purchased supply assembly. The [C1 drawings](hardware/studio/index.html) still describe the pre-split electrical design. The combined 125 MHz FPGA design with PCIe passed routed timing. Clock crossings, reset, external timing and the Thunderbolt bridge remain under review.

Explore the console and 3D model without a mixer. [Download the repository ZIP](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/archive/refs/heads/main.zip), extract it and open `DOCUMENTATION.html` or `control-ui/index.html` locally.

## Mix from a tablet

The drummer wants more bass. Select the drummer’s AUX mix, raise the bass send and leave the audience mix unchanged. The tablet preview shows device selection on the left and the drummer’s mix on the right.

[![Tablet discovery and the pre-fader drum mix with separate sends for vocal, guitar, keys and bass](control-ui/assets/previews/tablet-guide.png)](control-ui/README.md)

[BETTY Control](docs/architecture/BETTY-CONTROL.md) uses one [Flutter project](software/BETTY-Control/README.md) for installed Windows, Android and Apple apps. The same HTML, CSS and JavaScript mixer files will ship inside BETTY for local browser access. Windows and Android builds package the same console with the BETTY launcher logo. The [v1 control protocol](protocol/README.md) uses compact Protobuf commands and shared binary session records over Wi-Fi, Ethernet and USB management. [BETTY Audio](software/BETTY-Audio/README.md#windows-audio-backends) builds separately with a WASAPI worker, Ethernet transport, PCIe period adapter and diagnostic tool. ASIO and the installable PCIe driver are pending. [Session files](docs/architecture/SESSIONS.md) can be exported and imported in the browser. The simulator stores compact records. On-mixer persistence is planned.

[Who does what in BETTY](docs/architecture/RESPONSIBILITIES.md) explains how the two firmware projects, both software products and the FPGA exchange commands, audio and sessions.

The planned iPad and Android tablet workflow works through BETTY’s own hotspot or a venue network. Open a browser or use **Find BETTY** in an installed app. Wi-Fi carries control and meters. Audio stays on the wired paths. The [console preview](control-ui/index.html) uses simulated devices and meters. The [Windows desktop preview](software/BETTY-Control/tools/windows-preview/README.md) runs the same simulated mixer. Live pairing, device control and Apple builds remain in development.

[Try the EQ](docs/architecture/channel-eq.html) · [Listen to digital routing examples](fpga/docs/HEAR-THE-MIXER.md) · [Try linked profiles](control-ui/README.md#try-two-profiles-on-this-computer) · [Save a scene](control-ui/README.md#save-a-linked-show)

## What passed in simulation

[![Stage patch with eight inputs, stereo USB, four independent monitor mixes, protected Main L/R and a private cue](fpga/reports/audit/live-c1.svg)](fpga/docs/LIVE-C1.md)

| Soundcheck task | Current evidence | Next decision |
| --- | --- | --- |
| Run an eight-input band with four monitors | RTL tests raise bass for the drummer alone, then mute the house without changing any monitor. The patch uses 68 of 86 gain terms. | A dense 12-source rack mix into 14 destinations needs 168 terms. Show routing limits before recall. |
| Hear a channel privately | The FPGA simulation checks PFL, AFL and stereo Main. [MAIN sheets 31–33](hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=31) now carry a dedicated stereo cue from U33 OUT7/8 to PHONES. | Implement silent startup and independent enables in firmware. Verify the slot map, output level, mute and protection on hardware. |
| Ring out two stage monitors | Two FPGA meters identify a rising 1 kHz test tone and ignore a steady one. A musical crescendo can still trigger a suggestion. | Let the engineer confirm and undo narrow cuts. Keep automatic cuts off. |
| Add delay and reverb | The local stereo delay and eight room taps finish in 57 core clocks. Internal RAM keeps the dry mix independent of U6. | Listen to real instruments and confirm levels, tails and timing on hardware. |

**FPGA routing complete. Timing remains open.** The [live mixer and native PCIe endpoint](fpga/docs/LIVE-C1.md) use 67,806 LUTs, 235 of 365 RAM tiles, 312 of 740 DSPs, one transceiver and one PCIe block at synthesis. The build checks 96 application I/Os and six dedicated balls. Ethernet and LINK are tested in simulation. Their physical interfaces remain parked. The 8 MiB external RAM stays reserved for expansion.

[FPGA processing inventory](fpga/docs/FEATURES.md) · [Benchmarks and listening checks](fpga/docs/LIVE-SOUND.md#repeat-the-checks) · [Third-party mixer references](third_party/live_audio/README.md) · [Physical pin map](fpga/contracts/physical-pins.csv)

## Inside the mixer

[![Seven boards with the lid removed. MAIN connects to the two FLEX boards, headphone, Ethernet and USB boards beside the separate 24 V supply.](mechanical/board-view.png)](mechanical/board-fit.html)

The [interactive assembly](mechanical/board-fit.html#inside) and the panel views below use the same geometry and artwork. The mechanical study places **seven custom PCBs** around a purchased RPS-65-24 supply. [Check both cables plugged in](mechanical/board-fit.html#access). The knob and headphone jack share HP below the USB shelf. The RF jack mounts to the case. The rear panel has one switched IEC inlet. Each linked mixer has its own AC cord.

[Open MAIN in TraceForge](hardware/studio/MAIN/index.html) · [Full schematic PDF](hardware/studio/MAIN/handoff/BETTY-MAIN.pdf) · [Board roles and schematics](hardware/README.md) · [Schematic gallery](hardware/studio/index.html) · [PCB placement and stackups](hardware/PCB.md) · [Harness](hardware/studio/harness.csv) · [Firmware](firmware/README.md) · [Board handoff](docs/architecture/BOARD-HANDOFF.md) · [Electrical review](hardware/REVIEW.md)

## Design status · 20 December 2026

Keep the prototype unpowered. The PCB files are placement studies. Routing, hardware tests and safety approval remain open.

| Feature | What you can inspect now | What remains |
| --- | --- | --- |
| Twelve mono AUX mixes | In [the console](control-ui/index.html), open **Routing → AUX mixes → Line**. Choose headphones to hear the same mix in both ears in local Player. The [FPGA preview](fpga/experiments/aux_phones/README.md) adds separate trim, mute and digital peak limiting per FLEX output. | Each mix has separate tip and ring drivers with [solid-state switching](hardware/MAIN-POWER-REVIEW.md#solid-state-flex-switching). Use external headphone amplifiers until protection and load tests pass. |
| USB-C power targets | [20 V / 3 A full local or confirmed 15 V / 3 A limited](docs/architecture/USB-POWER.md). Limited operation shares four powered FLEX positions between P48 and mono headphone AUX. Other contracts hold. C1 power hardware is inhibited. |
| Phantom power | [MAIN protection and distribution](hardware/studio/MAIN/handoff/BETTY-MAIN.pdf) and [12 XLR feed circuits](hardware/README.md#xlr-phantom-path). The console previews mic-only requests. | Keep P48 off pending voltage protection, discharge sensing, connector qualification and control firmware. |
| Standalone and rack power | [Single switched IEC inlet](mechanical/board-fit.html#ac) and [RPS-65-24 supply bay](mechanical/board-fit.html#bay). Use one standard C13 power cord per mixer. | Each rack unit needs its own AC connection. Protective earthing, insulation, cooling and wiring await review. |
| USB-C | [Compare PC audio, bus power and charging](docs/architecture/power-modes.html). A linked rack needs AC for each mixer. | One qualified PD charger can power one local mixer in the design. AC allows charging or hosting a drive, MIDI or compatible audio device. W08 data, W13 power and USB drivers need qualification. |
| FPGA expansion | [8 MiB HyperRAM](fpga/docs/MEMORY-ARCHITECTURE.md#c1-external-memory-on-main) is on MAIN with twelve reserved FPGA signals. | Word and burst tests pass in simulation. The physical memory interface, board timing and full integration remain open. |
| Updates | In Join network or Hybrid mode, check online for releases. For offline use download one signed file on your phone or computer. Join BETTY’s own Wi-Fi and select the file, or use a USB drive with local AC. Choose a compatible STM32, FPGA or radio release. | Policy tests and memory allocation only. Boot, upload, authentication, installation and rollback need implementation. |

A 12-output patch leaves no local FLEX inputs. Each output needs a playback or linked source. Main L/R stays separate. The number of independently weighted sends depends on the route budget.

## Two computer ports, one local audio stream

**The current boards cannot run [native Thunderbolt audio](docs/architecture/HOST-TRANSPORT.md).** The next design separates an **AC-only Thunderbolt device port** from **USB / PD** on the STM32. The latter targets USB 2.0 HS, mixer power from a qualified PD source and AC-powered charging or accessory hosting. The fit model shows both sockets. The C1 electrical drawings still show one. The FPGA now includes PCIe DMA. The [combined 125 MHz build](fpga/docs/LIVE-C1.md#current-combined-build) routed all 131,803 nets and met the modeled timing constraints with +0.021 ns setup and +0.033 ns hold slack. All 102 FPGA contacts match MAIN. Generated IP and external timing still need review. The live mixer passed simulated selection and loss tests. The [Windows tests](software/README.md) check audio formats, Ethernet loopback and the STM32 session against simulated FPGA traffic. NETWORK remains the rack audio path. The next design uses the [ASMedia ASM2464PDX as its bridge candidate](hardware/USB-REVIEW.md). The published C1 drawing still shows the held Intel study. USB U1 has no lands, and MAIN holds PCIe in reset. The [front port review](hardware/USB-REVIEW.md) explains the ten open contacts, power, reset and firmware requirements. Native OS drivers and physical testing remain open. A Thunderbolt logo alone cannot guarantee enough power.

The [front model](mechanical/front-view.png) now has one dimmable RGB STATUS lamp beside WI-FI. Its [three-wire lead](mechanical/BOARD-FIT.md#status-and-w14) goes to MAIN without a separate board. STM32 PA8 drives the proposed U92 buffer and J114 header. LED timing and the pixel order code remain open.

## Connect a show

| Connection | Use |
| --- | --- |
| **USB-C** on the front | Local UAC2 audio over USB 2.0 High-Speed or, with AC, stereo WAV recording and playback on a flash drive. In a group, only the box serving the PC offers local USB audio. [How both devices appear](docs/architecture/LINKED-MIXERS.md#when-both-cables-are-connected). |
| **NETWORK** on the front | One Gigabit Ethernet cable for computer audio, control, configuration and discovery. The planned BETTY Virtual Soundcard presents the group to the DAW. |
| **LINK A / B** on the rear | Synchronised audio and timing between adjacent units. Connect B to the next A. Connect the PC to NETWORK on any member of a locked chain. |
| **WIFI SETUP** on the rear | Recessed SW1 on MAIN. Release after 5 seconds for the protected hotspot or 15 seconds for network defaults. Mixer settings stay intact. |
| **Wired management** | Target USB-C network control alongside UAC2 on compatible computers, or use NETWORK. Only a connected wired administrator can select Wired only. |
| **WI-FI** on the front | [Standalone, Join network, Hybrid or Wired only](docs/decisions/ADR-005.md#wireless-operating-contract). Control, meters and authorized updates. No audio over Wi-Fi. |
| **Rear power** | [One IEC C14 and local AC rocker](mechanical/board-fit.html#ac). The LINK cables carry audio and timing. [Power and service](docs/research/POWER.md#local-power-and-service). Keep the prototype unpowered. |

[![Front panel with twelve FLEX sockets and fixed MAIN L and MAIN R](mechanical/front-view.png)](docs/architecture/visuals/02-front.svg)

## Patch the stage from the front

Every numbered socket accepts XLR or 6.35 mm TRS. Choose one direction per socket in software. Choose eight inputs and four outputs, six of each, or another split. The front PHONES jack is for the engineer’s choice of Main L/R or a private listen. Send wired AUX mixes to the band.

The **two fixed Main XLRs** stay available with all twelve FLEX sockets set to inputs. Six units have 72 FLEX positions and 12 dedicated Main outputs.

[Plan a patch](docs/architecture/patch-planner.html) · [Calculate bandwidth](docs/architecture/bandwidth.html) · [Check cable types](docs/architecture/PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h)

## Audio targets

- **24-bit audio at 96 kHz** with a local analog-to-analog latency target of **≤250 µs**. Use 32-bit transport slots. Assess a 150 µs local stretch goal and ≤300 µs remote path separately.
- At 96 kHz a six-unit patch with six inputs and six outputs per unit carries **36 capture and 36 playback channels**, consuming **110.592 Mbit/s each way** before overhead. [Explore the channel map](docs/architecture/LINKED-MIXERS.md).
- Target native USB Audio Class 2 drivers for local use. Build BETTY Control separately from the audio drivers. Target one ASIO selector for local USB, native PCIe and the Ethernet soundcard. [Read the driver plan](docs/decisions/ADR-004.md).

These are engineering targets. The controller, network protocol, PC software, charging output and end-to-end performance still need hardware validation.

## Chassis and expansion

The body measures **238 × 80 × 140 mm** in the fit study. Feet, handles and LINK flanges bring the detailed model to **278 × 83 × 177.25 mm** before plugs and antenna. Allow one box per 2U tray. [Inspect the board and fan layout](mechanical/PACKAGING.md).

[![Rear LINK A, LINK B, single IEC inlet and local rocker](mechanical/rear-view.png)](docs/architecture/visuals/03-rear.svg)

Download the HTML files and open them locally for interactive use. Choose **Lid** to inspect the pressed logo or **PCB plan** for internal clearances.

[Enclosure, artwork and seven boards in 3D](mechanical/board-fit.html) · [Mixer STEP](mechanical/board-fit.step) · [Blank enclosure STEP](mechanical/ucs-case-study.step) · [Panel stickers](mechanical/labels/Betty-labels-A4.pdf) · [A4 fit sheets](docs/architecture/visuals/mockup-a4.pdf)

## Follow development

[Product guide](docs/architecture/PRODUCT-CONCEPT.md) · [Current progress](docs/progress/STATUS.md) · [FPGA work](docs/progress/FPGA-NEXT.md) · [Control architecture](docs/architecture/CONTROL-PLAN.md) · [Mechanical drawings](docs/architecture/visuals/README.md) · [Panel artwork](mechanical/labels/README.md)

The project publishes [design decisions](docs/decisions/README.md), [engineering research](docs/research/README.md) and a [test plan](docs/validation/TEST-PLAN.md) for readers. Outside contributions are currently closed. Start with the [project charter](PROJECT.md) or [current requirements](docs/REQUIREMENTS.md).

## License

© 2026 Samuel Tshibangu. You may study, modify, share and use the project's original work, including commercially. You may build and sell boards, kits and finished mixers. The project licenses let you keep your modifications private.

| Material | License | When distributing |
| --- | --- | --- |
| Industrial design, enclosure CAD, mechanical drawings, schematics, PCB layouts, manufacturing files and FPGA designs | [CERN-OHL-P 2.0](LICENSES/CERN-OHL-P-2.0.txt) | Keep applicable notices. Date and describe changes to shared design files. Give product recipients access to applicable notices. |
| Firmware, drivers, applications, services and build tools | [MIT](LICENSES/MIT.txt) | Include the copyright and permission notices with copies or substantial portions. |
| Handbook, research, manuals and explanatory diagrams | [CC BY 4.0](LICENSES/CC-BY-4.0.txt) | Credit the author, link to the source and license, and indicate changes. |

See the [license guide](LICENSE) for scope. A finished unit can include parts under several licenses. Third-party components and materials keep their own terms.

Example credit for a translated chapter

> Translated from [Digital Audio Mixer](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer) © 2026 Samuel Tshibangu, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
