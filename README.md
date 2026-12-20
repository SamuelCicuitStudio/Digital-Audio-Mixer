[![Betty logo with three colored faders and the BETTY wordmark](mechanical/labels/Betty-banner.png)](mechanical/labels/README.md)

# BETTY · Modular digital audio system

**[Guide de scène / Live sound guide · FR + EN](DOCUMENTATION-FR-EN-WIFI.pdf)** · [Rear power](mechanical/board-fit.html#ac) · [Power bay cutaway](mechanical/board-fit.html#bay) · [Desk and rack power diagram](docs/architecture/visuals/31-power-map.svg)

**[C1 · Explore all six boards in 3D](mechanical/board-fit.html)** · [Dimensions and connector placement](mechanical/BOARD-FIT.md) · [Mechanical STEP](mechanical/board-fit.step)

**[C1 · Six TraceForge schematic projects](hardware/README.md)** · [Open the schematic gallery](hardware/studio/index.html) · [PCB placement and stackups](hardware/PCB.md) · [Cable contacts](hardware/studio/harness.csv) · [Electrical review](hardware/REVIEW.md) · [STM32 cooling and power checks](firmware/README.md#cooling-and-admission)

**[Review the board interfaces](docs/architecture/BOARD-HANDOFF.md)** · **[FPGA build status and next steps](docs/progress/FPGA-NEXT.md)** · [Control architecture](docs/architecture/CONTROL-PLAN.md) · [Parallel prototype pins](fpga/constraints/vivado/prototype.csv)

**[Open the engineering handbook](DOCUMENTATION.html)** · [Markdown index](docs/README.md) · [Roadmap](docs/ROADMAP.md) · [Current progress](docs/progress/STATUS.md)

For the interactive edition, download the [repository ZIP](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/archive/refs/heads/main.zip), extract it and open `DOCUMENTATION.html` at the top level. Select **Architecture** to follow audio, control and clock paths. Choose **Read section** for the matching engineering notes. The console, 3D enclosure and board explorer also run offline. On GitHub, use the [signal path index](docs/architecture/SYSTEM.md#follow-a-signal) to read the diagrams directly.

**Samuel Circuit Studio · BTY-12 · FPGA development and mechanical concept**

BETTY is a compact mixer for live sound engineers. Patch twelve flexible analog sockets on one unit or connect up to six units for **72 FLEX sockets**. The design puts real-time audio on one **Artix-7 XC7A200T-2FBG484I** per unit. The [browser console](control-ui/README.md) runs offline for review. [Agreed features and current limits](docs/FEATURES.md) · [Offline updates](docs/architecture/OFFLINE-UPDATES.md) · [Controller firmware](firmware/README.md).

## Mix from a tablet

Take an **iPad or Android tablet** into the room. Join BETTY’s protected hotspot, even at a venue with no router or Internet. Open the local console in a browser, or launch the installed BETTY app and tap **Find BETTY**. Choose the mixer by name and unit ID, connect and sign in. On a shared network the same app can find the stage rack and monitor desk separately.

![Two tablet views showing mixer discovery and a drummer’s independent monitor mix](control-ui/assets/previews/tablet-guide.png)

The planned apps for **Android phones and tablets, iPhone, iPad, Windows and macOS** carry their own controls, artwork and fonts. They open without a browser. In either interface an engineer can adjust the room mix and musicians can control their assigned sends. Wi-Fi carries commands and meters. Audio stays on the mixer and its wired connections.

**Available for review** · The touch interface and discovery demonstration use simulated devices. Installed application packages, real discovery, pairing and live control still require integration.

[![BETTY landscape EQ editor with a blue demo spectrum under the filter curve](control-ui/assets/previews/phone-eq.png)](control-ui/README.md)

**Try the mixer.** Download the repository and open [control-ui/index.html](control-ui/index.html) in a browser. Each BETTY starts with eight FLEX inputs, four FLEX outputs and a separate Main L/R pair. [Test a selected output](control-ui/README.md#play-a-track) or [try two linked profiles](control-ui/README.md#try-two-profiles-on-this-computer) and [recall a named scene](control-ui/README.md#save-a-linked-show) with the optional local gateway. The [feature review](control-ui/FEATURES.md) distinguishes the offline controls from the FPGA implementation.

**FPGA validation in progress.** Six simulated mixers have exchanged audio at 48, 96 and 192 kHz. The first complete FPGA route missed its timing target. Hardware selection is on hold.

[Measured results](fpga/docs/FPGA-VALIDATION-REPORT.md#engineering-dashboard) · [Engineering audit](fpga/docs/FPGA-ENGINEERING-AUDIT.md#review-index) · [System wiring and signal guide](fpga/docs/FPGA-INTERCONNECT.md) · [Interactive FPGA map](fpga/board-ui/README.md) · [Hardware criteria](fpga/docs/PHASE-9-RESULTS.md) · [Build the Verilog project](fpga/README.md) · [FPGA specification](fpga/docs/FPGA-ARCHITECTURE.md)

[![BETTY fit study showing the pressed lid, one Wi-Fi connection, NETWORK and two rows of FLEX sockets](mechanical/fit-view.png)](mechanical/README.md)

[Handbook](docs/README.md) · [Product guide](docs/architecture/PRODUCT-CONCEPT.md) · [Drawings](docs/architecture/visuals/README.md) · [Roadmap](docs/ROADMAP.md) · [Progress](docs/progress/STATUS.md)

## Design status · 19 December 2026

This is a design and simulation repository. Keep the prototype unpowered. The six PCB projects are placement studies. Routing, hardware tests and safety approval remain open.

| Feature | What you can inspect now | What remains |
| --- | --- | --- |
| Twelve mono AUX mixes | In [the console](control-ui/index.html), open **Routing → AUX mixes → Line**. Choose headphones to hear the same mix in both ears in local Player. The [FPGA preview](fpga/experiments/aux_phones/README.md) adds separate trim, mute and digital peak limiting per FLEX output. | MAIN now proposes two separate driver outputs per mono mix. Use an external headphone amplifier pending protection and load tests. The front PHONES jack follows stereo Main. |
| Phantom power | [MAIN protection and distribution](hardware/studio/MAIN/handoff/BETTY-MAIN.pdf) and [12 XLR feed circuits](hardware/README.md#xlr-phantom-path). The console previews mic-only requests. | Keep P48 off pending voltage protection, discharge sensing, connector qualification and control firmware. |
| Standalone and rack power | [Rear AC options](mechanical/board-fit.html#ac) and the [compact supply bay](mechanical/board-fit.html#bay) share one mechanical model. The [RPS-65-24 study](docs/research/POWER.md#power-bay-selection) uses one purchased board on an open carrier. The desk cord and removable rack dock occupy the same switched C14. | The rocker controls one mixer. Rack OUT may stay live. Input exclusion, insulation, protection and chain rating require independent review. |
| USB-C | [Compare PC audio, bus power and charging](docs/architecture/power-modes.html). A linked rack needs AC for each mixer. | One qualified PD charger can power one local mixer in the design. AC allows charging or hosting a drive, MIDI or compatible audio device. W08, power limits and USB drivers need qualification. |
| FPGA expansion | [8 MiB HyperRAM](fpga/docs/MEMORY-ARCHITECTURE.md#c1-external-memory-on-main) is on MAIN with twelve reserved FPGA signals. | Word transfers pass simulation. Physical interface, board timing and full integration remain open. |
| Updates | In Join network or Hybrid mode, check online for releases. For offline use download one signed file on your phone or computer. Join BETTY’s own Wi-Fi and select the file, or use a USB drive with local AC. Choose a compatible STM32, FPGA or radio release. | Policy tests and memory allocation only. Boot, upload, authentication, installation and rollback need implementation. |

The console starts at **8 inputs / 4 outputs**. Patch 12 outputs to use twelve independent mono returns from other sources. That leaves no local FLEX inputs. Fixed Main L/R stays separate.

## Connect a show

| Connection | Use |
| --- | --- |
| **USB-C** on the front | Local UAC2 audio over USB 2.0 High-Speed or, with AC, stereo WAV recording and playback on a flash drive. In a group, only the box serving the PC offers local USB audio. [How both devices appear](docs/architecture/LINKED-MIXERS.md#when-both-cables-are-connected). |
| **NETWORK** on the front | One Gigabit Ethernet cable for computer audio, control, configuration and discovery. The planned BETTY Virtual Soundcard presents the group to the DAW. |
| **LINK A / B** on the rear | Synchronised audio and timing between adjacent units. Connect B to the next A. Connect the PC to NETWORK on any member of a locked chain. |
| **WIFI SETUP** on the rear | Recessed SW1 on MAIN. Release after 5 seconds for the protected hotspot or 15 seconds for network defaults. Mixer settings stay intact. |
| **Wired management** | Target USB-C network control alongside UAC2 on compatible computers, or use NETWORK. Only a connected wired administrator can select Wired only. |
| **WI-FI** on the front | [Standalone, Join network, Hybrid or Wired only](docs/decisions/ADR-005.md#wireless-operating-contract). Control, meters and authorized updates. No audio over Wi-Fi. |
| **Rear power** | [One switched IEC inlet for a desk cord or a removable TRUE1 IN/OUT dock](mechanical/board-fit.html#ac). Choose one feed. Local off may leave OUT live. Keep the fit prototype unpowered. [Isolation and power study](docs/research/POWER.md#local-power-and-service). |

[![Front panel with twelve FLEX sockets and fixed MAIN L and MAIN R](mechanical/front-view.png)](docs/architecture/visuals/02-front.svg)

## Patch the stage from the front

Every numbered socket accepts XLR or 6.35 mm TRS. Choose one direction per socket in software. Choose eight inputs and four outputs, six of each, or another split. The engineer listens to Main L/R through the front PHONES jack. Send wired AUX mixes to the band.

The **two fixed Main XLRs** stay available with all twelve FLEX sockets set to inputs. Six units have 72 FLEX positions and 12 dedicated Main outputs.

[Plan a patch](docs/architecture/patch-planner.html) · [Calculate bandwidth](docs/architecture/bandwidth.html) · [Check cable types](docs/architecture/PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h)

## Audio targets

- **24-bit audio at 96 kHz** with a local analog-to-analog latency target of **≤250 µs**. Use 32-bit transport slots. Assess a 150 µs local stretch goal and ≤300 µs remote path separately.
- At 96 kHz a six-unit patch with six inputs and six outputs per unit carries **36 capture and 36 playback channels**, consuming **110.592 Mbit/s each way** before overhead. [Explore the channel map](docs/architecture/LINKED-MIXERS.md).
- Target native USB Audio Class 2 drivers for local use. Evaluate Windows ASIO separately for USB and the network soundcard. [Read the driver plan](docs/decisions/ADR-004.md).

These are engineering targets. The controller, network protocol, PC software, charging output and end-to-end performance still need hardware validation.

## Chassis and expansion

The body measures **238 × 80 × 140 mm** in the fit study. Feet and removable metal handles bring the detailed model to **278 × 83 × 181.96 mm** before plugs and antenna. Allow one box per 2U tray. [Inspect the board and fan layout](mechanical/PACKAGING.md).

[![Rear LINK A, LINK B, rack IN/OUT and standalone IEC with local rocker](mechanical/rear-view.png)](docs/architecture/visuals/03-rear.svg)

Download the HTML files and open them locally for interactive use. Choose **Lid** to inspect the pressed logo or **PCB plan** for internal clearances.

[Enclosure, artwork and six boards in 3D](mechanical/board-fit.html) · [Mixer STEP](mechanical/board-fit.step) · [Blank enclosure STEP](mechanical/ucs-case-study.step) · [Panel stickers](mechanical/labels/Betty-labels-A4.pdf) · [A4 fit sheets](docs/architecture/visuals/mockup-a4.pdf)

## Follow development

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
