# R08 · What should power the portable mixer?

[Product concept](../architecture/PRODUCT-CONCEPT.md#where-the-power-goes) · [Research index](README.md) · [Requirements](../REQUIREMENTS.md) · [Tests](../validation/TEST-PLAN.md)

**19 December 2026 · Power architecture proposal** · [Try a setup and change the load](../architecture/power-modes.html)

## What is wired today

The [MAIN netlist](../../hardware/studio/MAIN/netlist.xml) now distinguishes AC-derived DC from the shared input. All paths are schematic proposals. Keep the hardware unpowered. The [firmware policy](../../firmware/README.md) starts with zero power authorizations.

| Boundary | Proposed path | Release condition |
| --- | --- | --- |
| W09 and J109 | AC_24V via D13 to 24V_IN. AC_SENSE upstream of the diode. | Qualify isolation, source discrimination, inrush and absence of reverse current. |
| W08 front USB | J108.2/.3 to STM32 HS. CC1/CC2 to U5. VBUS on .8/.9 reaches U5.23–25 and .32–33. | Review the [TPS25751D application](https://www.ti.com/lit/ds/symlink/tps25751.pdf#page=61) and cold boot from U85. Validate signal integrity and power contacts. |
| Qualified USB input | U5 PPHV to PD_SINK via D14 toward 24V_IN. | Hold D14 open until the accepted 20 V contract, startup, voltage drop, converter range and hardware isolation have been proven. |
| Charging or host | AC-derived input feeds the proposed U86 5 V branch for PP5V. | Leave U86 unpopulated pending output trim, thermal, protection and backfeed review. The existing harness cannot carry the 3 A target. |

## Can several mixers share one AC feed?

**The proposed rack uses one incoming feed at either end.** The [rear panel](../../mechanical/board-fit.html#ac) has a [Neutrik NAC3PX-TOP](https://www.neutrik.com/en/product/nac3px-top). Viewed from the back, the smaller left socket is IN and the larger right socket is OUT. Each mixer has a local isolated AC/DC supply. A factory [NKPF-M interconnection cord](https://www.neutrik.com/en/product/powercon-true1-extension-cord) is the reference for OUT to the next IN. This is an unpowered fit study.

| First mixer | Proposed distribution | Last mixer |
| --- | --- | --- |
| Top of rack | One feed to top IN. Each OUT serves the IN below. | Bottom OUT unused |
| Bottom of rack | One feed to bottom IN. Each OUT serves the IN above. | Top OUT unused |

Never feed both ends, join two inlets, close the chain into a ring or power the rig through an outlet. Removal of a jumper interrupts every downstream unit. LINK B to the next LINK A is a separate audio network. The position of the mains feed does not determine which mixer controls the group.

The [drawing](https://www.neutrik.com/media/12881/download/st-nac3px-top.PDF?v=1) places the two axes 28 mm apart. The shared flange centre is 190 mm from the left and 22 mm down in the rear view. It spans X 159.5–220.5 and Y 4.3–39.7 mm. The nearest LINK B outline ends at X 151.5 mm. The 8 mm gap is a projection. Check both cable collars, latch access, panel edge, earth bond, internal termination space, strain relief and isolation barriers before committing to this chassis. AC stays in the supply bay. Only the isolated 24 V output reaches W09.

**Review boundary.** A through chain has parallel loads. Its upstream path carries the aggregate current. A qualified mains designer must establish the permitted chain from the complete product ratings, protective earth continuity, fault protection, inrush, thermal rise, local switch behaviour, unplugging and applicable compliance tests. A connector rating alone gives no maximum number of mixers. Never use a [male-to-male power lead](https://www.cpsc.gov/Newsroom/News-Releases/2026/CPSC-Warns-Consumers-to-Stop-Using-Male-to-Male-Extension-Cords-Secures-Delisting-Commitments-from-e-Commerce-Platforms).

## Local power and service

[![Desk and rack connections share the switched inlet. W09 feeds MAIN. W11 and W12 serve the fan and probe.](../architecture/visuals/31-power-map.svg)](../../mechanical/board-fit.html#ac)

The rear has two options, with **one supply and one active inlet at a time**. The operator chooses a cord while the system is disconnected. The I/O rocker is local power in both modes. It does not select the source or isolate the rack.

| Use | Lower IEC C14 and rocker | Upper TRUE1 pair | Required behaviour |
| --- | --- | --- | --- |
| Desk | Standard C13 computer cord | Both vacant | Only this BETTY can operate. Neither rack connector may be energised from IEC. |
| Rack | Rigid dock occupies C14 | Dock IN receives the feed. OUT is reserved for the next IN. | Local off stops this mixer. OUT can remain live. No independent desk inlet is accessible. |
| Attempted double connection | A C13 cord blocks the dock | Dock must block the desk plug | Reject any construction that allows simultaneous connection or exposes live parts during withdrawal. |
| USB only or disconnected | Vacant | Vacant | No mains backfeed. USB operation remains a separate development target. |

**Current packaging request.** Both inlets should stay fixed to the product without a removable dock. See the [rear bay comparison](../../mechanical/fixed-inlets.html). The [RPS interface](../../hardware/studio/RPS/handoff/BETTY-RPS.pdf) documents the purchased converter, CN1 boundary and isolated W09 output. A qualified changeover mechanism and plug interlock remain open. The measured selector volume carries no isolation claim. Do not release the panel or energize either study.

**Earlier dock study in the C1 case model.** Retain one [SCHURTER KEB2 4302.2002](https://www.schurter.com/en/datasheet/typ_KEB2.pdf#page=3) switched C14 on the 1.5 mm mixer panel. A removable, enclosed rack accessory carries the [NAC3PX-TOP](https://www.neutrik.com/en/product/nac3px-top) pair and a rigid recessed female C13 interface. This is a custom packaging study. Neither catalog part is a transfer switch.

The dock and the ordinary computer cord compete for exactly one inlet. Only the switched inlet feeds the RPS-65-24. The closed mixer panel above it has no second mains feed. The rack through path belongs wholly to the accessory, upstream of the local switch. Account for the aggregate current and inrush there. Do not rate a chain from the mixer's own consumption. Use an approved external rack distributor with independent cords where continued operation during removal is essential.

### Keeping the blades beside the rocker safe

| Desk cord position | Rack dock fitted |
| --- | --- |
| [![Switched C14 with dock removed](../../mechanical/desk-view.png)](../../mechanical/board-fit.html#ac) | [![Upper TRUE1 IN and OUT on the dock occupying the IEC inlet](../../mechanical/ac-view.png)](../../mechanical/board-fit.html#ac) |

In the 3D viewer open **Assembly layers** and toggle **Rack dock** to compare the two states.

**Keep the study unpowered.** In desk mode the rack connector assembly is absent. In rack mode the C14 blades are inside the dock coupling. In USB-only mode AC is absent. Never connect an independent feed to OUT. Treat the dock and through output as live even with the rocker off. No live insertion or removal is assumed.

**Mechanical exclusion.** The [rack dock](../../mechanical/board-fit.html#ac) seats from the rear. The same volume must be occupied by either the dock nose or the desk plug. The neck is an allowance for a qualified coupler, with no internal contact drawing. Require retention independent of the inlet, controlled alignment, safe partial withdrawal, protection of the unmated dock and protective earth continuity. The two support positions are provisional. Prove that operating and cable loads cannot loosen the coupling.

**Detection and faults.** No relay, GPIO, plug detector or software state selects mains. An AC-good indication may authorize low-voltage loads only. A failed switch, a jammed latch, missing controller power or reverse energy from USB must never expose a live contact.

**Release condition** · A qualified product safety engineer must demonstrate freedom from hazardous voltage or touch current at the unused inlet and at any free plug end, in both rocker positions, through changeover and under credible single faults. Include a stuck contact, absent control power, a partly withdrawn cord, residual charge after disconnection and attempted dual connection. Reject any design that can join the supplies, even transiently. Review the applicable [IEC 62368-1 safeguards](https://webstore.iec.ch/en/publication/69308) and record evidence under [V09](../validation/TEST-PLAN.md). No component approval alone qualifies the assembly.

### When another BETTY is already powered

* **Disconnected lead.** The energised end of a normal supply cord has recessed contacts. No unplugged male pins may be energised. Use approved factory cord sets and an appropriately rated distributor. Treat any connected supply lead as live.
* **Disconnection.** Treat OUT as live whenever the inlet is supplied. A muted mixer, software shutdown or dark display gives no evidence of isolation. A qualified person must isolate and verify the complete supply before service.
* **Backfeed.** No unit may energise another unit’s exposed inlet through LINK, NETWORK, USB, another supply or a proposed output. This also applies when the mixer runs from USB alone. Require independent review of power isolation and reverse-current protection in every supported mode.
* **Metal housing.** The proposed Class I product needs verified protective earthing of accessible conductive parts, touch protection, insulation and fault protection. A LINK shield, audio ground or PCB chassis label cannot establish protective earthing. See [Electrical Safety First on fault protection](https://www.electricalsafetyfirst.org.uk/safety-advice/home-and-people/house-maintenance/earthing-and-bonding/). An [RCD provides secondary protection](https://www.hse.gov.uk/electricity/electricequip.htm). Neither the connector nor the 3D model proves the assembly safe.

Keep C1 unpowered. A qualified electrical safety specialist must review the complete product and its test results before release.

## Requested operating policy

| Setup | Source and USB roles | Required response |
| --- | --- | --- |
| Single box, AC off, qualified PC | PC hosts data and sources an accepted PD contract. BETTY sinks power and enumerates as a USB audio device. | Start locally only after power qualification. Send computer playback to the selected mixer returns and Main or PHONES. Capture the selected local channels. Powered speakers need their own supply. |
| Single box, qualified charger | Sufficient 20 V input contract, no USB data. | Full local functions, Wi-Fi control and wired NETWORK audio. No LINK or USB host. |
| AC and a peripheral | BETTY may source power and host a drive, MIDI or compatible USB audio device. | Enforce class, power and role constraints. Only one partner. |
| Single box, weak or unknown PC output | Keep the main load disconnected. | Require AC. No promised low-power profile. A charging-only cable cannot carry audio. |
| AC and computer connected | Internal supply has priority. Computer stays host. | Use ordinary USB data without a high-power contract. Disable charge export to the PC. Block current between supplies. |
| Two to six linked units | Each uses its own internal supply from its own nominal 230 V AC input. No power sharing, PoE or LINK feed. | Require local AC-good for membership. The NETWORK owner handles group computer audio. Its USB audio covers that unit only. Suppress secondary USB audio. |
| Phone only, charging selected | Healthy internal supply on this box. BETTY sources 5 V after valid sink attach. | Leave audio enumeration off. Aim for up to 3 A, subject to tested reserve. No computer needed. No promise of fast charging. |
| Phone as audio host | Same AC requirement for charging. | The phone must support USB audio host mode. Keep it as host and negotiate a power role swap for charging. On refusal keep audio where possible and report charging unavailable. |

One socket accepts one partner. It cannot simultaneously take PC power and charge a separate phone. A second independently protected port would require a new mechanical and electrical design. The [USB-IF description](https://www.usb.org/usb-charger-pd) explains independent data and power roles. Where app control is unavailable, charge-only mode can use a saved, explicitly enabled preference. Start with output disabled after a fault or unknown configuration.

### Provisional power admission

The PC must **offer power out** on the exact port in use. Its own charging wattage is irrelevant. Use a cable rated for the contract and supporting USB 2.0 data. An illustrative 20 V × 3 A contract gives 60 W at the source, or 54 W at the internal bus with an assumed 90% total delivery efficiency. At 5 V × 3 A the same calculation gives 13.5 W. Neither figure is a measured BETTY load or a guaranteed minimum. The [mode calculator](../architecture/power-modes.html) uses the first example only as a conservative trial profile. Validate the peak demand with startup, RAM, analog rails, headphone drive, thermal derating and margin before choosing an actual threshold. Leave P48 unavailable until its independent protection and power review passes.

**W08 is a blocker.** The [JST ZH family](https://www.jst-mfg.com/product/pdf/eng/eZH.pdf) specifies 1 A with AWG 26. W08 has two VBUS positions and three signal returns. Even ideal sharing would place 1.5 A per VBUS contact at 3 A. Use a qualified high-current interconnect for power and return, or relocate the power stage and split the harness. Check both connector ends, PCB copper, contact imbalance, voltage drop, heating, simultaneous loads and D+/D− integrity. Keep CHASSIS separate from the operating return.

### Power path required for a revision

1. Provide a protected, autonomous sink startup from VBUS with the main rails held off. Validate U5 boot straps, configuration storage, default pin states and negotiation before relying on STM32 firmware. A dead supervisor cannot negotiate its own startup supply.
2. Accept only qualified profiles. Condition the input to the required DC bus and use AC-priority selection with reverse blocking, input current control and inrush management. Verify U60, U61 and every other downstream load over the full transition. Keep the internal 24 V bus isolated from the socket.
3. Use a dedicated regulated 5 V branch from healthy internal power for PP5V. Enable export only on valid attachment with budget and protection active. Enforce mutual exclusion between import and export in hardware. A charge fault must leave the mixer running when AC is healthy.
4. Gate group entry on local supply status. If LINK is plugged into a USB-powered box, stay local and request AC. If AC is lost in a group, inhibit the affected outputs, drop membership and stop charge export. Require explicit standalone restart before taking PC power. No automatic group fallback.
5. On detach, overload, contract loss or rail fault, inhibit outputs before an unsafe rail drop. Release audio only after supply, clocks and configuration are valid. Do not promise uninterrupted transfer. Confirm recovery under [V22](../validation/TEST-PLAN.md#v22-usb-audio-and-charging).

## What changed with internal power

| Criterion | External AC-to-DC adapter | Internal AC-to-DC supply |
| --- | --- | --- |
| Event setup | Secure the adapter and its DC lead as well as the AC lead. | Connect a mains lead to the box. Reserve rear access for it. |
| Carry weight | Weigh the mixer, adapter, both leads and mounting hardware together. | Weigh the mixer with the supply installed, the lead and the same mounting hardware. |
| Space and heat | Provide somewhere for the adapter to sit. Include internal DC conversion losses in the enclosure heat budget. | Allow room and cooling inside the chassis for both mains and DC conversion. |
| Evidence needed | Check retention, voltage drop at the inlet, audio noise, thermal performance and suitability of the adapter for the intended markets. | Review the mains interface, protection, mechanical separation, thermal load and applicable safety requirements with a qualified designer. |

## Power bay selection

**Use a MEAN WELL RPS-65-24 for the next unpowered fit prototype.** This is a complete purchased AC/DC board. Keep six custom PCBs and treat the supply, removable carrier, removable rack dock and panel connectors as a separate service assembly. Do not build a primary converter or relay controller on MAIN. No mains assembly, power rating for the mixer or dock is released.

[![Power bay with the supply, external dock and side exhaust](../../mechanical/bay-view.png)](../../mechanical/board-fit.html#bay)

[Rotate the bay](../../mechanical/board-fit.html#bay) · [Compare the dock and desk inlet](../../mechanical/board-fit.html#ac) · [Try a different load and temperature](../architecture/power-modes.html) · [Check the proposed mounting points](../../mechanical/board-mounts.csv)

| Assembly | Proposed responsibility | Evidence still needed |
| --- | --- | --- |
| Rear panel | Sole KEB2 inlet and two blind dock supports. Keep the rocker accessible with both rack leads present. | Retention, mating tolerance, terminal boots, inrush rating, protection and bonding. |
| Rack dock | Occupies the same C14 as a desk cord. External housing carries the TRUE1 pair. | No released accessory. Review load protection, cable strain, touch safeguards, partial engagement and earth faults. |
| RPS-65-24 | Isolated nominal 24 V, 2.71 A, 65 W. Open frame on a separate carrier. | Insulating enclosure and underside barriers, thermal limits, propagation of faults and end-product EMC. |
| W09 | Isolated DC from CN2 to J109. Keep outgoing and return conductors together. | Candidate JST VHR-4N and VHR-2N housings. Verify the actual equivalents, conductor size, crimp range, contact utilization, strain relief and service loop. |
| MAIN | W09 isolated DC, conversion and audio bypass. J110 fan and J111 probe. | Verify source priority, DC reverse isolation, motor startup, telemetry and local supply noise. No mains control path. |

**Why the carrier changed.** The [drawing, page 4](https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-SPEC.PDF#page=4) allows up to 3 mm below the board. A solid plate 1 mm below it would intrude by up to 2 mm. The new open carrier supports four mounting points. The [geometry review](../../mechanical/PACKAGING.md#pcb-placement-limits) includes the fan bracket, cable exit and lid. The [manufacturer STEP](https://www.meanwell.com/upload/pdf/RPS-65/RPS-65-3D.zip) is an outline model. It cannot verify all lead lengths or insulation.

[![Open carrier and proposed supply with W09 to MAIN, viewed without the reserved volumes](../../mechanical/supply-view.png)](../../mechanical/board-fit.html#bay)

**Fan clearance.** The local supplier models give 4.63 mm between the supply and the fan body. The mated CN1 envelope leaves 8.40 mm below the bracket for the lead exit. That cable bend remains unproven. Verify with an unpowered sample. Keep the panel connectors and fan fixed for this trial.

**Dock comparison.** The supply occupies about 92% of the 78.2 × 54 mm carrier area. The remaining margins are unsuitable for switchgear. Moving the rack connection outside leaves the air path above the module free and removes the need for internal transfer contacts. The dock moves the TRUE1 flange 53 mm rearward, before plug and cable clearance. Test this in a shallow rack.

### Temperature and usable output

At 230 V with horizontal mounting, the [published derating curve](https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-SPEC.PDF#page=3) holds full output through 50 °C, then falls to half at 70 °C. Use air temperature beside the supply inside the loaded rack. A room thermometer cannot establish this value. The example assumes a 35 W peak mixer requirement **including** phantom, all active audio loads, the fan, downstream losses and design margin. Reserve 18 W more for a 15 W export offer. Do not add phantom twice.

| Local air | Supply ceiling | After 35 W mixer | After a further 18 W reserve | Example decision |
| --- | ---: | ---: | ---: | --- |
| 50 °C | 65.00 W | 30.00 W | 12.00 W | Enough budget for USB |
| 55 °C | 56.88 W | 21.88 W | 3.88 W | Small margin |
| 60 °C | 48.75 W | 13.75 W | −4.25 W | Withhold USB export |
| 70 °C | 32.50 W | −2.50 W | −20.50 W | Insufficient for mixer |

These examples do not enable USB export. Qualify for the worst expected sustained conditions before advertising a profile. The present W08 still blocks 3 A. At nominal 65 W and 90% typical conversion efficiency, the supply itself would add about 7.2 W of heat. Include the other converters and the actual internal dissipation in enclosure tests. Never infer an allowable chain length from these DC figures.

**Exhaust.** Keep the existing fan axis. Evaluate the [NF-A4x10 5V PWM](https://www.noctua.at/en/products/nf-a4x10-5v-pwm/specifications) on a protected digital 5 V branch. Its 0.35 W maximum running load excludes branch losses. The [12 V variant](https://www.noctua.at/en/products/nf-a4x10-pwm/specifications) would require another supply. Retest with filter guards, cable boots, rack sides obstructed and fan stalled. First compare passive operation. No powered prototype test is authorized by this study.

**MAIN cooling sheet.** J110 is a keyed 5 V fan header. F1 and C698 support the branch. U90 inverts TIM4 so a reset pull-down requests full speed when logic and fan power are present. J111 takes a remote [10 kΩ NTC](https://www.vishay.com/docs/29049/ntcle100.pdf) on a passive insulated lead. R576 and C699 condition the inlet reading. Keep the probe in low-voltage air, away from the exhaust and the mains compartment. [Policy and tests](../../firmware/README.md#cooling-and-admission) hold permits until the sensor, fan, power margins and fault handling are qualified. Probe location, cable retention, thermal margin and independent hardware shutdown still require verification.

### Audio noise and filtering

The [RPS specification](https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-SPEC.PDF#page=2) allows 120 mV peak-to-peak ripple and noise under its test conditions. That value cannot predict microphone noise. Measure at each point and compare with a quiet isolated DC reference at the same load. No filter value is approved yet.

| Where to look | What to review on MAIN |
| --- | --- |
| J109 and D13 | Keep 24 V and return close. Reserve space for a damped input filter and local energy storage if measurements justify them. Check attach transients and [converter stability](https://www.analog.com/en/resources/technical-articles/design-simulation-input-filter-dc-to-dc-regulators-ltspice.html) across load steps and both supply paths. |
| U60 and U62–U67 | Check 5 V distribution, digital return currents and the dedicated 3V3_A converter. Separate high-current loops from converter references, microphone inputs and clock returns. Keep bypass parts at their assigned pins. |
| U61 dual analog rails | The [TEN 15-2421](https://www.tracopower.com/int/model/ten-15-2421) generates ±5 V and specifies 75 mV peak-to-peak maximum ripple and noise. Measure both rails under asymmetric loads. Evaluate local filtering at preamp and converter loads. A linear regulator needs voltage headroom, so adding one to a nominal 5 V rail cannot preserve 5 V without a supply change. C700 and C701 provide local input storage and bypass at U61. Check effective capacitance under DC bias and loop stability. |
| U80 and U81 | Check the independent phantom branch under all twelve loads, including regulator dropout, bleed and switching transients. Keep protective earth intact throughout noise diagnosis. |
| Fan, U86 and AUX drivers | Check motor commutation, PWM, charger and headphone load steps separately, then together. Keep their high-current returns away from sensitive references. |

Record input-referred noise, A-weighted and unweighted 20 Hz–20 kHz results, FFT spurs at mains harmonics and switching aliases, and output noise with defined gain, source impedance, bandwidth and sample rate. Repeat at 48 and 96 kHz, high mic gain, USB input, local AC, active Wi-Fi, linked Ethernet, P48, headphone and charging loads. Compare fan stopped, starting and at each intended speed. Check for audible beats and thermal drift before populating any optional filter. See [V09 and V11](../validation/TEST-PLAN.md).

**Keep the physical fit mock-up unpowered.** Before any powered prototype, have a qualified designer assess protection, accessible metal and earthing, isolation, spacing, touch safety at vents and the removable cover, fault temperatures, service access and EMC. Review applicable requirements for each intended market, including [IEC 62368-1](https://webstore.iec.ch/en/publication/69308). Component approvals alone cannot establish enclosure or product safety.

## Microphone supply in MAIN

The [schematic](../../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf) has a dedicated Phantom sheet and twelve Feed sheets. This is a circuit proposal. **Keep P48 disabled.** Neither firmware nor an automatic socket-voltage readback is qualified.

1. W09 supplies 24 V. [U80](https://www.tracopower.com/sites/default/files/products/datasheets/thn15wi_datasheet.pdf) uses both ends of an isolated ±24 V secondary, midpoint open. The negative end returns to XLR pin 1 via CHASSIS. Keep the primary return on GND. This audio return cannot substitute for a protective earth bond.
2. [U81](https://www.analog.com/media/en/technical-documentation/data-sheets/lt3012.pdf) trims the raw supply to 1.24 × (1 + 36/1) = 45.88 V nominal. Its divider draws about 1.24 mA. With 0.1% divider resistors and 1.20–1.28 V reference limits, the first-order regulated range is approximately 44.31–47.46 V, before headroom loss and transients. Measure actual minima under load. U87 proposes independent overvoltage cutoff. Prove all tolerances and overshoot against the connector ceiling and verify discharge before release.
3. The STM32 shares I²C with [U82](https://www.ti.com/lit/ds/symlink/tca9535.pdf) at 0x20. P00–P07 request FLEX 01–08 and P10–P13 request 09–12. Confirm all bus addresses and capacitance. On reset, inhibit first and write both output latches low before enabling any port. Clear stale requests on loss of control. Require fresh microphone confirmation after any fault, reset or scene recall.
4. On FLEX 01, [U116](https://www.ti.com/lit/ds/symlink/sn74lvc138a.pdf) Y3 drives the [normally open U117](https://industry.panasonic.com/global/en/products/control/relay/photomos/number/aqy210s) only for an explicit request with XLR and RX selected and TRS, TX and AFE_DISABLE low. The hardware sees XLR receive. Firmware must distinguish a microphone from an XLR line input. A control bit gives no proof that the jack is discharged.
5. The switched feed reaches pins 2 and 3 through separate 6.81 kΩ resistors. Select and verify the pair match. Two 47 µF bipolar capacitors block DC ahead of the protected XLR selector. The 10 kΩ returns set the low-side bias. The 22 kΩ resistor bleeds the feed. TRS bypasses that entire network. Measure leakage, low-frequency response, common-mode rejection, turn-on/off pulses, external phantom and component heating. A lost command, stuck relay or slow discharge must keep drive disabled. Require independent voltage proof before switching direction.

Twelve 10 mA microphones plus twelve 22 kΩ bleeds and the divider draw about 146.3 mA at the target voltage. That is about 6.71 W on P48 before conversion losses. The examples below use a round 48 V and microphone load only. Account separately for bleed, divider, LED, regulator and conversion losses, and simultaneous faults. Check board area for the converter and 24 radial capacitors.

## One load we can estimate

Phantom power supplies compatible microphones over their audio cables. The [DPA current summary](https://www.dpamicrophones.com/mic-university/technology/know-the-basics-about-phantom-power/) gives 7 mA rated and 10 mA maximum per P48 microphone. For an illustrative high-load case, use 10 mA simultaneously on each enabled microphone at a nominal 48 V rail.

| Powered microphone inputs | Current from the 48 V rail | Power drawn from that rail |
| ---: | ---: | ---: |
| 0 | 0 mA | 0 W |
| 1 | 10 mA | 0.48 W |
| 2 | 20 mA | 0.96 W |
| 4 | 40 mA | 1.92 W |
| 6 | 60 mA | 2.88 W |
| 12 | 120 mA | 5.76 W |

`P48 rail load = powered input count × 48 V × 0.010 A`. With a 6/6 patch, at most six positions can power microphones. With all twelve positions assigned to microphone inputs, test the twelve-microphone case. Sends and Main L/R cannot supply phantom. These are rail-side planning figures including the feed network. The converter itself consumes additional power.

For illustration, at **85% assumed** efficiency from the internal 24 V rail to the phantom rail, six powered microphones require about 3.39 W (0.14 A) on that rail and twelve about 6.78 W (0.28 A). Six independently powered modules at those two settings draw an aggregate 17.28 W or 34.56 W from their 48 V rails respectively. Measure efficiency, voltage tolerance, inrush and faults. Include the line drivers in a separate output-heavy load case.

## Connector voltage review

[Neutrik specifies a rated voltage below 50 V for the NCJ6FA-H](https://www.neutrik.com/en/product/ncj6fa-h). The [Schoeps P48 reference, figure 1](https://schoeps.de/fileadmin/user_upload/user_upload/Downloads/Bedienungsanleitungen/Schoeps_Manual_V4_U_DE_1388740809.pdf#page=11) shows 48 V ± 4 V. A supply at the top of that range would reach 52 V. Check the actual maximum voltage across the connector, including no-load operation and transients, against the applicable rating with the manufacturer. Nominal 48 V alone cannot establish compatibility.

Keep phantom off for TRS, XLR line inputs and both output formats. Verify isolation, discharge and tolerance of externally applied phantom on the custom XLR output lead under [V18](../validation/TEST-PLAN.md#v18-socket-direction).

## USB charging budget

The [front USB-C port](../decisions/ADR-004.md) has two independent jobs. The mixer exchanges audio with a host and may also supply a connected load. The host never has to run the mixer. Begin with charging disabled. Target **5 V at up to 3 A** only after the rest of the system has a measured reserve. Leave higher voltage profiles disabled.

| USB load | To the load | From the internal rail at 90% | Converter loss | Left from 65 W after USB and twelve P48 loads |
| --- | ---: | ---: | ---: | ---: |
| Output disabled | 0 W | 0 W | 0 W | 58.22 W |
| Lower example, 5 V × 1.5 A | 7.50 W | 8.33 W | 0.83 W | 49.89 W |
| Target, 5 V × 3 A | 15.00 W | 16.67 W | 1.67 W | 41.55 W |

These estimates use the nominal 65 W DC ceiling before temperature derating, 6.78 W for twelve phantom loads and an assumed 90% conversion efficiency. Divide port watts by 0.90 and subtract that draw and 6.78 W from 65 W. These are estimates of consumption. The policy reserves 18 W for the full USB offer, leaving 40.22 W after the separate 6.78 W phantom allowance. The remainder must cover the entire mixer, including control electronics, switch and cable losses, rail conversion, burst loads, temperature derating and design margin. Measure supply and connector temperature, idle draw and converter interference at the preamps. A 3 A switch rating alone cannot justify advertising 15 W.

Set the advertised current from the worst supported simultaneous workload. If margins are inadequate, reduce the proposed profile before attachment or reconsider the supply. Avoid promising extra power during idle periods that may disappear during a show. Verify the response to a load change or port fault in [V22](../validation/TEST-PLAN.md#v22-usb-audio-and-charging).

## What sets the supply rating

1. For the same show, inventory every [load group](../architecture/PRODUCT-CONCEPT.md#where-the-power-goes). Include the shared Gigabit port, packet processing, both expansion links, dual-band control hotspot, USB 2.0 HS device interface, PD controller, charging converter and its external load, local level control, headphone amplifier and any fan. Compare standalone, linked and master configurations. Record voltage, current under sustained load, startup and peak demand, efficiency and the source for each value. Keep unknowns open.
2. Refer each load to the internal supply output once. For a branch, divide its load power by the combined efficiency of the conversion stages feeding it. Sum simultaneous demands without counting intermediate rails twice. Estimate mains input and dissipation separately using the supply efficiency at each load.
3. Check peak duration, startup behavior, ambient temperature, derating and required margin against candidate supplies. Measure the total with audio, USB and Wi-Fi running together. Compare idle and full load for noise, temperature and output transients.
4. In [V09 and V11](../validation/TEST-PLAN.md), repeat the checks freestanding and in a populated rack. Use the results for [ADR-007 and ADR-008](../decisions/README.md).

## Source notes

| Source checked 13 December 2026 | Evidence and limits |
| --- | --- |
| DPA Microphones, Eddy Bøgh Brixen, [Know the basics about phantom power](https://www.dpamicrophones.com/mic-university/technology/know-the-basics-about-phantom-power/), section “How much current can you draw?”, undated web article | Manufacturer summary of current levels under IEC 61938:2018. Verify the applicable standard and supported simultaneous load during electrical design. |
| [Neutrik combination](https://www.neutrik.com/en/product/nac3px-top) and [cord set](https://www.neutrik.com/en/product/powercon-true1-extension-cord) | Proposed power interface. No completed mains assembly, chain rating or compliance approval. |
| [MEAN WELL RPS-65 drawing](https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-SPEC.PDF#page=2) | RPS-65-24 is the proposed purchased board for fit trials. Verify loading, derating and EMC with the intended mounting and enclosure. |
