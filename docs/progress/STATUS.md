# Current progress

[Mixer overview](../../README.md) · [Handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**14 December 2026 · Product concept · [S011](SESSION-LOG.md#s011)**

[![Rear of the mixer with the hotspot antenna at left and the monitor transmitter antenna at right](../architecture/visuals/03-rear-antennas.png)](../architecture/PRODUCT-CONCEPT.md#rear-panel)

## What changed

The [rear panel](../architecture/visuals/03-rear.svg) has two antennas. The purple **WI-FI** antenna provides the app hotspot. The amber **RF TX** antenna sends the app-selected cue to the belt pack. [Ethernet](../architecture/visuals/22-radio.svg) provides a wired control option. The mixer jack and phone or PC monitor playback always carry Main L/R.

The mixer connects to a computer as a **USB-C audio device**. USB host mode and the direct USB control surface are deferred. [LINK A and LINK B](../architecture/LINKED-MIXERS.md) connect adjacent mixers. Each mixer has its own DC inlet and power switch.

The [front panel](../architecture/visuals/02-front.svg) keeps twelve assignable sockets plus fixed Main L/R. Start with six inputs and six sends, then choose either direction and either plug at each position in the [patch planner](../architecture/patch-planner.html). See the [custom lead list](../architecture/PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h).

The [compact case study](../decisions/ADR-008.md) uses a 238 × 80 × 140 mm body on a 2U tray. The [coordinate table](../architecture/visuals/panel-centres.csv) covers 21 front features and eight rear features, including the bare antenna mounts. Checks on these rectangles leave actual antenna, plug and rack clearances open.

## Next task

Run [T02 and T08](../ROADMAP.md#priority-feasibility-tasks) with a real event patch and the [A4 sheets](../architecture/visuals/mockup-a4.pdf). Verify one socket in both directions and check the populated case on a tray before committing to hardware.

## Evidence still needed

| Area | Open question |
| --- | --- |
| Socket changeover | Verify [voltage limits](../research/POWER.md#connector-voltage-review), all four XLR/TRS and direction combinations, and isolation during changes. Test [V18](../validation/TEST-PLAN.md#v18-socket-direction). |
| Mechanical fit | Check body and plug clearance, display, side joints, access to both rows, antenna movement, tray restraint and covers under [V11](../validation/TEST-PLAN.md#v11-mixer-fit). |
| Radio paths | Check Wi-Fi control and monitor reception together in a populated rack under [V07 and V08](../validation/TEST-PLAN.md). |
| Receiver | Can both versions indicate the range reliably? Check weight with battery and clip, comfort, coverage and recovery. |
| Linked mixers | Test discovery, channel mapping, one PC interface, physical stability and failure behaviour. |
| Active capacity | Verify the extreme assignments, the 6/6 starting patch, Main pair, independent mixes and the proposed USB channel counts separately. |
| Engineering | Supply rating, internal fit, timing, drivers and implementation remain open. The [hardware tests](../validation/TEST-PLAN.md) have not run. V17 is deferred with USB host mode. |

No mechanical fit, mass, battery life, RF performance or latency result has been established.
