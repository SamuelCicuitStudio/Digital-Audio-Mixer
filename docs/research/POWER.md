# R08 · What should power the portable mixer?

[Product concept](../architecture/PRODUCT-CONCEPT.md#where-the-power-goes) · [Research index](README.md) · [Requirements](../REQUIREMENTS.md) · [Tests](../validation/TEST-PLAN.md)

**14 December 2026 · Preliminary estimate · REQ-AUD-002, REQ-HW-002, REQ-HW-003, REQ-USB-005 and REQ-MECH-002**

The [rear panel](../architecture/visuals/03-rear.svg) has a switched IEC C14 inlet. Each mixer gets its own AC lead and internal supply. The computer and mixer links carry no operating-power responsibility. The 24 V figure below is an example **internal** rail. Input range, protection, output rails, continuous rating and peak demand remain open.

## What changed with internal power

| Criterion | External AC-to-DC adapter | Internal AC-to-DC supply |
| --- | --- | --- |
| Event setup | Secure the adapter and its DC lead as well as the AC lead. | Connect a mains lead to the box. Reserve rear access for it. |
| Carry weight | Weigh the mixer, adapter, both leads and mounting hardware together. | Weigh the mixer with the supply installed, the lead and the same mounting hardware. |
| Space and heat | Provide somewhere for the adapter to sit. Include internal DC conversion losses in the enclosure heat budget. | Allow room and cooling inside the chassis for both mains and DC conversion. |
| Evidence needed | Check retention, voltage drop at the inlet, audio noise, thermal performance and suitability of the adapter for the intended markets. | Review the mains interface, protection, mechanical separation, thermal load and applicable safety requirements with a qualified designer. |

The [packaging study](../../mechanical/PACKAGING.md#pcb-placement-limits) uses a 45 W module as a size reference. Allowing a 58 × 91 mm power board reduces the main board from 218 × 90 to 142 × 90 mm. The supply sits between the audio board and the inlet under part of the exhaust path. This makes airflow, weight, noise and access critical checks. The load budget will determine whether this supply class is sufficient.

**Keep the physical fit mock-up unpowered.** Before any powered prototype, have a qualified designer assess protection, accessible metal and earthing, isolation, spacing, touch safety at vents and the removable cover, fault temperatures, service access and EMC. Review applicable requirements for each intended market, including [IEC 62368-1](https://webstore.iec.ch/en/publication/69308). Component approvals alone cannot establish enclosure or product safety. The optional TX installation needs a reviewed service method that keeps mains parts inaccessible.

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

These estimates use a hypothetical 45 W DC budget, 6.78 W for twelve phantom loads and an assumed 90% conversion efficiency. Divide port watts by 0.90 and subtract that draw and 6.78 W from 45 W. The remainder must cover the entire mixer, including control electronics, switch and cable losses, rail conversion, burst loads, optional TX reserve, temperature derating and design margin. Measure supply and connector temperature, idle draw and converter interference at the preamps. A 3 A switch rating alone cannot justify advertising 15 W.

Set the advertised current from the worst supported simultaneous workload. If margins are inadequate, reduce the proposed profile before attachment or reconsider the supply. Avoid promising extra power during idle periods that may disappear during a show. Verify the response to a load change or port fault in [V22](../validation/TEST-PLAN.md#v22-usb-audio-and-charging).

## What sets the supply rating

1. For the same show, inventory every [load group](../architecture/PRODUCT-CONCEPT.md#where-the-power-goes). Include the Gigabit control port, both expansion links, dual-band hotspot, empty FLEX slot and its detection circuitry, USB-C device interface, PD controller, charging converter and its external load, local level control, headphone amplifier and any fan. Compare standalone, linked and master configurations. Record voltage, current under sustained load, startup and peak demand, efficiency and the source for each value. Keep unknowns open.
2. Refer each load to the internal supply output once. For a branch, divide its load power by the combined efficiency of the conversion stages feeding it. Sum simultaneous demands without counting intermediate rails twice. Estimate mains input and dissipation separately using the supply efficiency at each load.
3. Check peak duration, startup behavior, ambient temperature, derating and required margin against candidate supplies. Measure the total with audio, USB and Wi-Fi running together. Compare idle and full load for noise, temperature and output transients.
4. In [V09 and V11](../validation/TEST-PLAN.md), repeat the checks freestanding and in a populated rack. Use the results for [ADR-007 and ADR-008](../decisions/README.md).

## Source notes

| Source checked 13 December 2026 | Evidence and limits |
| --- | --- |
| DPA Microphones, Eddy Bøgh Brixen, [Know the basics about phantom power](https://www.dpamicrophones.com/mic-university/technology/know-the-basics-about-phantom-power/), section “How much current can you draw?”, undated web article | Manufacturer summary of current levels under IEC 61938:2018. Verify the applicable standard and supported simultaneous load during electrical design. |
| [SCHURTER KEB2, pp. 2–3](https://www.schurter.com/en/datasheet/typ_KEB2.pdf#page=2) | Candidate 4302.2002 combines the inlet and unlit two-pole rocker in one rear opening. Confirm the exact variant on a sample. |
| [MEAN WELL IRM-45 mechanical drawing](https://www.meanwell.com/Upload/PDF/IRM-45/IRM-45-SPEC.PDF#page=4) | IRM-45-24 is a size reference. Verify loading, derating and EMC with the intended mounting and enclosure. |

## Optional monitor power

Size the standard supply with a documented reserve for the [future slot](../architecture/WIRELESS-MONITORING.md#motherboard-reservation). Record the empty-slot baseline first. Budget a **single** active TX in the linked system on the module hosting the card. Any module can host it. Check radio peaks, oscillator, regulators, startup, cooling and microphone noise separately from the RX battery. See the [component reference points and battery calculation](WIRELESS-FEASIBILITY.md#electrical-power-and-runtime). No rail rating is selected.
