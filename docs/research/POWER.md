# R08 · What should power the portable mixer?

[Product concept](../architecture/PRODUCT-CONCEPT.md#where-the-power-goes) · [Research index](README.md) · [Requirements](../REQUIREMENTS.md) · [Tests](../validation/TEST-PLAN.md)

**13 December 2026 · Preliminary estimate · REQ-AUD-002, REQ-HW-002, REQ-HW-003 and REQ-MECH-002**

The [rear panel](../architecture/visuals/03-rear.svg) shows one DC inlet. This study assumes 24 V for comparison. The supply arrangement affects how much the engineer carries, what must fit behind the rack and where heat is dissipated. The power rating remains open.

## Two arrangements to compare

| Criterion | External AC-to-DC adapter | Internal AC-to-DC supply |
| --- | --- | --- |
| Event setup | Secure the adapter and its DC lead as well as the AC lead. | Connect a mains lead to the box. Reserve rear access for it. |
| Carry weight | Weigh the mixer, adapter, both leads and mounting hardware together. | Weigh the mixer with the supply installed, the lead and the same mounting hardware. |
| Space and heat | Provide somewhere for the adapter to sit. Include internal DC conversion losses in the enclosure heat budget. | Allow room and cooling inside the chassis for both mains and DC conversion. |
| Evidence needed | Check retention, voltage drop at the inlet, audio noise, thermal performance and suitability of the adapter for the intended markets. | Review the mains interface, protection, mechanical separation, thermal load and applicable safety requirements with a qualified designer. |

For a first layout, use the external option. At equal input power, a 24 V feed carries half the current of a 12 V feed (`I = P / V`). Revisit that choice after comparing the actual conversion losses, inlet, cable and supply availability. Neither arrangement has been validated.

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

For illustration, at **85% assumed** efficiency from the 24 V inlet to the phantom rail, six powered microphones require about 3.39 W (0.14 A) at the inlet and twelve about 6.78 W (0.28 A). Six independently powered modules at those two settings draw an aggregate 17.28 W or 34.56 W from their 48 V rails respectively. Measure efficiency, voltage tolerance, inrush and faults. Include the line drivers in a separate output-heavy load case.

## Connector voltage review

[Neutrik specifies a rated voltage below 50 V for the NCJ6FA-H](https://www.neutrik.com/en/product/ncj6fa-h). The [Schoeps P48 reference, figure 1](https://schoeps.de/fileadmin/user_upload/user_upload/Downloads/Bedienungsanleitungen/Schoeps_Manual_V4_U_DE_1388740809.pdf#page=11) shows 48 V ± 4 V. A supply at the top of that range would reach 52 V. Check the actual maximum voltage across the connector, including no-load operation and transients, against the applicable rating with the manufacturer. Nominal 48 V alone cannot establish compatibility.

Keep phantom off for TRS, XLR line inputs and both output formats. Verify isolation, discharge and tolerance of externally applied phantom on the custom XLR output lead under [V18](../validation/TEST-PLAN.md#v18-socket-direction).

## What sets the adapter rating

1. For the same show, inventory every [load group](../architecture/PRODUCT-CONCEPT.md#where-the-power-goes). Include the Gigabit control port, both expansion links, dual-band hotspot, empty FLEX slot and its detection circuitry, USB-C device interface, summary display and Main headphone jack. Compare standalone, linked and master configurations. Record voltage, current under sustained load, startup and peak demand, efficiency and the source for each value. Keep unknowns open.
2. Refer each load to the DC inlet once. For a branch, divide its load power by the combined efficiency of the conversion stages feeding it. Sum simultaneous demands without counting intermediate rails twice. Account for cable loss and the lowest allowed input voltage.
3. Check peak duration, startup behavior, ambient temperature, derating and required margin against candidate supplies. Measure the total with audio, USB and Wi-Fi running together. Compare idle and full load for noise, temperature and output transients.
4. In [V09 and V11](../validation/TEST-PLAN.md), repeat the checks freestanding and in a populated rack. Use the results for [ADR-007 and ADR-008](../decisions/README.md).

## Source notes

| Source checked 13 December 2026 | Evidence and limits |
| --- | --- |
| DPA Microphones, Eddy Bøgh Brixen, [Know the basics about phantom power](https://www.dpamicrophones.com/mic-university/technology/know-the-basics-about-phantom-power/), section “How much current can you draw?”, undated web article | Manufacturer summary of current levels under IEC 61938:2018. Verify the applicable standard and supported simultaneous load during electrical design. |
| MEAN WELL, [GST90A-SPEC, 3 April 2026, pp. 1–2](https://www.meanwell.com/Upload/PDF/GST90A/GST90A-SPEC.PDF#page=2), output table for GST90A24-P1M | An example of an enclosed 24 V adapter rated at 3.75 A (90 W). This confirms a supply class exists. Its rating, plug and suitability for the mixer remain unselected. |

## Optional monitor power

Size the standard supply with a documented reserve for the [future slot](../architecture/WIRELESS-MONITORING.md#motherboard-reservation). Record the empty-slot baseline first. Budget a **single** active TX in the linked system on the module hosting the card. Any module can host it. Check radio peaks, oscillator, regulators, startup, cooling and microphone noise separately from the RX battery. See the [component reference points and battery calculation](WIRELESS-FEASIBILITY.md#electrical-power-and-runtime). No rail rating is selected.
