# BETTY schematics and PCB placement

[Board gallery](studio/index.html) | [System diagrams](system/README.md) | [Design reviews](docs/REVIEW.md) | [USB power budget](power/usb-budget.csv) | [File guide](../docs/architecture/PROJECT-FILES.md)

**[BETTY system diagrams](system/BETTY-system-C3.pdf)** | [Page guide and regeneration](system/README.md) | [Cable audit](system/BETTY-system-C3.audit.json)

**[Open CORE](studio/CORE/README.md)** · [KiCad project](studio/CORE/BETTY-CORE.kicad_pro) · [TraceForge drawing](studio/CORE/index.html) · [11-page PDF](studio/CORE/handoff/BETTY-CORE.pdf). The C3 controller contains 140 components and 1,839 terminals.

CORE carries the FPGA, STM32 and local memories. The [USB C3 schematic](studio/USB/index.html) assigns COMPUTER to FX3 audio and PD input, and HOST to STM32 accessories and AC-backed 5 V. The MAIN and CORE drawings still need reconciliation.

**[Start with the hardware review order](docs/WORK-PLAN.md)** for the seven custom PCBs, purchased power assembly, FPGA checks and conditions for releasing each board to layout.

Open the **[TraceForge gallery](studio/index.html)** and choose MAIN. Search for `U110` and select **F01 contacts** to zoom into the first channel on Flex01. Aux01 has the ADC filter, balanced line driver and mono headphone path. Follow the route below from TOP J1 through W01. Compare the [board seats in 3D](../mechanical/board-fit.html) with the [connector schedule](../mechanical/tables/board-connectors.csv).

For a direct view of the cable, open [TOP J8 pin 1](studio/TOP/index.html#trace=J8.1) and [MAIN J101 pin 40](studio/MAIN/index.html#trace=J101.40). They carry the same XLR signal. The [harness table](studio/harness.csv) gives all 129 numbered contacts and the W08 shield.

**Design proposal, 21 December 2026.** The [PCB guide](docs/PCB.md) describes the unrouted boards with their JLCPCB layer choices, fixing positions and local coordinates. Keep fabrication, assembly, powered tests and purchase release on hold. The [review register](docs/REVIEW.md) gives the assumptions and outstanding decisions. The [system manifest](source/BETTY.json) is the connection authority for this iteration.

| Open in KiCad 10 | Function | Follow in the gallery |
| --- | --- | --- |
| [CORE](studio/CORE/BETTY-CORE.kicad_pro) | FPGA, STM32, local memory, clock and support circuits | [CORE sheets](studio/CORE/index.html) |
| [MAIN](studio/MAIN/BETTY-MAIN.kicad_pro) | Conversion, analog paths, inhibit, DC supplies, CORE mates and both rear LINK sockets | [MAIN sheets](studio/MAIN/index.html) |
| [TOP](studio/TOP/BETTY-TOP.kicad_pro) | Front upper row, FLEX 01 to 06 and MAIN L | [TOP](studio/TOP/index.html) |
| [BOT](studio/BOT/BETTY-BOT.kicad_pro) | Inverted lower row, FLEX 07 to 12 and MAIN R | [BOT](studio/BOT/index.html) |
| [HP](studio/HP/BETTY-HP.kicad_pro) | Stereo headphones and level potentiometer, separate W03 and W04 cables | [HP](studio/HP/index.html) |
| [USB](studio/USB/BETTY-USB.kicad_pro) | COMPUTER input and independent HOST socket | [USB](studio/USB/index.html) |
| [NET](studio/NET/BETTY-NET.kicad_pro) | Front etherCON jack and W05 on one A4 page | [NET](studio/NET/index.html) · [Single-page PDF](studio/NET/handoff/BETTY-NET.pdf) |
| [RPS](studio/RPS/BETTY-RPS.kicad_pro) | Purchased RPS-65-24, CN1 boundary and isolated W09 output | [RPS sheet](studio/RPS/handoff/BETTY-RPS.pdf) |

## MAIN and USB review

Start at [MAIN page 43](studio/MAIN/handoff/BETTY-MAIN.pdf#page=43), where W08 lands on J108. W08 reverses the contact order, so MAIN J108.n mates with USB J2.(31 − n). Select [FX3 TX+ at U96.A5](studio/MAIN/index.html#trace=U96.A5), cross C832 into the U98 lane selector and leave on [J108.10](studio/MAIN/index.html#trace=J108.10). The same contact is [USB J2.21](studio/USB/index.html#trace=J2.21), which reaches the COMPUTER socket at J5.A2. The receive pair returns from J5.B11 through [USB J2.18](studio/USB/index.html#trace=J2.18) to [MAIN J108.13](studio/MAIN/index.html#trace=J108.13). U98 passes it to U96.A4. The second lane uses J108.16 to 20. USB 2.0 runs from J108.22 and 23 to U96.A10 and A9. [Page 44](studio/MAIN/handoff/BETTY-MAIN.pdf#page=44) shows the FX3. Pages 52 and 53 show its supplies, clock and attach control.

The [transport specification](../docs/architecture/HOST-TRANSPORT.md) defines the target. See the [front interface review](docs/USB-REVIEW.md) for separate power paths and the W08 migration. STATUS connects directly to J114 via W14.

## Power entry and W09

The RPS project documents a purchased assembly with two mating housings. A1 represents the complete converter. The mechanical tray has no fabricated circuitry. The module and cable mates deliberately have no board footprints. See the [MEAN WELL interface drawing](https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-spec.pdf#page=4).

J1 represents the harness mate at CN1. The [single switched IEC C14](../mechanical/board-fit.html#ac) is a panel part. Its rocker switches local AC. Each rack unit has a separate cord. The RPS drawing shows functional boundaries only. Keep the study unpowered.

For W09 the proposed harness uses adjacent CN2 cavities 2 and 3. Module contacts 1 and 4 remain connected internally. Leave those two **harness cavities** empty. Verify the housing orientation, actual supplier connector, current and crimp choice under load before releasing a cable. `AC_24V` names isolated DC from the AC supply. The downstream `24V_IN` bus is after the steering diodes.

## Control from a tablet and recovery

The [browser and installed tablet app](../docs/decisions/ADR-005.md#tablet-and-computer-control) use the same supervisor. Direct hotspot control requires neither a router nor a computer. Use [Level on MAIN](studio/MAIN/handoff/BETTY-MAIN.pdf#page=36) for **SW1, R572 and PG10 / R13**. See the [rear panel](../mechanical/board-fit.html#rear). The right-angle switch fits MAIN with no extra cable. Use Wi-Fi or Ethernet for mixer control. Only a live Ethernet administrator may select Wired only. COMPUTER carries DAW audio and transport management.

![Tablet app discovery and monitor control preview](../control-ui/assets/previews/tablet-guide.png)

## Reading the sheets

The [MAIN parent drawing](studio/MAIN/svg/BETTY-MAIN.svg) shows the seven circuit groups with their wiring, pins and notes.

Use the [MAIN PDF](studio/MAIN/handoff/BETTY-MAIN.pdf) for analog and network circuits and the [CORE PDF](studio/CORE/handoff/BETTY-CORE.pdf) for FPGA supplies and external memory.

**NET, HP and USB** each fit on one A4 page. Open the PDF in the board’s `handoff` directory for the native drawing. The separate `review/detail-views.pdf` contains enlarged views of the same circuit. On NET, read the nine direct wires horizontally from J1 to J2. The separate G contact goes to J2.9. Its treatment at MAIN is an open engineering question.

**TOP and BOT** each have a cable overview and three A4 detail pages. Start with the row and jack number, then check J8 at the other end of the same cable. BOT mounts on the back face.

**MAIN has 62 sheets.** Eight overviews organize 54 circuit sheets. Open [Audio L](studio/MAIN/handoff/BETTY-MAIN.pdf#page=2) or [Audio R](studio/MAIN/handoff/BETTY-MAIN.pdf#page=17) and read across a bus to follow one channel. Each row's lookup table identifies the XLR pins, switches, preamp, converters and headphone amplifier. FLEX 07 and 08 still use converter bank 0.

Trace the [front panel](system/BETTY-system-C3.pdf#page=1) and the [target USB pin map](studio/USB/W08.csv). `python -B scripts/hardware/controller/check.py --main hardware/studio/MAIN` checks the FX3 assignment through the CORE arrays.

Each channel uses the same two-sheet template. **Flex** combines XLR phantom feed and isolation, contact selection, PGA and veto. **Aux** combines ADC and DAC filters, balanced drive and mono headphone selection. Studio expands the template into individually addressable KiCad children so the netlist, PCB paths, references, component fields and BOM remain unique. The [bypass schedule](source/bypass.csv) keeps 246 local capacitors associated with specific IC pins. For U2 see [the internal LDO, DVDD and XSPI supplies](docs/MAIN-POWER-REVIEW.md#stm32-supervisor-supply).

The [DC overview](studio/MAIN/handoff/BETTY-MAIN.pdf#page=47) leads to input and primary conversion, the local regulators, P48 generation and cutoff, cooling, the FX3 supplies and the HOST output. The [input page](studio/MAIN/handoff/BETTY-MAIN.pdf#page=48) groups J109 with D13, D14, U91, U60 and U61. U86 is on the [HOST regulator page](studio/MAIN/handoff/BETTY-MAIN.pdf#page=54). D14 and U86 remain on hold.

### XLR phantom path

The [power targets](../docs/FEATURES.md) require independent admission and protection checks. Keep the prototype unpowered.

Follow J101.40 and J101.39 on [Flex01](studio/MAIN/handoff/BETTY-MAIN.pdf#page=4). U117 switches the local feed through R299 and R301. C598 and C599 isolate the XLR side from U110.1 and U110.12. [Aux01](studio/MAIN/handoff/BETTY-MAIN.pdf#page=5) shows the [solid-state TRS selector](docs/MAIN-POWER-REVIEW.md#solid-state-flex-switching) U313 and the two U312 drivers. [Page 50](studio/MAIN/handoff/BETTY-MAIN.pdf#page=50) shows conversion, requests and common P48 cutoff. Read the [protection limits](../docs/research/POWER.md#microphone-supply-in-main) before reviewing switch sequences.

### STM32 and supply review

Use the [board renders](studio/models.html) for placement context and [CORE](studio/CORE/index.html) for the STM32 supply groups. See [3D placement checks](studio/3dmodels/README.md) for model limitations.


## Between boards

**MAIN page 48** connects [fan and probe](studio/MAIN/Cooling_Detail.kicad_sch) to [U2 on CORE](studio/CORE/Supervisor.kicad_sch). W11 terminates the four-wire 5 V fan at J110. W12 terminates the insulated 10 kΩ sensor at J111. W11, W12 and the STATUS leads on W14 are panel accessories outside the board-to-board harness count. C697 belongs to U90. C698 supports the fan and C699 filters the probe. C700 and C701 belong beside U61 VIN when its land pattern is verified.

W09 feeds AC_24V at J109. The COMPUTER sink path is on hold. The separate HOST source requires a protected 5 V supply and proposed W15.

The [saved harness](studio/harness.csv) still describes the earlier MAIN interface. W01 reverses pad order. W02 is straight. W08 maps J2 contact n to J108 contact 31 minus n. See the [contact review](system/BETTY-system-C3.pdf#page=19) before using these assignments.

| Cable | From | To | Contacts |
| --- | --- | --- | --- |
| W01 | TOP J8 | MAIN J101 | J8.n → J101.(41 − n). Six groups of six followed by MAIN L |
| W02 | BOT J8 | MAIN J102 | J8.n → J102.n. Six groups of six followed by MAIN R |
| W03 | HP J2 | MAIN J103 | 1 left, 2 dedicated return, 3 right |
| W04 | USB J3 | MAIN J104 | 1 low, 2 wiper, 3 reference |
| W05 | NET J2 | MAIN J105 | 1–8 follow jack contact order. 9 carries the unresolved G contact |
| W08 | USB J2 | MAIN J108 | 30 contacts and shield. [C3 target](studio/USB/W08.csv) pending MAIN changes. Do not mate. |
| W14 | Captive STATUS leads | MAIN J114 | 1 5 V, 2 data, 3 ground. Fit bypass at pixel. No additional PCB. |
| W13 | USB J4 | MAIN J113 | 1 VBUS, 2 GND. Captive 20 AWG pair to underside Micro-Fit. [87.4 mm nominal path](../mechanical/docs/BOARD-FIT.md) |
| W09 | RPS J2 | MAIN J109 | 2 to 1 isolated 24 V, 3 to 2 return. Positions 1 and 4 empty at the cable end. |

For J8 numbering and local row index **k = 0…5**, add **6 × k** to the numbers 1…6. These carry XLR 2, XLR 3, chassis, tip, ring and sleeve respectively. XLR 1 and G are on chassis. Sleeve is signal return. Pads 37…40 carry MAIN 2, MAIN 3, chassis and signal return. Example W02.28 is the tip of FLEX 11. For W01, pad 3 reaches J101.38. For W02, pad 3 reaches J102.3.

MAIN J106 and J107 face the rear. W09 links the purchased [supply](studio/RPS/index.html) to MAIN. W10 plugs into the radio and ends at the case bulkhead. W09 contributes two contacts to the Studio harness. W10 is outside the board manifest. See [assembly directions and path lengths](../mechanical/docs/BOARD-FIT.md).

## Radio and updates

U3 is a single [ESP32-C5-MINI-1U-N4](https://documentation.espressif.com/esp32-c5-mini-1_mini-1u_datasheet_en.pdf#page=14) on MAIN. Control_4 uses the [SDMMC1 mapping](../fpga/docs/FPGA-INTERCONNECT.md#controller-to-wi-fi-connection). U2 PG6 drives U3.45 independently. W10 needs a fourth-generation W.FL or MHF IV cable to ANT1. Leave pad 49 open. The 15.4 mm square envelope positions ANT1 over the existing antenna datum. Verify coax clearance, strap levels during SDIO reset, decoupling, peak current and antenna certification on the actual hardware.

U88 is the proposed 64 MiB XSPI2 store. U89 allows supervised FPGA configuration while retaining the existing factory image and service header. The C5 has its own 4 MiB flash. See [release and recovery requirements](../docs/architecture/OFFLINE-UPDATES.md) and [firmware allocation](../firmware/README.md). No firmware is installed.

## Review MAIN and the two power sources

Open [the DC path and load study](docs/MAIN-POWER-REVIEW.md) with [the MAIN review brief](docs/MAIN-REVIEW.md). Follow W13 and W09 separately to the common bus on page 45. D14 and U86 have native do-not-populate flags. The study includes both devices for electrical review. Test the component counts and example loads with `python -B scripts/hardware/main_power.py` in the Studio environment. Use [the board-space check](../scripts/hardware/main_space.py) after refreshing the mechanical bounds. Keep the assembly unpowered.

The [W02 drawing coordinates](source/W02-layout.json) retain the reviewed KiCad layout of Front_R_Cable. They cover 40 named ports, 141 straight wire segments and the 3V3 symbol position, in 1.27 mm grid units. The adapter applies these before TraceForge verifies the native pin groups and renders the sheets. Review the coordinates when changing J102 or U84.

## Read a representative channel

Open the [short reading copy](studio/MAIN/review/channel-reference.pdf) to review RPS and MAIN with the repeated FLEX and AUX pairs shown once. The first page maps all physical references back to the native drawings. The complete [MAIN KiCad PDF](studio/MAIN/handoff/BETTY-MAIN.pdf) remains the reference for external connections and each channel's unique component numbers. Run `python -B scripts/hardware/reading_copy.py` with PyMuPDF after Studio export. It refuses to shorten the handoff when a channel's part values, order codes or local pin groups differ.

## Trace one channel

1. On TOP, J1 pins 2 and 3 reach J8 pins 1 and 2. Follow W01 to J101.40 and J101.39.
2. U110 selects the XLR or TRS pair. U111 selects input or output. U112 gates the four requests under hardware inhibit. U113 controls gain and supplies those requests.
3. U114 filters the two input legs for U30 pins 40 and 39. Follow ADC_SD0 to U1. The return path crosses DAC_SD0 into U32. U115 drives the balanced return through U111 and U110. For TRS, U313 connects the two balanced legs or the two separate U312 headphone outputs to the jack. Follow U310 and U311 for the control logic.
4. Each subsequent channel adds 10 to U110 through U115. FLEX 07 and 08 still use converter pair 0. FLEX 09 starts converter pair 1. U33 channels 5 and 6 feed the balanced MAIN outputs.
5. Follow U240 and U241 into U242 for MAIN. Follow U33 channels 7 and 8 through U244/U245 to U243 and J103 for PHONES. [Check U246 and the separate output requests](docs/MAIN-POWER-REVIEW.md#house-and-private-listening). The knob goes through J104 to the STM32 ADC. Its effect on listening level depends on firmware.

## Review the source files

Start with [the proposed project map](assets/plan.svg). For the measured organization open the board links above. The [C3 system manifest](source/BETTY.json) selects the seven cable-connected board sources and maps 132 contacts across nine cables. The [MAIN intent](source/BETTY-MAIN.json) includes the FX3 interface and HOST supply. W08 carries signals and returns, W13 carries COMPUTER VBUS and W15 carries HOST 5 V. Check the separate [CORE intent](source/BETTY-CORE.json) against MAIN at the two mezzanine connectors using `python scripts/hardware/controller/carrier.py --intent-only`. This checks source connectivity. KiCad exports require a separate comparison. Review the [RPS interfaces](source/BETTY-RPS.json) and repeated circuits in the saved projects.

Use [the interface audit](../scripts/hardware/audit.py) to compare all eight board designs with the published KiCad netlists. The [system manifest](source/BETTY.json) lists the seven projects with cables. The [CORE connectors](controller/README.md) have a separate board-to-board contract.

## Local authoring and published checks

| Location | Purpose | Git |
| --- | --- | --- |
| `source/`, `controller/` | Electrical intent, connector contracts and controller checks | Shared |
| `studio/<board>/` | Editable KiCad project, libraries, netlist, plots, signal finder, BOM and engineering PDFs | Shared |
| `audit.py`, `pin_contract.py` | Netlist and interface checks | Shared |
| `check_boards.py`, `check_models.py`, `check_view.py`, `model_library.py` | Board, model and viewer verification | Shared |
| `main_power.py`, `main_space.py`, `usb_budget.py`, `reading_copy.py` | Engineering calculations and published reading copy | Shared |
| Other top-level Python scripts, templates and PowerShell launchers | Local authoring adapters, including `analog_view.py` and `forge.py` | Local |
| `review/`, `traceforge-feedback/` | Before and after comparisons, experimental layouts and maintainer packets | Local |
| `.local/` | Scratch files and new workstation tools | Local |

Keep comparison exports under `hardware/review/<board>/`. Publish only the selected board material under `hardware/studio/<board>/`. The board's own `review/` folder contains linked engineering PDFs and their verification records.

Open the editable KiCad projects under [studio](studio/index.html). The [system manifest](source/BETTY.json), board intent, [pin profiles](source/profiles/), library and exported netlists travel with the projects. The local TraceForge adapters, layout experiments and workstation export scripts stay on the authoring computer. A fresh clone supports review and editing in KiCad. Recreating the automatic layout requires the local tools.

Check the C3 controller source, front USB assignment and mechanical alignment from the repository root.

```powershell
python -B scripts/hardware/controller/check.py --intent-only --front-network
python -B scripts/hardware/controller/test_contacts.py
python -B scripts/hardware/controller/landings.py
```

The [controller checks](controller/README.md) distinguish the proposed contacts from a native KiCad export. The C3 MAIN and CORE exports pass them at all 600 contacts. The earlier board-wide audit still expects the previous carrier design and cannot qualify C3.

The viewer check needs Playwright and Chromium. See the [board review](docs/PCB.md) for KiCad checks and [model registration](studio/3dmodels/README.md) for the STEP checks.

Each project has its own source, summary, native sheets, library and review artifacts. Open its `handoff/bom.csv` for parts, `handoff/terminals.csv` for physical pads and `handoff/review.json` for incomplete facts. The schematic and mechanical studies retain the repository's [CERN OHL P 2.0 notice](../LICENSES/CERN-OHL-P-2.0.txt). Retain upstream part and library notices.
