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

`P48 rail load = powered input count × 48 V × 0.010 A`. The six-microphone example uses half the twelve input sockets. It does not cover the full physical panel. This is a planning case for the supply side, including the feed network. The microphone receives only part of that power. The converter itself also consumes power.

For illustration, at **85% assumed** end-to-end efficiency from the 24 V inlet to the phantom rail, that last row would draw `2.88 W / 0.85 ≈ 3.39 W` or about `0.14 A` at the inlet. This covers only phantom power on one unit. With six microphones powered on each of six independent modules (36 of 72 sockets) the six 48 V rails together supply 17.28 W in this example. Actual efficiency, voltage tolerance, inrush and fault conditions remain to be checked.

## What sets the adapter rating

1. For the same show, inventory every [load group](../architecture/PRODUCT-CONCEPT.md#where-the-power-goes). Include the Gigabit control port, both expansion links, dual-band radio, dedicated monitor transmitter, USB host, summary display and Main headphone jack. Compare standalone, linked and master configurations. Record voltage, current under sustained load, startup and peak demand, efficiency and the source for each value. Keep unknowns open.
2. Refer each load to the DC inlet once. For a branch, divide its load power by the combined efficiency of the conversion stages feeding it. Sum simultaneous demands without counting intermediate rails twice. Account for cable loss and the lowest allowed input voltage.
3. Check peak duration, startup behavior, ambient temperature, derating and required margin against candidate supplies. Measure the total with audio, USB and Wi-Fi running together. Compare idle and full load for noise, temperature and output transients.
4. In [V09 and V11](../validation/TEST-PLAN.md), repeat the checks freestanding and in a populated rack. Use the results for [ADR-007 and ADR-008](../decisions/README.md).

## Source notes

| Source checked 13 December 2026 | Evidence and limits |
| --- | --- |
| DPA Microphones, Eddy Bøgh Brixen, [Know the basics about phantom power](https://www.dpamicrophones.com/mic-university/technology/know-the-basics-about-phantom-power/), section “How much current can you draw?”, undated web article | Manufacturer summary of current levels under IEC 61938:2018. Verify the applicable standard and supported simultaneous load during electrical design. |
| MEAN WELL, [GST90A-SPEC, 3 April 2026, pp. 1–2](https://www.meanwell.com/Upload/PDF/GST90A/GST90A-SPEC.PDF#page=2), output table for GST90A24-P1M | An example of an enclosed 24 V adapter rated at 3.75 A (90 W). This confirms a supply class exists. Its rating, plug and suitability for the mixer remain unselected. |
