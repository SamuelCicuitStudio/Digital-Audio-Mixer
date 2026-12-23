# C3 electrical review register

**Keep hardware unpowered.** [Board ownership](../controller/README.md) covers seven custom boards and a purchased supply. The [system book](../system/BETTY-system-C3.pdf) describes the intended circuit. Check [actual exported connections](../controller/contact-guide.pdf) before using it as a wiring reference.

## Tablet access and recovery

U2 R13 / PG10 reads active-low SW1. Check the pull-up, loss of 3V3, ESD and plunger travel. Test hotspot and recovery from a tablet. Prove wired management over Ethernet before disabling Wi-Fi. COMPUTER carries DAW audio and essential transport management only.

## Power review

Follow [USB input to all twelve P48 feeds](MAIN-POWER-REVIEW.md). D14 and U86 remain on hold. The W13 harness rating, converter space, P48 trip margin, load measurements and protective design are open. 20 V / 3 A targets full local operation. At 15 V / 3 A, confirm limited mode for up to four powered FLEX positions total across P48 and mono headphone AUX. Hold all other contracts, including 20 V / 2.25 A. LINK and USB export require local AC. Keep all hardware unpowered.

## MAIN drawing review

Follow [the MAIN review brief](MAIN-REVIEW.md) and [the USB release holds](USB-REVIEW.md). Compare the two [contact arrays](../controller/contacts.csv) and check first and last channel instances against the [bypass register](../source/bypass.csv). Verify local connections in the rendered sheets alongside ERC and XML, including adjacent component fields and labels.

Check the STATUS path from U2 F12 / PA8 on CORE through J401 to J301 E2, R598 and U92 to the panel. Check logic levels at reset and with either board unpowered.

### Resistor ratings

The [Yageo RC series characteristics table, RC0603 column](https://s3.amazonaws.com/snapeda/datasheet/RC0603FR-07270RL_Yageo.pdf#page=5) gives the 0.1 W rating and 75 V maximum working voltage. The operating limit also depends on resistance and derating. Check the lower of the voltage ceiling and the limit set by dissipated power at the actual temperature. For R226–R228, the [RC0603JR-070RL order-code sheet](https://yageogroup.com/component-documentation/download/specsheet/RC0603JR-070RL) retains catalogue tolerance, power and voltage. Use the jumper criteria of less than 50 mΩ and 1 A rated current when reviewing these links. Never apply the package voltage ceiling across a closed jumper. This records the part specifications only. Circuit stress and return-current paths remain open.

## Ethernet startup

Read [front NET on page 40](../studio/MAIN/handoff/BETTY-MAIN.pdf#page=40), [rear LINK A on 41](../studio/MAIN/handoff/BETTY-MAIN.pdf#page=41) and [rear LINK B on 42](../studio/MAIN/handoff/BETTY-MAIN.pdf#page=42). Each DP83867IRRGZR has its own MDC, MDIO and active-low reset. The three devices can therefore share address 0. NET serves the front network connector. The two LINK jacks are reserved for BETTY expansion.

| Port | Reference and bypass | RX_CTRL to 1V8 / GND | RX_D0 / RX_D2 to GND | MDIO / INT_N to 1V8 |
| --- | --- | --- | --- | --- |
| NET U20 | Y2, C366 | R603 / R604 | R609 / R610 | R248 / R249 |
| LA U21 | Y3, C367 | R605 / R606 | R611 / R612 | R251 / R252 |
| LB U22 | Y4, C368 | R607 / R608 | R613 / R614 | R254 / R255 |

**Clock and power** · Each [ECS-2520MV-250-CN-TR](https://ecsxtal.com/products/oscillators/surface-mount-oscillators/ecs-2520mv-250-cn-tr/) uses 1V8 on enable and VDD, 100 nF at pad 4 and a direct 25 MHz connection from pad 3 to XI on pin 15. XO stays open. The [ECS land pattern](https://ecsxtal.com/store/pdf/ECS-2520MV.pdf) matches the KiCad footprint after a quarter turn. Use the pad numbers when placing the part. Keep Y1 and Y5 on their own clock circuits. A direct 3.3 V clock exceeds the [2.1 V absolute limit](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=10). Verify 1.5–1.9 V peak-to-peak, duty cycle, jitter, load and edge rates at XI. The ECS 7 ns rating uses 10–90% thresholds while [TI specifies 5 ns](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=116) at 20–80%. The two ratings alone leave this check open.

Use the [two-supply connection](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=120) with 1V0_PHY, 2V5 and an independent 1V8 digital interface. Leave VDDA1P8 pins 13 and 48 open. Place the 100 nF capacitor closest to each powered PHY pin, then its 1 µF partner. Each RBIAS has 11 kΩ to ground. Each MDIO and interrupt pin has a separate 2.2 kΩ pull-up. Pin 44 also acts as a power-down input at startup.

**Reset levels** · Keep the FPGA receive pins as inputs with no pulls, including during configuration. R233 holds PUDC_B high. On each pin 38, 4.75 kΩ to 1V8 and 2 kΩ to ground select [mode 3 for automatic negotiation](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=42). The 10 kΩ pull-downs on pins 33 and 35 select address zero. All three pins become receiver signals after reset.

The [electrical check](../../scripts/hardware/audit.py) combines the internal 9 kΩ ±25% pull-down with both external resistors. It adds or subtracts [15 µA of Artix pin leakage](https://docs.amd.com/api/khub/documents/iAkxxTOk96ANLJqYf2hgrQ/content#page=3) and checks 1.71–1.89 V. TI's nominal 5.76 kΩ and 2.49 kΩ at 1% can fall to 22.478% of VDDIO under that load. The unassisted address pins can reach 9.87%. The proposed values below include a combined ±1.7% resistance allowance for initial tolerance and temperature drift.

| Static check | Calculated | TI limit |
| --- | --- | --- |
| RX_CTRL at reset | 22.949–28.053% of VDDIO | 22.5–28.4% |
| RX_D0 and RX_D2 at reset | ≤4.686% of VDDIO | ≤9.8% |
| External load bound in receive mode | ≤0.977 mA per pin | 1 mA test current at 1.8 V |

The smallest calculated voltage margin is about 5.9 mV. Board leakage, rail noise, switching transients and sampling still need checking. Verify the latched address, negotiated speed and skew registers. [TI reset timing](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=13) requires at least 1 µs of stable XI while reset is low. Wait for both the 200 ms power-up interval and 195 µs after release before starting the management preamble. Keep audio disabled until 1000BASE-T full duplex and a valid session are established. The current FPGA proof holds these ports in reset. The three connector G contacts, magnetics and W05 signal integrity still need review.

## Before completing layout

| Priority | Area | What still needs a decision |
| --- | --- | --- |
| 1 | Supply and inhibit | Confirm the isolated DC source, connector ratings, reverse protection, input protection, thermal limits and inrush. Check analog **and** digital rails in the permission chain. Check power-up defaults, watchdog and brownout failures before connecting loads. |
| 1 | Analog switching | Prove break-before-make on both switches. PGA outputs can request conflicting paths. Check unpowered behavior, fault thresholds, clamping, contact discharge and line switching under load. P48 is proposed on XLR 2 and 3 only. Require independent discharge and overvoltage protection, verified limits for the full cable path, reset handling and [microphone supply tests](../../docs/research/POWER.md#microphone-supply-in-main). |
| 1 | Monitor | [Cue and veto checks](MAIN-POWER-REVIEW.md#house-and-private-listening) on sheets 31–33. U33 OUT5/6 feed the house and OUT7/8 feed U243 via U244/U245. U246 gates line and cue separately under the common U43 permit. Verify silent start, fault recovery, speaker isolation, DC protection, load and the level-control path before enabling either output. |
| 1 | USB | U5/U85 SafeMode patch, W13 current, U91 fail-off and limiter, D14 and U86 holds. Review [both PD tiers](../../docs/architecture/USB-POWER.md). |
| 1 | AUX outputs | [U313 to U423](MAIN-POWER-REVIEW.md#solid-state-flex-switching) use two poles each. Confirm both 100 nF pump capacitors and the local 1 µF bypass at each IC. Qualify the TRS protection before connecting external equipment. |
| 2 | Capacity | The MAIN envelope must accommodate twelve analog paths, both rear connectors, the radio, DC modules and local energy storage. The enclosure checks connector seats. It has no evidence that all parts fit. Check both faces, heat, service access and component heights, particularly U61 and the 68 µF capacitors. |
| 2 | Timing | Check U40 configuration, reference termination, phase, jitter, PLL output groups and reset. Confirm the one-cycle frame pulse and setup at every converter and SAI interface. Verify the FPGA RTL and clock constraints before enabling the audio paths. |
| 2 | Ethernet | Resolve G on all three jacks. The schematic symbol uses SH as a pad alias and keeps the conductor separate. Check magnetics, center taps, pair order, PHY straps, termination, interrupt voltage, RGMII timing and W05 signal integrity. |
| 2 | Pin and package review | Verify each device, order code, exposed pad, contact and footprint against the manufacturer's package drawing. Check the LEVEL rotation and resistance, flex tail style, underside entry, panel screws and shields against the actual mating assemblies. |
| 2 | Power integrity | Check rail current, sequence, effective capacitance under bias, allowed ESR, return loops and local placement. Bypass banks are starting quantities. Supply symbols alone do not establish a validated current path. |
| 3 | Design evidence | Custom physical pin tables include passive electrical types. ERC has limited coverage of drive conflicts and unsupplied pins. Review local wire continuity and all label-only paths flagged by Studio. A passed netlist comparison proves agreement with the chosen inputs only. |

## Power review and qualification boundary

The [RPS assembly](../studio/RPS/index.html) ends at the CN1 harness interface. The [single switched C14](../../mechanical/board-fit.html#ac) is a panel-mounted candidate. Only isolated DC reaches MAIN at J109. A qualified reviewer must establish bonding, disconnection, protection, thermal limits and no backfeed. Keep the model unpowered.

[Cooling](../studio/MAIN/handoff/BETTY-MAIN.pdf#page=51) adds W11 to J110 and W12 to J111. The STM32 samples a passive inlet probe and tachometer while commanding full speed. The two local input capacitors on U61 reserve storage and high-frequency bypass. Verify effective capacitance and audio performance under asymmetric loads. Keep power grants disabled pending AC-good and PD telemetry, DC fault protection, thermal margins, production footprints and the [noise measurements](../../docs/research/POWER.md#audio-noise-and-filtering).

## Where power enters the schematic

KiCad tests power per PCB. It cannot infer the source on the other side of a cable. The proposed circuit assigns one source contact for each incoming supply and reference. For a regulator or connector with parallel pads, one pad carries the electrical source role and the others stay physically connected to that node. The four STM32 VCAP balls share one LDO output in the [ST supply scheme](https://www.st.com/resource/en/application_note/an5935-getting-started-with-stm32h7rx7sx-mcus-hardware-development-stmicroelectronics.pdf). Check the source assignments against the final system and regulator choices.

| Reference | Proposed physical path |
| --- | --- |
| DC input and return | W09 brings isolated DC to MAIN. W13 imports COMPUTER power. W15 exports HOST power. Check parallel ground paths across W08 and both power cables before rating them. |
| Chassis | The XLR shells and USB receptacle shell share CHASSIS. The W08 cable shield uses circuit GND. Confirm the panel bond, mounting hardware and EMC return paths. |
| VBUS | U5.23–25 and .32–33 use VBUS. Check source/sink exclusion, PD boot image, voltage margin, temperature and discharge. |
| Local rails | U60.8, U61.3, U61.5 and U62–U67.12 identify the proposed regulator outputs. Check peak and continuous current, sequencing and thermal capacity independently of ERC. |
| Preamp digital supplies | Each VD− pin receives AVN5 through its own 10 Ω filter resistor. TraceForge places one power flag on the filtered side per channel. Confirm the drop and return current. |

### Connector and return checks

Check [W08](../studio/USB/W08.csv) against the [harness](../studio/harness.csv). Contact numbers reverse across the flex. The two power cables have separate returns. Leave J115.3 open. Compare both netlists and all 35 conductors with the [controller checks](../../scripts/hardware/controller/carrier.py).

## Power footprint studies

Review [local footprint studies](../source/BETTY.pretty) against the manufacturer land patterns. Matching pin numbers cannot qualify copper, holes, thermal performance, stencil or assembly. Existing PCB placements remain mechanical studies.

| Device | Drawing | Remaining work |
| --- | --- | --- |
| U5 TPS25751DREFR | [REF0038A](https://www.ti.com/lit/ds/symlink/tps25751.pdf#page=81) | Preserve all 40 pad identities. Complete the mask-defined copper groups for pins 20–22, 23–25, 32–33 and 34–35 separately. Keep the two thermal pads electrically distinct. Review via and stencil patterns. |
| U60 TPSM63606RDLR | [RDL0020A](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf#page=41) | Check the four centre ground pads 17–20, power copper, thermal vias and paste. |
| U62–U67 TPSM82866AA0HRDMR | [RDM0023A](https://www.ti.com/lit/ds/symlink/tpsm82866a.pdf#page=38) | Verify the four stepped corner lands, wettable edges, pad 23 and stencil. |
| U86 TPSM63606RDLR | [TI package drawing](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf) | C3 DNP. Recheck the RDL land pattern, thermal copper, bulk capacitors and available area during the PCB revision. The saved board reserve is obsolete. |

U246 uses the [TI DCU0008A land example](https://www.ti.com/lit/ds/symlink/sn74lvc2g08.pdf#page=21). Lands are 0.85 × 0.30 mm with 3.10 mm between row centres. At 0.50 mm pitch this keeps the 0.20 mm pad gap. Verify the solder mask and stencil against the assembler’s limits. The model is a KiCad VSSOP package.

The [MAX14778 package drawing](https://www.analog.com/media/en/package-pcb-resources/package/pkg_pdf/tqfn/21-0140.pdf#page=2) gives T2055+4 a nominal 3.10 mm exposed pad. The proposed 0.65 mm pitch KiCad TQFN has a matching 21st pad. Compare copper, mask and paste with [90-0009](https://www.analog.com/media/en/package-pcb-resources/land-pattern/tqfn/90-0009.pdf) before placement. Pad 21 goes to the local VN and must remain separate from the ground plane.

### EasyEDA and package review

The TraceForge CAD downloader staged the following [six EasyEDA footprint candidates](../studio/3dmodels/easyeda.json) outside the active libraries. The record includes the LCSC ID, returned identity, pad numbers, import digest and outcome. The separate STEP downloader could not complete the model transfers. Do not treat a successful footprint download as a matching 3D part.

| Candidate | Decision |
| --- | --- |
| 6SVP470M · C128503 | The [Panasonic listing](https://util01.industrial.panasonic.com/ww/utilities/ds/chr-vw/6SVP470M) identifies the 8 × 11.9 mm package. C436, C441, C463 and C468 now use the matching KiCad can footprint. Check positive pad 1 and paste dimensions. The EasyEDA import faces the opposite way. |
| OPA1622IDRCR · C2876559 | All 11 contacts are present. Check the imported thermal polygon and paste windows against the [TI DRC drawing](https://www.ti.com/lit/ds/symlink/opa1622.pdf). The exposed pad connects to V−. |
| TPS25751DREFR · C30169739 | The imported footprint merges contact areas. IDs 20, 22, 23, 25, 33 and 35 are absent. Require a reviewed mapping to the 40-contact [TI controller](https://www.ti.com/lit/ds/symlink/tps25751.pdf) before adoption. |
| TPSM63606RDLR · C5219325 | The module has 20 SMD lands but the footprint declares through-hole and names a 16-contact QFN. Check the [TI RDL drawing](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf) and ground lands before adoption. |
| LMK03328RHSR · C544831 and TMUX7412FRRPR · C2982617 | Keep the existing 49- and 17-contact project footprints. The candidate origins, pin-one orientation or thermal-pad dimensions differ. |

The C22808551 request for U2 returned no component. C5219321 returned TPSM82864AA0SRDJR, a different part from the ordered TPSM82866AA0HRDMR. Both were excluded. All pending references are listed in [unplaced.csv](../studio/3dmodels/unplaced.csv).

## Source decisions

* [FPGA package proposal](../../fpga/contracts/physical-pins.csv) and [STM32 assignments](../../fpga/contracts/controller-pins.csv) govern processor pads. Keep E22 reserved and I/O at 1.8 V. Bank 34 includes the twelve U6 connections. Leave the dry audio path independent of external memory. No connection to a 3.3 V digital output should bypass domain translation. PG7 at N7 services the external watchdog only after a matching lease readback. Check boot straps, the H7 supply configuration, program space, SWD access and the unused Artix transceivers.
* [System interconnect](../../fpga/docs/FPGA-INTERCONNECT.md) supplies digital interfaces and converter slot order. [CS5308P](https://statics.cirrus.com/pubs/proDatasheet/CS5308P_Datasheet.pdf) and [CS4308P](https://statics.cirrus.com/pubs/proDatasheet/CS4308P_DS1317A3.pdf) tables 1-1 and figures 2-1 are the references for converter connections. Validate reference loads, buffer headroom, common mode, DC bias and the two DAC channels reserved for private cue.
* [PGA2500](https://www.ti.com/lit/ds/symlink/pga2500.pdf), [TMUX7412F](https://www.ti.com/lit/ds/symlink/tmux7412f.pdf) and [OPA1622](https://www.ti.com/lit/ds/symlink/opa1622.pdf) define the analog packages. The row control proposal daisy-chains six preamps per side. Only one return buffer may be enabled at a time. The four PGA commands require a separate veto. The [control policy](../../docs/architecture/CONTROL-PLAN.md) remains a requirement for fault testing.
* [LMK03328](https://www.ti.com/lit/ds/symlink/lmk03328.pdf), [SN74LV163A](https://www.ti.com/lit/ds/symlink/sn74lv163a.pdf) and [SN74AXC4T774](https://www.ti.com/lit/ds/symlink/sn74axc4t774.pdf) are the clock and translation proposals. Two synchronous four-bit counters provide the divide-by-256 frame event. The 33 nF and 3.3 nF loop capacitors assume fractional PLL1 and integer PLL2.
* [DP83867IR](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf) table 5-1, VQFN column, sets the PHY pins. Check the [front](https://www.neutrik.com/en/product/ne8fbh-m-gb) and [rear](https://www.neutrik.com/en/product/ne8fdh-m-gb) drawings separately. Neither the generic RJ symbol nor its SH label certifies the magnetic circuit.
* [TPSM63606](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf), [TPSM82866A](https://www.ti.com/lit/ds/symlink/tpsm82866a.pdf) and [THN 15-2421WI](https://www.tracopower.com/sites/default/files/products/datasheets/thn15wi_datasheet.pdf) are candidate DC stages. U61 shares the system return. There is no isolation claim. The radio uses ANT1 on [ESP32-C5-MINI-1U-N4](https://documentation.espressif.com/esp32-c5-mini-1_mini-1u_datasheet_en.pdf), with the second antenna path unused.
