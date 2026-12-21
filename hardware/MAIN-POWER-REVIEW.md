# MAIN power review • V09-PD

**Unpowered design review. Keep D14 and U86 out of the assembly. Keep P48 disabled.** The screen below follows the intended path and identifies why it cannot be released.

20 V / 3 A targets full local operation. At 15 V / 3 A, confirm limited mode for up to four powered FLEX positions total across P48 and mono headphone AUX. Hold all other contracts, including 20 V / 2.25 A. LINK and USB export require local AC. See [the 91-case budget, U91 current-limit conflict and U61 alternatives](../docs/architecture/USB-POWER.md).

The MAIN detail renderer translates the exact assembly instruction `HOLD / do not fit` into a native KiCad do-not-populate flag. Check `handoff/review.json` for D14 and U86 under `excludedFromOrder` after each export. Their symbols and nets remain in the design. D13 and J109 stay in the order study. The hardware audit rejects a missing exclusion. These flags alone cannot authorize assembly.

A qualified USB-C source should run one mixer with Main L/R, stereo PHONES and any valid partition of its twelve FLEX sockets. A socket assigned to an AUX headphone send is unavailable for P48. Include 12 mics, 8 mics plus 4 sends and 12 sends in the qualification matrix. A PC may also transport audio and management. On a wall charger, control remains over Wi-Fi or NETWORK. LINK requires local AC on each mixer. Source VBUS and charging require AC, a separate qualified power allocation and explicit permission. There is no battery or promised uninterrupted transfer.

## Trace the input to the loads

| Sheet | Drawn path | Decision |
| --- | --- | --- |
| 49, 35, 36 | W08 to J108.2/.3 to U2.B9/.A9 for D−/D+. J108.5/.6 to U5.28/.29 for CC1/CC2. W13 J113.1 to U5.23–25, .32/.33 for VBUS. | J108.1/.4/.7 return to GND. Keep J108.8 on CHASSIS. Verify both ends and the complete high-speed path. |
| 36 | U5.16/.17 on PD_BOOT_SDA/SCL to U85.5/.6. U85 write protect high and power from PD_LDO33. U5.8/.9 share PD_SDA/SCL with U82 and the supervisor. | Preprogram U85 off board and verify the image. Check controller operation before 3V3 or firmware starts. U5.10 is grounded as an unused target interrupt. A host must poll for status. Pin 18 is the separate pulled-up controller IRQ. |
| 53 | U5.20–22 PPHV → PD_SINK → U91 → PD_PROTECTED → D14.2 → D14.1 → 24V_IN. Independently RPS W09 → J109.1 AC_24V → D13.2 → D13.1 → 24V_IN. | D14 is held open. 24V_IN is the common **unregulated** DC bus. No mains comes to MAIN. R562/R292 feed AC_SENSE on U82.P14 upstream of D13. A valid USB contract need not raise AC_SENSE. |
| 53 | AC_24V → U86.2 → U86.4 PD_5V → U5.34/.35 PP5V. | This is the separate AC-only USB output path. U86 is held open. It supplies no mixer rail or P48 generator. |
| 53–54 | 24V_IN → U60.1/.16 → 5V → U62–U67 and other digital loads. In parallel 24V_IN → U61.1 → AVP5/AVN5. | Check start-up, EN and PG behavior, effective capacitance and converter sequencing under slow ramps and partial power. The [TPSM63606 pin table](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf#page=3) supports open SW and VCC pins and an internal bootstrap path. VLDOIN uses the 5 V output. Verify switching noise and transient load. |
| 55 | 24V_IN → U80.1 → U80.3 PH_RAW → U81.13/.14 → U81.3/.4 PH_REG → U87.1/.2 → U87.15/.16 P48. | U80.5 returns to CHASSIS and XLR pin 1. U80.4 midpoint and .6 remote are open. U87 PH_RTN remains distinct from CHASSIS. Source generation has no AC-only prerequisite. |
| 51 and each FLEX | U82 at 0x20 maps P00–P07 and P10–P13 to P48_REQ01–12. U116…U226 in steps of ten select Y3. U117…U227 switch the two feed legs per socket. | Require an explicit request, XLR and RX high, TRS and TX low, AFE_DISABLE low. Clear requests before enabling outputs. Check veto timing with the analog rails invalid and throughout reset. |

The [RPS study](source/BETTY-RPS.json) maps J2.2 to J109.1 and J2.3 to J109.2. An individual supply and return contact carry all the load on this proposed W09 assembly. Compare the [RPS-65-24 nominal 2.71 A](https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-spec.pdf#page=2) with the actual cable, terminations, voltage drop, inrush and thermal conditions. The [JST VH series rating](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf#page=1) depends on contact, header and wire selection. Include concurrent AC-only USB export in the RPS budget. A module nameplate cannot approve this harness.

## Why USB operation is held

* W08 now carries USB signals, ground references and chassis. Review the separate 20 AWG W13, solder joints, clamp, Micro-Fit mate, return sharing, actual drop, fault current and cable heating.
* [TPS25751D Table 8-6](https://www.ti.com/lit/ds/symlink/tps25751.pdf#page=45) selects SafeMode. Confirm a verified U85 patch before any load. U5.5 to U91.13 proposes a default-off gate. Exact contract readback, AC priority, reverse isolation, transient protection, current limits and fail-off remain open. Never assume the gate follows a qualifying contract without proof.
* Evaluate the minimum and maximum bus voltage across source tolerance, cable, W13, U5, the input protection and D14. Use measured drops at each operating corner. Diode loss equals current times its forward drop. Cable loss includes current squared times resistance. Verify AC insertion, loss of AC during export, brownout, short, thermal faults, VBUS discharge and absence of backfeed with both sources attached. Invalidate permissions immediately on uncertainty. Re-arm deliberately after validating the new source.
* The earlier [TEN 15-2421](https://www.tracopower.com/int/model/ten-15-2421) required 18–36 V. A nominal 20 V leaves 2 V for every upstream loss and source tolerance. The proposed U61 [THN 15-2421WI](https://www.tracopower.com/sites/default/files/products/datasheets/thn15wi_datasheet.pdf) accepts 9–36 V. Its +5 V and −5 V outputs each have a 1.5 A rating, with a 15 W combined ceiling before thermal derating. Pin 2 and output COM pin 4 both go to GND. Pins 3 and 5 feed AVP5 and AVN5. Open pin 6 enables it. Verify actual asymmetric loading and noise at all AUX settings. At 15 W and the typical 85% efficiency, input would be about 17.65 W and internal heat about 2.65 W. This is a sensitivity calculation.
* U80 uses the same family with two 24 V outputs in series and a 315 mA rating. Both modules need a thermal study, including the manufacturer's 2.5%/K derating above 60 °C under the stated airflow. Both turn on whenever the bus reaches their start-up range. The wider input window improves margin and does not itself qualify a low-power PD profile.

## House and private listening

Follow [MAIN sheets 31–33](studio/MAIN/handoff/BETTY-MAIN.pdf#page=31). The house and the engineer now have separate analog chains. Listening to Main uses a digital selection in the cue path. There is no permanent analog tap across the line outputs.

| DAC1 channels | Serializer slots | Differential path | Output |
| --- | --- | --- | --- |
| U33 OUT5/6 | 12/13 overall, 4/5 on lane 1 | MIX through U240/U241, then MON | U242 to W01/W02 and the two fixed Main sockets |
| U33 OUT7/8 | 14/15 overall, 6/7 on lane 1 | CUE through U244/U245, then LISTEN | R218–R225 and U243 to J103, W03 and the stereo HP board |

Converter channels count from one. Slot numbers count from zero. Check [CS4308P](https://statics.cirrus.com/pubs/proDatasheet/CS4308P_DS1317A3.pdf) configuration and the sign of each differential pair against the serializer. U33 pads 27/26 carry left cue and 25/24 carry right. C705/C707 and C713/C715 isolate the two output pairs before the headphone stage. Verify gain, settling, capacitor polarity, load stability, thermal dissipation and residual DC at the jack.

U43.6 translates the common permission from U1. The two [U246 AND gates](https://www.ti.com/lit/ds/symlink/sn74lvc2g08.pdf#page=3) pass separate requests under that permission. R293/R294 and R589–R591 bias the requests, outputs and permission low. Check the [U242 channel truth table](https://www.ti.com/lit/ds/symlink/tmux7412f.pdf#page=36) and [U243 enable behavior](https://www.ti.com/lit/ds/symlink/opa1622.pdf#page=16) against actual thresholds and supply ramps.

| OUT_PERMIT | U82 P15 | U82 P16 | U242 LINE_EN | U243 PHONES_EN |
| --- | --- | --- | --- | --- |
| 0 | Either | Either | 0 | 0 |
| 1 | 0 | 0 | 0 | 0 |
| 1 | 0 | 1 | 0 | 1 |
| 1 | 1 | 0 | 1 | 0 |
| 1 | 1 | 1 | 1 | 1 |

This is the requested logic at the schematic pins. It does not guarantee silence. The [TCA9535](https://www.ti.com/lit/ds/symlink/tca9535.pdf#page=16) starts with inputs. U82 at 0x20 reserves port 1 bits 0–3 for four P48 channels, bit 4 for AC_SENSE input, bits 5/6 for line and cue requests and bit 7 as a spare input. Write inactive latches before setting output directions. Serialize writes across the entire port and preserve unrelated phantom bits. Keep both outputs inhibited on lost control, stale state and reset. Prove that a stuck request cannot re-enable audio after a fault. Verify LINE_FAULT_N response and an independent hard mute with no valid rails.

The supervisor still needs the output sequence and level ramp. Start at digital silence, verify the converter and clock state, then enable the selected path and ramp only the intended bus. Test PHONES with Main muted and the reverse. Check J104 through the STM32 level input without changing house gain. The existing C1 build needs no extra FPGA GPIO or serial lane for this path.

## Solid-state FLEX switching

**No mechanical signal relays.** On [Aux01](studio/MAIN/handoff/BETTY-MAIN.pdf#page=5), U313 switches both legs of the TRS jack. The same circuit repeats through U423. U110 and U111 still handle the normal input and line path on [Flex01](studio/MAIN/handoff/BETTY-MAIN.pdf#page=4). The [AQY210S PhotoMOS](https://industry.panasonic.com/global/en/products/control/relay/photomos/number/aqy210s) at U117 switches DC in the XLR phantom feed. Neither that supply nor its bleeder is connected to TRS.

U83 and U84 provide separate SEL and ARM requests for each socket. U310 asserts HP_N low only on SEL with TX and T asserted and RX, X and P48_REQ clear. U311 passes T to LINE_T with SEL low. It passes ARM to HP_EN only when HP_N is low. Pull resistors define the disconnected states. T comes from the existing AFE veto. No additional cable, converter slot or processor pin is needed.

| T | HP_EN, LINE_T | [U313 selection](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX14778.pdf#page=11) | At the jack |
| --- | --- | --- | --- |
| 0 | Either | Both enables low | Open in normal powered operation |
| 1 | 0, 0 | A0 and B0 left unused | No audio during selection |
| 1 | 0, 1 | A1 and B1 | Balanced TRS input or line output |
| 1 | 1, 0 | A2 and B2 | Separate U312 outputs for tip and ring, same mono mix |
| 1 | 1, 1 | A3 and B3 left unused | No audio on conflicting address bits |

The [source checks](audit.py) cover both poles in all 128 stable combinations per socket. They cannot measure decoder skew, rail sequencing, off-state leakage or switching noise. The upstream XLR, TRS and RX, TX pairs still need independent exclusion and physical feedback. Invalid simultaneous normal-path commands are not made safe by this selector.

Keep the signal muted, assert the veto and clear ARM before changing SEL. Reject P48, stored voltage, ambiguous loads and unconfirmed paths. Require a settled supply and known route before releasing the veto. ARM connects the drivers and enables them together. Keep digital silence until verified DC, protection and settling permit a controlled ramp. Clear ARM before deselecting headphones. Never restore ARM from a scene. Missing proof must block activation. This sequence is a firmware requirement. There is no working per-jack sense circuit yet.

### Headroom and protection

* The [MAX14778ETP+ electrical table](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX14778.pdf#page=3) lists ±25 V signals and ±300 mA continuous switch current. At the 1 V RMS, 32 Ω example below, each pole carries 44.2 mA peak. Budget 1.5 Ω per switch at the E-grade limit plus the nominal 2.2 Ω series resistor. The driver needs about 1.116 V RMS for 1 V RMS at the load. At 1 V RMS before this resistance the load sees about 0.896 V RMS or 25.1 mW. Check the resulting source impedance, distortion, short-circuit current and frequency response with the intended loads. This estimate excludes cable and amplifier impedance.
* Reserve up to 120 mA on 3V3 for twelve selectors at 10 mA each in the specified low-supply enabled condition, about **0.396 W** at 3.3 V. Count this load once on either supply. Measure inrush and noise from twelve charge pumps, particularly in high-gain microphone mode. Compare total cost, board space and thermal performance with the full BOM.
* Follow the [pin drawing](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX14778.pdf#page=10). For U313, C719 and C720 are 100 nF, 50 V directly from VP and VN to GND. C721 is 1 µF on VDD. Route pin 4 to VN and tie exposed pad 21 to that same local VN. Keep this copper separate from ground and from every other selector. Check effective capacitance at bias and temperature.
* **TRS is not a 48 V input.** The selector sits ahead of the line protection. Require a reviewed external fault and transient protection design before any connection. With VDD absent the [unpowered device](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX14778.pdf#page=12) can charge its pump capacitors from the jack. Check the 300 mA absolute limit and 3 V/µs restriction with 100 nF. Check powered and unpowered hot-plug, sleeve faults, insertion shorts, simultaneous inputs, backfeed and ESD. Do not infer galvanic isolation, safe external phantom tolerance or safe unplugging from the logic table.

## Audio rail headroom

Run `python hardware/main_power.py` from the repository root to reproduce the thirteen FLEX partitions. It reads the current MAIN part and pin inventory. The model assumes every unused send socket is a microphone with P48. A larger number of headphone sends means fewer microphones. Main L/R and the separate stereo PHONES remain present in every case.

The [control plan's sizing example](../docs/architecture/CONTROL-PLAN.md) uses 1 V RMS at a 32 Ω resistive load per earpiece. There are 26 earpieces with twelve dual-mono sends plus stereo PHONES. This calculation illustrates a demanding electrical load. It establishes no listening level, supported impedance or measured output.

| Always powered or enabled in the 12-send example | Typical positive rail | Typical negative rail magnitude |
| --- | ---: | ---: |
| 12 [PGA2500](https://www.ti.com/lit/ds/symlink/pga2500.pdf#page=3) including VD− via each VDN feed | 360 mA | 372 mA |
| 28 dual [OPA1652](https://www.ti.com/lit/ds/symlink/opa1652.pdf#page=7) at 2 mA per amplifier | 112 mA | 112 mA |
| 13 dual [OPA1622](https://www.ti.com/lit/ds/symlink/opa1622.pdf#page=6) at 2.6 mA per enabled amplifier | 67.6 mA | 67.6 mA |
| Partial quiescent total | 539.6 mA | 551.6 mA |

Each sine wave draws 44.2 mA peak. At the same phase, all 26 add about 1.149 A to one rail at the crest and the opposite rail half a cycle later. Approximate peaks of **1.69 A and 1.70 A exceed the 1.5 A per-rail rating**. The ideal class B average of this incremental current per rail is 1.149 / π A. Combined with the listed quiescent currents this is about 9.11 W average on the two U61 outputs. The peak screen flags 10, 11 and 12 simultaneous AUX headphone sends with PHONES. Lower counts still require qualification. A peak above the continuous rating calls for transient and thermal analysis. It cannot predict the response of the converter or local capacitors.

The screen omits the 25 [TMUX7412F](https://www.ti.com/lit/ds/symlink/tmux7412f.pdf#page=8) switches, signal and line loads, current through feedback components, quiescent variation, converter losses and bypass dynamics. Include these before selecting a module. The [THN dual-output cross-regulation specification](https://www.tracopower.com/sites/default/files/products/datasheets/thn15wi_datasheet.pdf#page=2) reaches 5% at its 25% / 100% asymmetric test point. That alone consumes the PGA2500's 4.75–5.25 V supply window around 5 V. Verify both rails at the farthest preamp including ripple, connector drops and low-frequency coherent peaks. Review higher current capability or a qualified output envelope with the intended audio load. This is a shared AC and USB design hold.

## Phantom review

For FLEX 01, follow U117 to F01_P48_FEED, then R299/R301 at 6.81 kΩ to the two XLR legs ahead of C598/C599. R298 at 22 kΩ bleeds the switched node. Check the same pair topology across all twelve channels. Distinguish the PhotoMOS command from actual voltage at a jack.

* U81's [LT3012 reference limits](https://www.analog.com/media/en/technical-documentation/data-sheets/lt3012.pdf#page=3) give a nominal 1.24 × (1 + 36/1) = 45.88 V before adjustment current. A nominal 48 V raw source leaves 2.12 V for ripple, regulation and dropout. At 1.28 V reference the ideal setpoint reaches 47.36 V.
* U87's [TPS26601 thresholds](https://www.ti.com/lit/ds/symlink/tps2660.pdf#page=7) with 392 kΩ / 10 kΩ give a rising trip of about 47.84 V typical and 47.03–49.25 V at comparator limits, even before resistor tolerances. The low trip overlaps the high regulator setting. Resolve this margin jointly with the 50 V peak requirement, resistor drift, leakage, adjustment current, PH_RTN offset, ripple and transients. Simply increasing the threshold could compromise peak protection. The 60.4 kΩ resistor gives a nominal breaker threshold of 12 / 60.4 + 0.03 ≈ 0.229 A. This does not guarantee protection of individual branches. Verify latch-off, overload and recovery per [Table 1 and Eq. 4](https://www.ti.com/lit/ds/symlink/tps2660.pdf#page=22). U87 MODE is open and FLT/IMON are unused.
* In a 10 mA/mic example, twelve mics and twelve bleeders at 45.88 V take about 145 mA. Adding the 1.24 mA regulator divider gives roughly 146.3 mA before other bias and quiescent loads. At 48 V and the typical 91% conversion efficiency this component of the bus demand is about 7.72 W. Include gate drive and control on their own rails. Calculate actual full-mixer input for each legal FLEX mix with digital, analog, headphone, fan, startup and temperature allowances. Never count the same rail power twice.
* A balanced 10 mA mic splits current to 5 mA per feed resistor. Ignoring cable and PhotoMOS drops leaves about 11.83 V common mode at that loaded microphone. In a hard short, one 6.81 kΩ resistor at 50 V would dissipate about 0.37 W. Verify the specified 0.5 W part in its final thermal environment, including simultaneous faults and matching between legs.
* U82.P14 senses only AC input. There is no per-jack voltage readback. P48 switches and bleeders cannot prove the jacks discharged or detect a shorted switch. Before enabling, define independent safe inhibition, fault reporting and verified voltage decay, including cable capacitance, transitions, switch faults, brownouts and unplug cases. Mute before any change and block the next direction until discharge is proven.

## Placement and hierarchy

The 25.4 mm square THN bodies use the same 26.9 mm square courtyard and six through-hole leads. Follow the [manufacturer drawing](https://www.tracopower.com/sites/default/files/products/datasheets/thn15wi_datasheet.pdf#page=4) for lead placement and the area beneath each module. Use hardware/main_space.py to screen current mechanical reservations, then verify the complete PCB and enclosure including solder tails, opposite-face copper, fan path, plug service and cooling. The axis-aligned sweep of the 142 × 92 mm outline, two recesses, MAIN part and mount bounds, service volume and current package seats found **no front site** for even a single body. With both faces reserved it found no site at either size. A rear-only 26.9 mm square candidate centred at local (13.45, 50.45) mm excludes the opposite face from that test. Do not assign it. Repartition the converter area, revise the mechanical plan or identify a smaller qualified converter pair before freezing placement. This is a screening result for the current seats and assumptions. Arbitrary rotation and changed seats require a new search.

The [THM 30-2421WI](https://www.tracopower.com/model/thm-30-2421wi) provides a higher-current comparison for U61. The same sweep tested a nominal 50.8 × 25.4 mm body at 0° and 90°. Neither orientation clears the front or both faces together. Ignoring the front gives rear-only candidates centred at (25.40, 49.70) and (20.70, 44.65) mm respectively. Neither is a qualified through-hole location. Repartition the power area before choosing a footprint. Do not use its catalog efficiency to release the PD limits.

R233 pulls FPGA U1.U22 (PUDC_B) to the 1.8 V bank rail through a nominal 1 kΩ, the upper value specified in [AMD UG475, p. 22](https://docs.amd.com/api/khub/documents/kHyYQ6XzXnQwR2O~gaV~MQ/content#page=22). Check tolerance before release because the 1% part can reach 1.01 kΩ. The strap is grouped with U4, the configuration flash. U2 now displays PA13 and PA14 without the partial alternate-function names. SWDIO and SWCLK keep their assigned balls.

The generated design retains distinct native sheet identities and unique physical references. The installed Studio version generates separate native child files for repeated circuit instances. The repeated channel generator supplies the same FLEX/AUX layout for twelve channels without aliasing their nets. The root and DC map direct readers to the physical paths. Page numbers remain unchanged.
