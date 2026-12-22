# BETTY schematics and PCB placement

**[Open CORE](studio/CORE/README.md)** · [KiCad project](studio/CORE/BETTY-CORE.kicad_pro) · [TraceForge drawing](studio/CORE/index.html) · [12-page PDF](studio/CORE/handoff/BETTY-CORE.pdf). The C2 controller contains 161 components and 1,898 terminals. The current MAIN still includes the controller parts, so do not combine the two BOMs.

**Next design** · [CORE](controller/README.md) takes the FPGA, STM32, their memories and local support from MAIN. The new USB board has two adjacent front sockets. [Review order](WORK-PLAN.md) and [mechanical study](../mechanical/board-fit.html#CORE). The files below are the unsplit reference.

**[Start with the hardware review order](WORK-PLAN.md)** for the seven custom PCBs, purchased power assembly, FPGA checks and conditions for releasing each board to layout.

Open the **[TraceForge gallery](studio/index.html)** and choose MAIN. Search for `U110` and select **F01 contacts** to zoom into the first channel on Flex01. Aux01 has the ADC filter, balanced line driver and mono headphone path. Follow the route below from TOP J1 through W01. Compare the [board seats in 3D](../mechanical/board-fit.html) with the [connector schedule](../mechanical/board-connectors.csv).

For a direct view of the cable, open [TOP J8 pin 1](studio/TOP/index.html#trace=J8.1) and [MAIN J101 pin 40](studio/MAIN/index.html#trace=J101.40). They carry the same XLR signal. The [harness table](studio/harness.csv) gives all 129 numbered contacts and the W08 shield.

**Design proposal, 21 December 2026.** The [PCB guide](PCB.md) links all six unrouted boards with their JLCPCB layer choices, fixing positions and local coordinates. Keep fabrication, assembly, powered tests and purchase release on hold. The [review register](REVIEW.md) gives the assumptions and outstanding decisions. The [system manifest](source/BETTY.json) is the connection authority for this iteration.

| Open in KiCad 10 | Function | Follow in the gallery |
| --- | --- | --- |
| [MAIN](studio/MAIN/BETTY-MAIN.kicad_pro) | Processing, conversion, analog paths, control, inhibit, DC supplies and both rear LINK sockets | [MAIN sheets](studio/MAIN/index.html) |
| [TOP](studio/TOP/BETTY-TOP.kicad_pro) | Front upper row, FLEX 01 to 06 and MAIN L | [TOP](studio/TOP/index.html) |
| [BOT](studio/BOT/BETTY-BOT.kicad_pro) | Inverted lower row, FLEX 07 to 12 and MAIN R | [BOT](studio/BOT/index.html) |
| [HP](studio/HP/BETTY-HP.kicad_pro) | Headphone jack, unswitched stereo contacts | [HP](studio/HP/index.html) |
| [USB](studio/USB/BETTY-USB.kicad_pro) | USB-C above, level potentiometer below, separate leads | [USB](studio/USB/index.html) |
| [NET](studio/NET/BETTY-NET.kicad_pro) | Front etherCON jack and W05 on one A4 page | [NET](studio/NET/index.html) · [Single-page PDF](studio/NET/handoff/BETTY-NET.pdf) |
| [RPS](studio/RPS/BETTY-RPS.kicad_pro) | Purchased RPS-65-24, CN1 boundary and isolated W09 output | [RPS sheet](studio/RPS/handoff/BETTY-RPS.pdf) |

## MAIN and USB review

Start at [MAIN page 49](studio/MAIN/handoff/BETTY-MAIN.pdf#page=49). Select [FPGA TX+ at D7](studio/MAIN/index.html#trace=U1.D7), cross C759 to [J108.10](studio/MAIN/index.html#trace=J108.10) and follow the same contact on [USB J2.10](studio/USB/index.html#trace=J2.10). The opposite direction starts at the router, crosses C1 on USB and returns through [USB J2.13](studio/USB/index.html#trace=J2.13) to [MAIN J108.13](studio/MAIN/index.html#trace=J108.13) and U1.D9. The negative halves use 11 and 14. Pages 50 and 51 show the transceiver supplies and clock study.

The [host interface](../docs/architecture/HOST-TRANSPORT.md#interface-drawing-and-holds) keeps STM32 USB 2.0 and adds a direct FPGA PCIe lane. JHL8440 is a signal study on the USB/LEVEL board. The [front interface review](USB-REVIEW.md) maps all ten intentionally open socket contacts to the candidate router and identifies the missing circuits. Do not fabricate from this subset. No power or reset release is approved. The [reference archive](../third_party/host_transport/README.md) explains the source boundaries. Front STATUS goes directly to J114 on MAIN through W14, with PA8 and the U92 translator.

## Power entry and W09

The RPS project documents a purchased assembly with two mating housings. A1 represents the complete converter. The mechanical tray has no fabricated circuitry. The module and cable mates deliberately have no board footprints. See the [MEAN WELL interface drawing](https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-spec.pdf#page=4).

J1 represents the harness mate at CN1. The [single switched IEC C14](../mechanical/board-fit.html#ac) is a panel part. Its rocker switches local AC. Each rack unit has a separate cord. The RPS drawing shows functional boundaries only. Keep the study unpowered.

For W09 the proposed harness uses adjacent CN2 cavities 2 and 3. Module contacts 1 and 4 remain connected internally. Leave those two **harness cavities** empty. Verify the housing orientation, actual supplier connector, current and crimp choice under load before releasing a cable. `AC_24V` names isolated DC from the AC supply. The downstream `24V_IN` bus is after the steering diodes.

## Control from a tablet and recovery

The [browser and installed tablet app](../docs/decisions/ADR-005.md#tablet-and-computer-control) use the same supervisor. Direct hotspot control requires neither a router nor a computer. Use [Control_1 on MAIN](studio/MAIN/handoff/BETTY-MAIN.pdf#page=35) for **SW1, R572 and PG10 / R13**. See the [rear panel](../mechanical/board-fit.html#rear). The right-angle switch fits MAIN with no extra cable. USB network management alongside UAC2 uses the existing front USB-C data pair and U2. Only a live wired administrator may select Wired only.

![Tablet app discovery and monitor control preview](../control-ui/assets/previews/tablet-guide.png)

## Reading the sheets

The [TraceForge maintainer packet](traceforge-feedback/BETTY-TraceForge-feedback.zip) includes the [designer's review](traceforge-feedback/README.md), eight [saved examples](traceforge-feedback/examples.pdf) and the earlier and revised inputs. Use it to reproduce the issues after the live sheets change.

Open [five before and after comparisons](traceforge-feedback/comparisons.pdf) to see the design changes. In the [current MAIN PDF](studio/MAIN/handoff/BETTY-MAIN.pdf), pages 16 and 31 cover the converters. Pages 44–46 show the front network port and both rear links. Page 47 groups the FPGA supplies by function and shows each assigned bypass capacitor with its proposed ball. U6 adds [8 MiB of HyperRAM](../fpga/docs/MEMORY-ARCHITECTURE.md#c1-external-memory-on-main) for future effects. Word transfers pass simulation. Hardware timing, integration and routing remain open.

**NET, HP and USB** each fit on one A4 page. Open the PDF in the board’s `handoff` directory for the native drawing. The separate `review/detail-views.pdf` contains enlarged views of the same circuit. On NET, read the nine direct wires horizontally from J1 to J2. The separate G contact goes to J2.9. Its treatment at MAIN is an open engineering question.

**TOP and BOT** each have a cable overview and three A4 detail pages. Start with the row and jack number, then check J8 at the other end of the same cable. BOT mounts on the back face.

**MAIN has 62 sheets.** Seven overviews organize 55 circuit sheets. Open [Audio L](studio/MAIN/handoff/BETTY-MAIN.pdf#page=2) or [Audio R](studio/MAIN/handoff/BETTY-MAIN.pdf#page=17) and read across a bus to follow one channel. Each row's lookup table identifies the XLR pins, switches, preamp, converters and headphone amplifier. FLEX 07 and 08 still use converter bank 0.

For the front panel, start with [STATUS and W14](studio/MAIN/handoff/BETTY-MAIN.pdf#page=42). Trace [W08 and the reset circuit](studio/MAIN/handoff/BETTY-MAIN.pdf#page=49) to [the GTP rails](studio/MAIN/handoff/BETTY-MAIN.pdf#page=50) and [common clock](studio/MAIN/handoff/BETTY-MAIN.pdf#page=51). The USB front board shows a partial router interface for review. The native path must stay in reset.

Each channel uses the same two-sheet template. **Flex** combines XLR phantom feed and isolation, contact selection, PGA and veto. **Aux** combines ADC and DAC filters, balanced drive and mono headphone selection. Studio expands the template into individually addressable KiCad children so the netlist, PCB paths, references, component fields and BOM remain unique. The [bypass schedule](source/bypass.csv) keeps 246 local capacitors associated with specific IC pins. For U2 see [the internal LDO, DVDD and XSPI supplies](MAIN-POWER-REVIEW.md#stm32-supervisor-supply).

The [DC overview](studio/MAIN/handoff/BETTY-MAIN.pdf#page=52) leads to input and primary conversion, all six local regulators, P48 generation and cutoff, and cooling. The [input page](studio/MAIN/handoff/BETTY-MAIN.pdf#page=53) groups J109 with D13, D14, U86, U60 and U61. D14 and U86 remain on hold.

### XLR phantom path

The [full PD requirement](../docs/FEATURES.md#full-single-mixer-operation-on-usb-c-pd) uses the same converter as AC. Check [J108](studio/MAIN/handoff/BETTY-MAIN.pdf#page=49) → [U5 and J113](studio/MAIN/handoff/BETTY-MAIN.pdf#page=36) → PD_SINK → U91 → PD_PROTECTED → [D14](studio/MAIN/handoff/BETTY-MAIN.pdf#page=53) → 24V_IN → [U80, U81, U87](studio/MAIN/handoff/BETTY-MAIN.pdf#page=55). W09 reaches the same bus through J109 and D13. The name 24V_IN does not guarantee 24 V on PD. Verify minimum voltage after cable and diode losses. W13, D14 and the output interlocks remain under review. Keep the prototype unpowered.

Follow J101.40 and J101.39 on [Flex01](studio/MAIN/handoff/BETTY-MAIN.pdf#page=4). U117 switches the local feed through R299 and R301. C598 and C599 isolate the XLR side from U110.1 and U110.12. [Aux01](studio/MAIN/handoff/BETTY-MAIN.pdf#page=5) shows the [solid-state TRS selector](MAIN-POWER-REVIEW.md#solid-state-flex-switching) U313 and the two U312 drivers. [Page 55](studio/MAIN/handoff/BETTY-MAIN.pdf#page=55) shows conversion, requests and common P48 cutoff. Read the [protection limits](../docs/research/POWER.md#microphone-supply-in-main) before reviewing switch sequences.

### STM32 and supply review

Open the [board renders and U1, U2 and U6 supply maps](studio/models.html) to locate the capacitors. Start with [the four drawing comparisons](traceforge-feedback/supervisor-comparisons.pdf). On MAIN 35, the outer U2 units show the signal groups and the centre holds the tagged supply rows. The next sheet follows the cable into the USB-C controller. Follow the two headphone feedback paths on page 33 and the rail and watchdog qualification gates on page 59. See [3D placement checks](studio/3dmodels/README.md) for the actual component population, the U2 underside layout and model limitations.


## Between boards

**MAIN page 56** connects [fan and probe](studio/MAIN/Cooling_Detail.kicad_sch) to [U2 on page 35](studio/MAIN/Control_1.kicad_sch). W11 terminates the four-wire 5 V fan at J110. W12 terminates the insulated 10 kΩ sensor at J111. W11, W12 and the STATUS leads on W14 are panel accessories outside the board-to-board harness count. C697 belongs to U90. C698 supports the fan and C699 filters the probe. C700 and C701 belong beside U61 VIN when its land pattern is verified.

Read [power and USB modes](../docs/research/POWER.md#what-is-wired-today) before interpreting W08 and W13. J109 feeds AC_24V. D14 and U86 are proposed sink and source paths on hold. Do not fit or enable them until the interconnect and protection checks pass.

The [Studio harness](studio/harness.csv) lists both physical contacts on every conductor. The indices below are pad numbers. The two flexes run without a twist. Facing connector orientations reverse the pad numbers at one end of W01. W02 and W03, W04, W05, W08 and W13 use matching numbers. W09 maps a four-position housing to two contacts. Check contact faces and numbering on both ends before ordering a cable. TOP and BOT carry raw XLR and TRS contacts. All gain and switching devices sit on MAIN. The earlier JL, JR, JCL and JCR electrical partition is retired for C1.

| Cable | From | To | Contacts |
| --- | --- | --- | --- |
| W01 | TOP J8 | MAIN J101 | J8.n → J101.(41 − n). Six groups of six followed by MAIN L |
| W02 | BOT J8 | MAIN J102 | J8.n → J102.n. Six groups of six followed by MAIN R |
| W03 | HP J2 | MAIN J103 | 1 left, 2 dedicated return, 3 right |
| W04 | USB J3 | MAIN J104 | 1 low, 2 wiper, 3 reference |
| W05 | NET J2 | MAIN J105 | 1–8 follow jack contact order. 9 carries the unresolved G contact |
| W08 | USB J2 | MAIN J108 | 30 contacts and shield. D−/D+ 2–3, CC 5–6, chassis 8, PCIe 10–11 and 13–14, clock 16–17, reset 19. All other contacts return. |
| W14 | Captive STATUS leads | MAIN J114 | 1 5 V, 2 data, 3 ground. Fit bypass at pixel. No additional PCB. |
| W13 | USB J4 | MAIN J113 | 1 VBUS, 2 GND. Captive 20 AWG pair to underside Micro-Fit. [87.4 mm nominal path](../mechanical/BOARD-FIT.md) |
| W09 | RPS J2 | MAIN J109 | 2 to 1 isolated 24 V, 3 to 2 return. Positions 1 and 4 empty at the cable end. |

For J8 numbering and local row index **k = 0…5**, add **6 × k** to the numbers 1…6. These carry XLR 2, XLR 3, chassis, tip, ring and sleeve respectively. XLR 1 and G are on chassis. Sleeve is signal return. Pads 37…40 carry MAIN 2, MAIN 3, chassis and signal return. Example W02.28 is the tip of FLEX 11. For W01, pad 3 reaches J101.38. For W02, pad 3 reaches J102.3.

MAIN J106 and J107 face the rear. W09 links the purchased [supply](studio/RPS/index.html) to MAIN. W10 plugs into the radio and ends at the case bulkhead. W09 contributes two contacts to the Studio harness. W10 is outside the board manifest. See [assembly directions and path lengths](../mechanical/BOARD-FIT.md).

## Radio and updates

U3 is a single [ESP32-C5-MINI-1U-N4](https://documentation.espressif.com/esp32-c5-mini-1_mini-1u_datasheet_en.pdf#page=14) on MAIN. Control_4 uses the [SDMMC1 mapping](../fpga/docs/FPGA-INTERCONNECT.md#controller-to-wi-fi-connection). U2 PG6 drives U3.45 independently. W10 needs a fourth-generation W.FL or MHF IV cable to ANT1. Leave pad 49 open. The 15.4 mm square envelope positions ANT1 over the existing antenna datum. Verify coax clearance, strap levels during SDIO reset, decoupling, peak current and antenna certification on the actual hardware.

U88 is the proposed 64 MiB XSPI2 store. U89 allows supervised FPGA configuration while retaining the existing factory image and service header. The C5 has its own 4 MiB flash. See [release and recovery requirements](../docs/architecture/OFFLINE-UPDATES.md) and [firmware allocation](../firmware/README.md). No firmware is installed.

## Review MAIN and the two power sources

Open [the DC path and load study](MAIN-POWER-REVIEW.md) with [the MAIN review brief](MAIN-REVIEW-PROMPT.md). Follow W13 and W09 separately to the common bus on page 53. D14 and U86 have native do-not-populate flags. The study includes both devices for electrical review. Test the component counts and example loads with `python -B hardware/main_power.py` in the Studio environment. Use [the board-space check](main_space.py) after refreshing the mechanical bounds. Keep the assembly unpowered.

The [W02 drawing coordinates](source/W02-layout.json) retain the reviewed KiCad layout of Front_R_Cable. They cover 40 named ports, 141 straight wire segments and the 3V3 symbol position, in 1.27 mm grid units. The adapter applies these before TraceForge verifies the native pin groups and renders the sheets. Review the coordinates when changing J102 or U84.

## Read a representative channel

Open the [short reading copy](studio/MAIN/review/channel-reference.pdf) to review RPS and MAIN with the repeated FLEX and AUX pairs shown once. The first page maps all physical references back to the native drawings. The complete [MAIN KiCad PDF](studio/MAIN/handoff/BETTY-MAIN.pdf) remains the reference for external connections and each channel's unique component numbers. Run `python -B hardware/reading_copy.py` with PyMuPDF after Studio export. It refuses to shorten the handoff when a channel's part values, order codes or local pin groups differ.

## Trace one channel

1. On TOP, J1 pins 2 and 3 reach J8 pins 1 and 2. Follow W01 to J101.40 and J101.39.
2. U110 selects the XLR or TRS pair. U111 selects input or output. U112 gates the four requests under hardware inhibit. U113 controls gain and supplies those requests.
3. U114 filters the two input legs for U30 pins 40 and 39. Follow ADC_SD0 to U1. The return path crosses DAC_SD0 into U32. U115 drives the balanced return through U111 and U110. For TRS, U313 connects the two balanced legs or the two separate U312 headphone outputs to the jack. Follow U310 and U311 for the control logic.
4. Each subsequent channel adds 10 to U110 through U115. FLEX 07 and 08 still use converter pair 0. FLEX 09 starts converter pair 1. U33 channels 5 and 6 feed the balanced MAIN outputs.
5. Follow U240 and U241 into U242 for MAIN. Follow U33 channels 7 and 8 through U244/U245 to U243 and J103 for PHONES. [Check U246 and the separate output requests](MAIN-POWER-REVIEW.md#house-and-private-listening). The knob goes through J104 to the STM32 ADC. Its effect on listening level depends on firmware.

## Review the source files

Start with [the proposed project map](plan.svg). For the measured organization open the board links above. [MAIN intent](source/BETTY-MAIN.json) gives every physical pin and passive. [MAIN Studio input](source/MAIN.studio.json) is the same graph converted by Studio's intent planner into explicit circuit blocks. These blocks carry the power flags for each filtered PGA supply. The five carrier projects and the RPS interface use the intent form directly. Review the [RPS interfaces](source/BETTY-RPS.json) and repeated circuits in the saved projects.

The multi-block form leaves MAIN's automatic `sourcePinsChecked` counter empty. The [audit](audit.py) calls Studio's `pin_check` with the original MAIN intent and the final KiCad XML. It also compares pad groups, order identities and the cable table across all seven projects. The [review register](REVIEW.md) explains the remaining engineering work.

## Local authoring and published checks

Open the editable KiCad projects under [studio](studio/index.html). The [system manifest](source/BETTY.json), board intent, [pin profiles](source/profiles/), library and exported netlists travel with the projects. The local TraceForge adapters, layout experiments and workstation export scripts stay on the authoring computer. A fresh clone supports review and editing in KiCad. Recreating the automatic layout requires the local tools.

Use the [hardware audit](audit.py) to compare the saved parts, pin groups and harness with the published XML. The full comparison needs the adjacent TraceForgerouter checkout and its Studio Python environment. The placement and model checks read the saved PCB files independently of the original generators.

```powershell
python -B hardware/audit.py
python -B hardware/check_view.py
```

The viewer check needs Playwright and Chromium. See the [board review](PCB.md) for KiCad checks and [model registration](studio/3dmodels/README.md) for the STEP checks.

Each project has its own source, summary, native sheets, library and review artifacts. Open its `handoff/bom.csv` for parts, `handoff/terminals.csv` for physical pads and `handoff/review.json` for incomplete facts. The schematic and mechanical studies retain the repository's [CERN OHL P 2.0 notice](../LICENSES/CERN-OHL-P-2.0.txt). Retain upstream part and library notices.
