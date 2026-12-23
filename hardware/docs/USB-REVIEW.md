# Two USB-C ports | C3 interface review

[Front drawing](../studio/USB/handoff/BETTY-USB.pdf) | [Pin table](../studio/USB/handoff/terminals.csv) | [Cable targets](../studio/USB/W08.csv)

## COMPUTER on the left

J5 feeds a sink path through J4.1 and W13 to MAIN J113.1. Pin 2 is return. The design target is 20 V at 3 A for full operation and an approved reduced profile at 15 V at 3 A. The power budget and protection still require validation. Use CC1 and CC2 to negotiate and determine orientation. Route the selected SuperSpeed pairs through an orientation switch to FX3. PC_DP and PC_DM provide high-speed fallback to the same controller. FX3 exchanges DAW audio with the FPGA. Mixer control stays on Wi-Fi or Ethernet.

## MAIN design inputs for COMPUTER

The [MAIN input](../source/BETTY-MAIN.json) assigns U96 and U97, R600, R615 to R623, C800 to C833, J115, J108 and both arrays. Run `python -B scripts/hardware/controller/carrier.py --intent-only` to check the wiring targets and bypass schedule. The [FX3 footprint](../studio/MAIN/BETTY.pretty/CYUSB3014_BGA121_10x10_P0.8.kicad_mod) uses 121 pads on a 0.8 mm grid. AN70707 revision Q page 20 specifies 11 mil (0.2794 mm) pad, paste and mask diameters. Check the effective mask and paste settings in the eventual board export. KiCad plotted the library footprint. The 3D body, fabrication process and placement remain open.

The [121-ball assignment](../controller/fx3-package.csv) and [decoupling list](../controller/fx3-bypass.csv) are inputs to the new MAIN schematic. The C3 MAIN drawing places the bridge on [sheet 44](../studio/MAIN/handoff/BETTY-MAIN.pdf#page=44). Run `python -B scripts/hardware/controller/check.py --intent-only --front-network` to compare the pin tables, USB front export and CORE targets. A passing result does not release W08.

| Circuit | C3 design decision | Check before release |
| --- | --- | --- |
| Data | CYUSB3014-BZXI. PC_DP and PC_DM reach A9 and A10. Select one set of J5 SuperSpeed lanes according to cable orientation. TX leaves A5/A6 through series coupling capacitors and RX enters A4/A3. | Check both polarities through J2, W08 and J108, switch control before enumeration, insertion loss and protection. |
| Digital interface | GPIF II uses DQ0–15 and five control or clock signals on the 1.8 V bank. The [mapping](../../fpga/contracts/fx3.csv) gives each MAIN site and corresponding CORE site. | Hold ONLINE low through boot and loss of power. Verify 50.4 MHz timing and turnaround in both directions. |
| Boot | U97 [W25Q16JWSSIQ](https://datasheet.lcsc.com/datasheet/pdf/9593f35ff75ce7745ecdb7e33893da47.pdf?productCode=C6349620) on D4, C1, C2 and D5 uses the same 1.8 V as VIO4. PMODE[2:0] is 0, floating, 1 on L4, H4, G4. Reserve USB boot fallback. | Verify cold boot, write protection and recovery with the selected 16 Mbit part. Do not drive H4 at reset. |
| Reference | Y5 drives D7 at 19.2 MHz with FSLC[2:0] = 100. C6 and C7 are open. U100 drives C5. B3 needs 200 Ω and C8 needs 6.04 kΩ to ground, both 1%. | Validate oscillator phase noise, reset timing and local ground return. |
| USB attach | MAIN intent, [sheet 19](../system/BETTY-system-C3.pdf#page=19). E10 uses local 5 V. R630/R631 sense COMPUTER VBUS at U101. U102 switches local 5 V to E11 and discharges C830 on detach. | Check E11 under AC and USB power, including unplug, brownout, plug reversal, PD transitions, leakage and loss of the local rail. Keep raw VBUS and HOST_5V separate. |
| Power | U99 supplies 1.2 V. FB1, FB2 and FB3 isolate A7, A2 and B5. FB4 filters the shared 1.8 V for B6 and Y5. | Check the startup step of up to 800 mA for about 10 µs on the USB PHY supply. Include regulator response, capacitor bias derating and filter impedance. |

The bypass table names the destination ball for every local capacitor. Fit the group value once per marked row. Keep E10 supply decoupling and the E11 switch design under review. References are the CYUSB301X datasheet 001-52136 Rev. *W, figure 6 and tables 2 and 7, [Infineon AN70707](https://www.infineon.com/assets/row/public/documents/30/42/infineon-an70707---ez-usb-fx3-fx3s-sx3-hardware-design-guidelines-and-schematic-checklist-applicationnotes-en.pdf#page=6) and the [FX3 camera kit architecture](https://www.infineon.com/assets/row/public/documents/24/44/infineon-demo-fx3-lvds-cam01-ez-usb-fx3-bt-usermanual-en.pdf?fileId=8ac78c8c8b6555fe018c1531687808ca#page=6). Local copies are in `third_party/host_transport/local/FX3`. The camera kit illustrates a mux and FPGA arrangement. Its supply does not qualify BETTY for PD operation.

### COMPUTER presence

The [TPS3808G01](https://www.ti.com/lit/ds/symlink/tps3808.pdf) monitors the 90.9 kΩ and 10 kΩ divider. The nominal falling threshold is 0.405 × (1 + 90.9/10) = 4.086 V. Initial tolerance analysis places the falling edge above 3.99 V and the rising edge below 4.31 V. This includes 0.1% resistors, ±2% threshold, up to 3% hysteresis and ±25 nA sense current. Add temperature drift and cable loss before qualifying the lowest input voltage.

With local 5 V within ±5%, R632 through R634 keep the [TPS22919](https://www.ti.com/lit/ds/symlink/tps22919.pdf) ON input below 0.35 V on reset and above 1 V after release. See `test_computer_sense_corners`. This DC check excludes ramp behavior. Scope U101 pin 1, U102 pin 3 and U96 E11 together. Verify discharge with VIN collapsing separately from powered detach.

### FX3 power and reset

[Sheet 18](../system/BETTY-system-C3.pdf#page=18) follows MAIN from U60 and U63 to U96. The current TraceForge input includes the following circuits. Keep them on hold until the regenerated schematic and measured power sequence agree.

1. PG_5V enables [U99](https://www.ti.com/lit/ds/symlink/tpsm82866a.pdf#page=14). R626 selects 1.20 V at 56.2 kΩ. C840 and C841 provide 20 µF nominal input capacitance. C842 and C843 provide 44 µF nominal output capacitance. Verify at least 10 µF and 22 µF effective respectively under bias. Keep VDD direct. Check the shared 5 V budget and actual converter loss.
2. FB1 to FB4 are [BLM18PG121SN1D](https://pim.murata.com/asset/pim4/ferriteBeadInductortypefilter/ENFA2345_PDF_FERRITEBEADINDUCTORTYPEFILTER). Check the 1.2 V PHY step of up to 800 mA for about 10 µs at A2 and B5 as well as at VDD. AN70707 pages 8 to 10 give the test rationale. The 0.83 V internal reset threshold is outside normal regulation and must never serve as an operating target.
3. [Y5 ASEMB-19.200MHZ-LY-T](https://abracon.com/Oscillators/ASEMB.pdf#page=7) uses filtered 1.8 V with 10 nF at pin 4. Pin 1 is high. R629 pulls E6 high while B4 and B2 stay grounded. AN70707 table 7 specifies external input mode. Verify D7 timing, phase noise and jitter at the receiver.
4. [U100 TPS3808G18](https://www.ti.com/lit/ds/symlink/tps3808.pdf#page=7) uses 5 V and senses the filtered clock rail at a nominal threshold of 1.67 V. U99 power good gates MR. The open-drain reset pulls up through R628 to the clock rail. With CT open the specified delay is 12 to 28 ms. Y5 startup is 3 ms maximum under its specified conditions. Verify the FX3 minimum 1 ms reset pulse, all supply ramps, fault response and stable reference before release. U100 does not measure each filtered branch or guarantee oscillator lock.

### COMPUTER orientation

[TI HD3SS3212I figure 11](https://www.ti.com/lit/ds/symlink/hd3ss3212.pdf#page=15) defines the upstream connection. MAIN U98 uses the industrial RKS package with grounded exposed pad. The 3V3 rail supplies pin 6 and pulls both controls high through R624 and R625. U5 GPIO1 and GPIO2 must operate as open drains with internal pulls off. The [U85 patch requirements](../power/u85-policy.json) follow [SLVUCR8B tables 3-28 and 5-6](https://www.ti.com/lit/ug/slvucr8b/slvucr8b.pdf#page=48). The patch is still outstanding.

| State | GPIO1 to SEL pin 9 | GPIO2 to OE_N pin 2 | Route |
| --- | --- | --- | --- |
| Reset with U5 outputs released | High | High | Disabled |
| Detached after patch | Low | High | Disabled |
| CC1 attached | Low | Low | B0 to TX1, B1 to RX1 |
| CC2 attached | High | Low | C0 to TX2, C1 to RX2 |

J108 contacts 10/11 and 13/14 carry set 1. Contacts 16/17 and 19/20 carry set 2. The USB 2.0 pair bypasses U98 via contacts 22/23. Attach alone establishes neither a data session nor an operating power contract. With a charger only, keep DAW audio inactive.

The switch is passive. Check the loss of both complete paths through J5, the front board, W08, J108 and MAIN. Test default GPIO levels before patch loading, both power orders, attach timing and detach during traffic. A matching digital readback cannot qualify the physical link.

### USB terminations

The MAIN input places [R622, 200 Ω](https://yageogroup.com/download/specsheet/RC0603FR-07200RL) on B3 and [R623, 6.04 kΩ](https://yageogroup.com/download/specsheet/RC0603FR-076K04L) on C8. Both return to ground. Fit [C832 and C833, 100 nF](https://yageogroup.com/download/specsheet/CC0402KRX7R7BB104) symmetrically at A5 and A6, in series to FX_TX_AC_P and FX_TX_AC_N. These are signal capacitors. Exclude them from the 31 supply bypass assignments. AN70707 page 21 covers placement and plane transitions. Verify switch timing and eye diagrams in both orientations.

### U97 boot flash and recovery

The C3 source follows [Infineon AN76405, section 7](https://www.infineon.com/assets/row/public/documents/30/42/infineon-an76405--ez-usb-fx3fx3s-boot-options-applicationnotes-en.pdf) and AN70707 section 8.4. The Winbond revision G datasheet shows the SS pinout on page 5, instruction set on page 20 and outline on page 65. The selected part supports 03h reads with a three-byte address, 05h status, 06h write enable, 02h page programming and D8h 64 KiB block erase. Its instruction set matches the ROM requirements. Verify this specific part on hardware.

| U96 | U97 | Bias |
| --- | --- | --- |
| C1 chip select | 1 | R617 4.7 kΩ to 1V8 |
| C2 MISO | 2 | R620 2 kΩ to ground |
| D5 MOSI | 5 | Direct |
| D4 clock | 6 | R621 100 kΩ to ground |
| Local | 3 and 7 | R618 and R619 each 4.7 kΩ to 1V8 |
| Supply | 8 and 4 | 1V8 and ground, C831 100 nF |

The ROM starts with one executable at address zero. The 2 MiB flash capacity does not give the ROM a second boot slot. The supervisor separately stages up to 512 KiB. Test USB recovery from an invalid image and loss of power during reprogramming. A valid image that stalls after handoff also needs a proven recovery route. Keep field programming disabled pending both tests.

### COMPUTER supervisor exchange

**Open before MAIN release.** U96.E11 observes protected VBUS. U96.G7 receives FX_READY for GPIF transfers. Neither conveys the supervisor power decision or sample clock qualification. The 21 [GPIF signals](../../fpga/contracts/fx3.csv) provide no dedicated supervisor link. The [MAIN source](../source/BETTY-MAIN.json) now assigns a dedicated bus through U404. The published C2 schematic still lacks this bus. The IOC and application initialize I2C2 for target address 0x32 (HAL register value 100 decimal). Verify after CubeMX regeneration. The [message format and timeout tests](../../protocol/README.md#internal-fx3-supervisor-exchange) are implemented. The STM32 target handler is installed and returns denial while unqualified. The FX3 SDK transfers are linked but not scheduled by the boot self-test.

| Signal | FX3 controller at 1.8 V | U404 A to B | MAIN to CORE | STM32 I2C2 target at 3.3 V |
| --- | --- | --- | --- | --- |
| FX_SCL | U96.D9 GPIO58 | 2 to 7 | J302.F10 to J402.F10, J402_STM71 | U2.P15 PB10 |
| FX_SDA | U96.D10 GPIO59 | 3 to 6 | J302.F9 to J402.F9, J402_STM70 | U2.N14 PB11 |

U404 is a [TCA9517ADGKR](https://www.ti.com/lit/ds/symlink/tca9517a.pdf#page=3). R700 and R701 pull up to 1.8 V. R702 and R703 pull up to 3.3 V. All four are 4.7 kOhm. C900 and C901 provide 100 nF per supply. Begin at 100 kHz. Verify bus capacitance, rise time, low level at the B pins and operation with either rail absent. The FX3 controller initiates transactions. See CYUSB301X document 001-52136 pages 9 and 17 and [STM32H7S3L8 alternate functions](https://www.st.com/resource/en/datasheet/stm32h7s3l8.pdf#page=112).

- Before attachment, U2 must qualify COMPUTER role and power independently of USB enumeration. Require VBUS, valid identity and a locked sample clock at U96.
- After configuration, U96 must return a fresh bus configuration token and negotiated speed. U2 must withdraw previous permission on reset, expiry or restart.
- Return the same token with permission to stream only after the FPGA confirms the corresponding audio lease. Verify stale token rejection and removal of DMA on power or clock loss.
- Check startup bias, power-off isolation and recovery from a stalled bus. U2 uses 3.3 V and U96 digital supplies use 1.8 V. Keep endpoint startup disabled until these checks and real grant expiry are implemented.

### COMPUTER reset and detach

Keep FX_ONLINE low while FX3 is reset, unpowered or disconnected. The proposed MAIN R600 is a 10 kΩ RC0603FR-0710KL from U96.K8 to GND on the same net as J302.C42. Its nominal load at 1.8 V is 180 µA. Confirm leakage and reset drive in both power orders. Verify deassertion before PCLK stops and while the FPGA remains powered. The [FPGA constraint](../../fpga/constraints/vivado/fx3.xdc) requests a weak pull-down after configuration. [AMD UG912](https://docs.amd.com/r/en-US/ug912-vivado-properties/PULLTYPE) explains why the pull needs a separate physical check. The current MAIN export lacks U96 and R600.

## HOST on the right

[Sheet 20](../system/BETTY-system-C3.pdf#page=20) follows the C3 MAIN source. U86 is on assembly hold. The separate [U104 policy](../power/u104-policy.json) describes the required vendor image. Neither an image nor approval to power the port is supplied.

1. On startup leave U82 P17 as an input. R295 pulls HOST_REQ low and R645 pulls HOST_EN low. Only a fresh AC budget grant may request power. Share the port write with the phantom and output state machine. Keep P14 as an input.
2. U86 draws from AC_24V upstream of D13. The 41.2 kΩ / 10 kΩ divider targets 5.12 V. Check U103 PP5V within 4.9–5.5 V during transitions and check the voltage at J1 under load. Include the U105 logic supply, VCONN, connector losses and regulator losses in the AC reservation.
3. U86 PG enables [U105](https://www.ti.com/lit/ds/symlink/tlv755p.pdf). HOST_3V3 powers U103 and side B of [U106](https://www.ti.com/lit/ds/symlink/tca9517a.pdf). Measure idle and low levels with either supply off. Verify no interrupted transaction holds the main bus low.
4. U103 starts with ADCIN1 tied to its own LDO33 and ADCIN2 grounded. [TI tables 8-5 and 8-6](https://www.ti.com/lit/ds/symlink/tps25751.pdf#page=43) select SafeMode at 0x20. Its private bus reads U104 at 0x50. Confirm source-only operation and the correct image before starting USB host service. Check the isolated PPHV bank with TI. A device driving J1 must never power BETTY.
5. Flush storage, stop transfers and release the source before clearing P17. Verify CC removal, VBUS discharge and reverse blocking with abrupt AC loss and with COMPUTER still powering the mixer. Test stale grants, stalled STM32, wrong EEPROM and unplug during storage writes before release.

### HOST restart interlock

[Sheet 21](../system/BETTY-system-C3.pdf#page=21) shows the asynchronous veto. U107 monitors the existing 68 kΩ / 10 kΩ divider before D13. The nominal falling threshold is 2.79 × 7.8 = 21.762 V. Check loading from U82 and U107, threshold spread, AC-derived supply tolerance, hysteresis and power sequencing. The [TPS3808G30](https://www.ti.com/lit/ds/symlink/tps3808.pdf) also takes the active-low CORE watchdog reset at MR. Confirm pulse width and delayed release with CT open.

The [U108 flip-flop](https://www.ti.com/lit/ds/symlink/sn74hcs74.pdf#page=3) captures a high level only on a rising request edge after clear releases. [U109](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf#page=3) requires both Q and P17. After a watchdog or DC fault, holding P17 high must keep EN low. Clear the latch in U82 before configuring its direction, repeat all budget checks, wait for reset release and issue a new edge. Test stuck-high requests and a request concurrent with clear release. Verify U86 stays disabled while logic rails collapse.

**CORE dependency.** [TPS3823 section 7.3.4](https://www.ti.com/lit/ds/symlink/tps3823.pdf#page=15) warns that a floating WDI can suppress timeout and recommends 1 kΩ to ground for that case. CORE currently has 10 kΩ at R237. Review the MCU drive and reset state before qualifying watchdog coverage. The grant is a design target and remains unpowered.

J1 carries HOST_DP and HOST_DM to STM32. HOST_CC1 and HOST_CC2 need independent source detection and control. W15 is a proposed dedicated pair from MAIN J115 to J6. Pin 1 carries HOST_5V and pin 2 is return. Limit service to 5 V and at most 3 A when AC and the remaining budget permit. Do not accept power here or bridge this rail to J5. A 5 V Type-C current advertisement alone does not establish a negotiated PD contract.

## Integration gates

* J2 contact n mates to MAIN J108 contact 31 minus n. Shield SH returns to GND. Contact 23 carries CHASSIS separately. W08 carries no VBUS. The CSV is the target for MAIN. The existing system harness still describes the earlier MAIN wiring.
* Check the full 5 Gbit/s channel, return continuity, polarity and both plug orientations. Select low-capacitance protection for the SuperSpeed pairs and protect CC. Verify J5 VBUS clamp margin, capacitance and hot plug.
* Select and verify the sink controller configuration, dead-battery startup, reverse blocking and input limit. Verify the independent HOST source switch, discharge, overcurrent and AC-loss behavior.
* W15 proposes a [436500315 three-position vertical header](https://www.molex.com/en-us/products/part-detail/436500315) on MAIN, a [436450300 housing](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/436/43645/436450300_sd.pdf) and two [430300007 contacts](https://www.molex.com/en-us/products/part-detail/430300007). Leave position 3 empty and J115.3 unconnected. J6 remains a two-wire termination. Verify current derating, assembly access, cable strain and that neither plug can engage the wrong header even partially. Keep both power paths on hold pending these checks.
* Reconcile MAIN and CORE before connecting the front board. Verify every W08, W13 and W15 terminal again after the change. The existing PCBs are placement studies.
