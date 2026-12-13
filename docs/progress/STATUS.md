# Current progress

[Mixer overview](../../README.md) · [Handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**13 December 2026 · Product concept · [S010](SESSION-LOG.md#s010)**

[![Compact mixer with two rows of six I/O sockets and separate Main L and R](../architecture/visuals/01-compact.png)](../architecture/PRODUCT-CONCEPT.md)

## What changed

The owner clarified the front panel. **Twelve sockets share twelve roles.** The starting patch has six inputs and six sends, plus two fixed Main outputs. Each socket can change direction independently. Six linked mixers have 72 assignable positions in total and six Main pairs.

The [local planner](../architecture/patch-planner.html) supports all 4,096 direction maps. Choose XLR or TRS separately on each NCJ6FA-H and check the [custom lead list](../architecture/PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h). Either plug can carry an input or output under software control.

The [compact case study](../decisions/ADR-008.md) uses 238 × 80 × 140 mm and a 2U tray. The [coordinate table](../architecture/visuals/panel-centres.csv) has 31 reservations across both faces. The calculator checks their nominal bounds and overlap. Real plugs, internal mounting and cooling remain unverified.

The mixer jack and phone or PC monitor playback always carry Main L/R. The app selects what each receiver hears. The pack’s arrows choose the wireless range. Neither receiver version selects the audio source locally.

## Next task

Run [T02 and T08](../ROADMAP.md#priority-feasibility-tasks) with a real event patch and the [A4 sheets](../architecture/visuals/mockup-a4.pdf). Verify one socket in both directions and check the populated case on a tray before committing to hardware.

## Evidence still needed

| Area | Open question |
| --- | --- |
| Socket changeover | Verify [voltage limits](../research/POWER.md#connector-voltage-review), all four XLR/TRS and direction combinations, and isolation during changes. Test [V18](../validation/TEST-PLAN.md#v18-socket-direction). |
| Mechanical fit | Check body and plug clearance, display, side joints, access to both rows, tray restraint and covers under [V11](../validation/TEST-PLAN.md#v11-mixer-fit). |
| Receiver | Can both versions indicate the range reliably? Check weight with battery and clip, comfort, coverage and recovery. |
| Linked mixers | Test discovery, channel mapping, one PC interface, physical stability and failure behaviour. |
| Active capacity | Verify the extreme assignments, the 6/6 starting patch, Main pair, independent mixes and the proposed USB channel counts separately. |
| Engineering | Supply rating, internal fit, timing, drivers and implementation remain open. The [hardware tests V01–V18](../validation/TEST-PLAN.md) have not run. |

No mechanical fit, mass, battery life, RF performance or latency result has been established.
