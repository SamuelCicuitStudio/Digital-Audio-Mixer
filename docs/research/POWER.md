# R08 · What should power the portable mixer?

[Product concept](../architecture/PRODUCT-CONCEPT.md#where-the-power-goes) · [Research index](README.md) · [Requirements](../REQUIREMENTS.md) · [Tests](../validation/TEST-PLAN.md)

**19 December 2026 · Power architecture proposal** · [Try a setup and change the load](../architecture/power-modes.html)

## What is wired today

The [MAIN netlist](../../hardware/studio/MAIN/netlist.xml) has one operating input. W09 feeds J109.1 and the 24V_IN net for U60, U61 and U80. The upstream isolated supply and mains installation are unapproved. Keep this prototype unpowered. The USB daughterboard reaches MAIN through [W08](../../hardware/studio/harness.csv).

| MAIN terminals | What the design contains | What is missing |
| --- | --- | --- |
| J108.2 and .3 | D− and D+ go to STM32 U2.B9 and U2.A9 | Protected High-Speed path qualification, UAC2 firmware, host tests and audio transport |
| J108.5 and .6 | CC1 and CC2 reach U5.28 and .29 | Validated controller configuration, attach and role handling |
| J108.8 and .9 | Receptacle VBUS reaches U5.23–25 | Rated input and return path, protection and cold-start qualification |
| U5.20–22 | PPHV ends on PD_SINK | Regulated path into the operating supply |
| U5.34–35 | PP5V ends on PD_5V | Regulated 5 V source with its own current and thermal budget |
| U5.32–33 | PD_LOCAL ends at C588 | Review connector-side VBUS topology, discharge and bypass against the D variant application diagram |

A computer cable alone cannot run this board. A phone cannot charge from this circuit. A data connection in a schematic also cannot demonstrate a working sound card. The control and power drawing is a proposal. [TI pin functions and applications](https://www.ti.com/lit/ds/symlink/tps25751.pdf#page=5) distinguish VBUS_IN, PPHV, PP5V and VBUS. The [TPS25751D](https://www.ti.com/product/TPS25751) supports dead-battery operation and separate switched paths. It does not convert a low-voltage contract to the system rail.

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

The rear has two options, with **one supply and one active inlet at a time**. The operator chooses a cord while the system is disconnected. The I/O rocker is local power in both modes. It does not select the source or isolate the rack.

| Use | Lower IEC C14 and rocker | Upper TRUE1 pair | Required behaviour |
| --- | --- | --- | --- |
| Desk | Standard C13 computer cord | Both vacant | Only this BETTY can operate. Neither rack connector may be energised from IEC. |
| Rack | No cord, rocker available | IN receives the feed, OUT reserved for the next IN | Local off stops this mixer. OUT can remain live. The IEC blades must stay isolated. |
| Both sources connected or ambiguous | Invalid | Invalid | Require a physical interlock or independently qualified exclusion of simultaneous inputs. Inhibit local operation on conflict. Treat all attached circuits as live. |
| USB only or disconnected | Vacant | Vacant | No mains backfeed. USB operation remains a separate development target. |

**Hardware decision still open.** The [KEB2 data sheet](https://www.schurter.com/en/datasheet/typ_KEB2.pdf#page=1) lists the usual prewired construction and an unwired option by request. Use the latter as a mechanical reference. The stock 4302.2002 does not by itself provide a common rocker or source isolation for this application. Obtain the exact variant, switch duty and terminal drawing before tooling.

Never parallel the inlets. Specify a suitably rated, independently interlocked [open-transition transfer](https://download.se.com/files?amp%3Bp_enDocType=Catalog&p_Doc_Ref=2700CT1101#page=90) or a mechanically exclusive alternative. A qualified designer must verify input separation with either supply present, fault conditions, protective earth continuity, touch protection, switch inrush duty, strain relief, servicing and the through path. Software and warning labels cannot provide this isolation. No transfer device, mains wiring or powered operation has been approved. Use an approved rack distributor with independent leads if removal of any mixer must leave the others running.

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
| Single box, weak or unknown PC output | Keep the main load disconnected. | Require AC. No promised low-power profile. A charging-only cable cannot carry audio. |
| AC and computer connected | Internal supply has priority. Computer stays host. | Use ordinary USB data without a high-power contract. Disable charge export to the PC. Block current between supplies. |
| Two to six linked units | Each uses its own internal supply from its own nominal 230 V AC input. No power sharing, PoE or LINK feed. | Require local AC-good for membership. The NETWORK owner handles group computer audio. Its USB audio covers that unit only. Suppress secondary USB audio. |
| Phone only, charging selected | Healthy internal supply on this box. BETTY sources 5 V after valid sink attach. | Leave audio enumeration off. Aim for up to 1.5 A, subject to tested reserve. No computer needed. No promise of fast charging. |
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

The [packaging study](../../mechanical/PACKAGING.md#pcb-placement-limits) turns a 76.2 × 50.8 × 24 mm RPS-65-24 envelope crosswise on a 78.2 × 54 mm tray beside MAIN. This leaves the rear free for both inlets. It is an open-frame supply. Confirm its protective enclosure, fasteners, underside isolation, terminals, thermal performance and conducted noise before selection. The 43 × 25 × 23 mm selector allowance is provisional. The example 45 W budget below is independent of the mechanical reference.

**Keep the physical fit mock-up unpowered.** Before any powered prototype, have a qualified designer assess protection, accessible metal and earthing, isolation, spacing, touch safety at vents and the removable cover, fault temperatures, service access and EMC. Review applicable requirements for each intended market, including [IEC 62368-1](https://webstore.iec.ch/en/publication/69308). Component approvals alone cannot establish enclosure or product safety.

## Microphone supply in MAIN

The [schematic](../../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf) has a dedicated Phantom sheet and twelve Feed sheets. This is a circuit proposal. **Keep P48 disabled.** Neither firmware nor an automatic socket-voltage readback is qualified.

1. W09 supplies 24 V. [U80](https://www.tracopower.com/sites/default/files/products/datasheets/thn15wi_datasheet.pdf) uses both ends of an isolated ±24 V secondary, midpoint open. The negative end returns to XLR pin 1 via CHASSIS. Keep the primary return on GND. This audio return cannot substitute for a protective earth bond.
2. [U81](https://www.analog.com/media/en/technical-documentation/data-sheets/lt3012.pdf) trims the raw supply to 1.24 × (1 + 36/1) = 45.88 V nominal. Its divider draws about 1.24 mA. With 0.1% divider resistors and 1.20–1.28 V reference limits, the first-order regulated range is approximately 44.31–47.46 V, before headroom loss and transients. Measure actual minima under load. Provide independent protection against overshoot or a shorted regulator before release.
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

The [front USB-C port](../decisions/ADR-004.md) has two independent jobs. The mixer exchanges audio with a host and may also supply a connected load. The host never has to run the mixer. Begin with charging disabled. Trial **5 V at 1.5 A** only after the rest of the system has a measured reserve. Leave higher voltage profiles disabled.

| USB load | To the load | From the internal rail at 90% | Converter loss | Left from 45 W after USB and twelve P48 loads |
| --- | ---: | ---: | ---: | ---: |
| Output disabled | 0 W | 0 W | 0 W | 38.22 W |
| First trial, 5 V × 1.5 A | 7.50 W | 8.33 W | 0.83 W | 29.89 W |
| Comparison, 5 V × 3 A | 15.00 W | 16.67 W | 1.67 W | 21.55 W |

These estimates use a hypothetical 45 W DC budget, 6.78 W for twelve phantom loads and an assumed 90% conversion efficiency. Divide port watts by 0.90 and subtract that draw and 6.78 W from 45 W. The remainder must cover the entire mixer, including control electronics, switch and cable losses, rail conversion, burst loads, temperature derating and design margin. Measure supply and connector temperature, idle draw and converter interference at the preamps. A 3 A switch rating alone cannot justify advertising 15 W.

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
| [MEAN WELL RPS-65 drawing](https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-SPEC.PDF#page=2) | RPS-65-24 is the compact mechanical reference. Verify loading, derating and EMC with the intended mounting and enclosure. |
