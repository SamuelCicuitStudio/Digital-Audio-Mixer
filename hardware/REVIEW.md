# C1 electrical review register

**Hold for engineering review.** C1 uses the six board seats in [the fit study](../mechanical/BOARD-FIT.md). Material here is a set of circuit proposals. No PCB placement, stackup, routing, charger approval, hardware measurements or safety qualification accompanies these drawings.

## Results of the C1 export

The [gallery](studio/index.html) contains 65 KiCad sheets across six projects. The [source comparison](audit.py) matched 4,886 physical pins, the manufacturer, order code and datasheet fields on 1,027 parts, and both ends of 105 [cable connections](studio/harness.csv). Rebuilding the eight JSON inputs reproduced the published inputs. Studio found no shape mismatches in the 11 headers covered by its connector check.

* **KiCad electrical checks** returned zero errors and three warnings. The [MAIN report](studio/MAIN/handoff/erc.json) identifies isolated labels `NET_G`, `LA_G` and `LB_G`. Keep these contacts distinct until their function and chassis connection are confirmed for each jack.
* **Drawing review** remains open for MAIN and NET. The [MAIN report](studio/MAIN/report.json) lists 157 nets drawn only with labels, including 150 across the twelve FLEX sheets. It also flags 182 detached support components and 102 split signal paths. These are overlapping drawing checks. Start with the input filters and output feedback on FLEX 01, then compare the other channels. The six DC regulator sheets use global power nets and appear disconnected in the overview. U30 on Capture0 needs a design note. Review the 100 missing rating warnings before accepting part choices.
* **Reading the drawings** works best in the gallery at full zoom. Studio reports zero printed conflicts, but flags small type in the MAIN, TOP, BOT and USB review PDFs. For MAIN, use the [detail views](studio/MAIN/review/detail-views.pdf) alongside the [native sheet set](studio/MAIN/handoff/BETTY-MAIN.pdf).

## Before layout

| Priority | Area | What still needs a decision |
| --- | --- | --- |
| 1 | Supply and inhibit | Confirm the isolated DC source, connector ratings, reverse protection, input protection, thermal limits and inrush. Check analog **and** digital rails in the permission chain. Check power-up defaults, watchdog and brownout failures before connecting loads. |
| 1 | Analog switching | Prove break-before-make on both switches. PGA outputs can request conflicting paths. Check unpowered behavior, fault thresholds, clamping, contact discharge and line switching under load. No P48 circuit or phantom contact is allocated. |
| 1 | Monitor | U242 and U243 currently share a permission signal. Independent hard speaker mute, turn-on transients, headphone output protection and the complete level-control path require review. Verify the line-fault response. |
| 1 | USB | CC control and VBUS terminate at the PD controller. The charging source and system sink are isolated from the system rails in this study. Resolve startup configuration, sensing, transient protection, allowable cable current and return paths before attaching a host. |
| 2 | Capacity | The MAIN envelope must accommodate twelve analog paths, both rear connectors, the radio, DC modules and local energy storage. The C1 enclosure checks connector seats. It has no evidence that all parts fit. Check both faces, heat, service access and component heights, particularly U61 and the 68 µF capacitors. |
| 2 | Timing | Check U40 configuration, reference termination, phase, jitter, PLL output groups and reset. Confirm the one-cycle frame pulse and setup at every converter and SAI interface. Verify the FPGA RTL and clock constraints before enabling the audio paths. |
| 2 | Ethernet | Resolve G on all three jacks. The schematic symbol uses SH as a pad alias and keeps the conductor separate. Check magnetics, center taps, pair order, PHY straps, termination, interrupt voltage, RGMII timing and W05 signal integrity. |
| 2 | Pin and package review | Verify each device, order code, exposed pad, contact and footprint against the manufacturer's package drawing. Check the LEVEL rotation and resistance, flex tail style, underside entry, panel screws and shields against the actual mating assemblies. |
| 2 | Power integrity | Check rail current, sequence, effective capacitance under bias, allowed ESR, return loops and local placement. Bypass banks are starting quantities. Supply symbols alone do not establish a validated current path. |
| 3 | Design evidence | Custom physical pin tables include passive electrical types. ERC has limited coverage of drive conflicts and unsupplied pins. Review local wire continuity and all label-only paths flagged by Studio. A passed netlist comparison proves agreement with the chosen inputs only. |

## Where power enters the schematic

KiCad tests power per PCB. It cannot infer the source on the other side of a cable. The proposed circuit assigns one source contact for each incoming supply and reference. For a regulator or connector with parallel pads, one pad carries the electrical source role and the others stay physically connected to that node. The four STM32 VCAP balls share one LDO output in the [ST supply scheme](https://www.st.com/resource/en/application_note/an5935-getting-started-with-stm32h7rx7sx-mcus-hardware-development-stmicroelectronics.pdf). Check the source assignments against the final system and regulator choices.

| Reference | Proposed physical path |
| --- | --- |
| DC input and return | MAIN J109.1 and J109.2 from the isolated DC assembly. Return enters the rows through J8.6 and the USB board through J2.1. |
| Chassis | TOP J1.G is the proposed shell bond. W01 carries this reference to MAIN J101.3, which distributes it to BOT J8.3 and USB J2.10. Confirm the actual panel bond, mounting hardware and EMC return paths. |
| VBUS | The external host sources USB J1.A4. W08 continues to MAIN J108.8. This assumption covers device operation only. |
| Local rails | U60.8, U61.3, U61.5 and U62–U67.12 identify the proposed regulator outputs. Check peak and continuous current, sequencing and thermal capacity independently of ERC. |
| Preamp digital supplies | Each VD− pin receives AVN5 through its own 10 Ω filter resistor. TraceForge places one power flag on the filtered side per channel. Confirm the drop and return current. |

## Missing land patterns

The 48 instances below need package drawings and checked footprints. Other assignments remain candidates even where their pad lists agree. To repeat the comparison against a local KiCad 10 library, run `python -B hardware/audit.py --footprints "C:/Program Files/KiCad/10.0/share/kicad/footprints"`.

| Manufacturer part number | Count | Role |
| --- | ---: | --- |
| TMUX7412FRRPR | 25 | FLEX contacts, direction and MAIN mute |
| TPSM82866AA0HRDMR | 6 | Low voltage rails |
| 6SVP470M | 4 | ADC reference filters |
| CS5308P-DN | 2 | ADC |
| CS4308P-DN | 2 | DAC |
| NE8FDH-M-Gb | 2 | Rear LINK |
| NE8FBH-M-Gb | 1 | Front NETWORK |
| ESP32-C5-WROOM-1U-N16R8 | 1 | Radio module |
| LMK03328RHSR | 1 | Clock generator |
| OPA1622IDRCR | 1 | Headphone amplifier |
| TPS25751DREFR | 1 | USB power controller |
| TPSM63606RDLR | 1 | 5 V rail |
| TEN 15-2421 | 1 | Analog rails |

## Source decisions

* [FPGA package proposal](../fpga/contracts/physical-pins.csv) and [STM32 assignments](../fpga/contracts/controller-pins.csv) govern processor pads. Keep E22 reserved and I/O at 1.8 V. Do not add external RAM. The old capacity estimate includes mutually exclusive options. No connection to a 3.3 V digital output should bypass domain translation. N7 is a proposed watchdog service GPIO. Check boot straps, the H7 supply configuration, program space, SWD access and the unused Artix transceivers.
* [System interconnect](../fpga/docs/FPGA-INTERCONNECT.md) supplies digital interfaces and converter slot order. [CS5308P](https://statics.cirrus.com/pubs/proDatasheet/CS5308P_Datasheet.pdf) and [CS4308P](https://statics.cirrus.com/pubs/proDatasheet/CS4308P_DS1317A3.pdf) tables 1-1 and figures 2-1 are the references for converter connections. Validate reference loads, buffer headroom, common mode, DC bias and the two inactive DAC channels.
* [PGA2500](https://www.ti.com/lit/ds/symlink/pga2500.pdf), [TMUX7412F](https://www.ti.com/lit/ds/symlink/tmux7412f.pdf) and [OPA1622](https://www.ti.com/lit/ds/symlink/opa1622.pdf) define the analog packages. The row control proposal daisy-chains six preamps per side. Only one return buffer may be enabled at a time. The four PGA commands require a separate veto. The [control policy](../docs/architecture/CONTROL-PLAN.md) remains a requirement for fault testing.
* [LMK03328](https://www.ti.com/lit/ds/symlink/lmk03328.pdf), [SN74LV163A](https://www.ti.com/lit/ds/symlink/sn74lv163a.pdf) and [SN74AXC4T774](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf) are the clock and translation proposals. Two synchronous four-bit counters provide the divide-by-256 frame event. The 33 nF and 3.3 nF loop capacitors assume fractional PLL1 and integer PLL2.
* [DP83867IR](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf) table 5-1, VQFN column, sets the PHY pins. Check the [front](https://www.neutrik.com/en/product/ne8fbh-m-gb) and [rear](https://www.neutrik.com/en/product/ne8fdh-m-gb) drawings separately. Neither the generic RJ symbol nor its SH label certifies the magnetic circuit.
* [TPSM63606](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf), [TPSM82866A](https://www.ti.com/lit/ds/symlink/tpsm82866a.pdf) and [TEN 15-2421](https://www.tracopower.com/int/model/ten-15-2421) are candidate DC stages. U61 shares the system return. There is no isolation claim. The radio uses ANT1 on [ESP32-C5-WROOM-1U](https://documentation.espressif.com/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf), with the second antenna path unused.
