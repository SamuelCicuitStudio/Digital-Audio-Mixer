# Current progress

[Mixer overview](../../README.md) · [Handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**14 December 2026 · Product concept · [S019](SESSION-LOG.md#s019)**

[![Case model at the proposed dimensions](../../mechanical/fit-view.png)](../../mechanical/README.md)

## Betty · BTY-12

The [pressed logo](../../mechanical/lid-view.png) now follows the upper cover in both mixer models. Choose **Lid detail** to see the coloured faders. The 0.60 mm recess awaits a forming trial. In **PCB plan**, purple reserves 36 × 26 × 12 mm for [USB power delivery](../decisions/ADR-004.md) and lane switching. Charge output and simultaneous audio need [V22](../validation/TEST-PLAN.md#v22-usb-audio-and-charging) hardware tests.

The [two labels](../../mechanical/labels/README.md) carry the name **Betty** and the rear credit **Samuel Circuit Studio**. [Print the A4 sticker sheet](../../mechanical/labels/Betty-labels-A4.pdf) or switch Labels on in the viewer. PHONES now uses a full-size 6.35 mm stereo jack on a vertical board. Check the 0.50 mm nominal gap from the jack to the LEVEL carrier and trial the power and identity fields on paper.

## Current dimensional check

The [3D study](../../mechanical/README.md) uses the published Takachi UCS sections. The configured manufacturer STEP download returned no data. The proposed 238 × 80 × 140 mm body stands 83 mm high with S feet, leaving 5.9 mm in 2U for the tray and gaps. Compare the [orthographic views](../architecture/visuals/29-envelope.svg) and [four print sheets](../architecture/visuals/mockup-a4.pdf).

The [populated model](../../mechanical/PACKAGING.md) measures 278 × 83 × 177.35 mm with both handles and feet, before antennas and leads. A 142 × 90 mm main PCB fits beside a 58 × 91 mm power board. Check the supply under the rear inlet and the airflow to the left fan at D 65, Y 48. The LINK pins leave 13.33 mm above the main PCB. The two audio boards remain 196 × 32 mm.

**Hold panel machining.** Allow for 1.8 mm between opposing bare Main pins. Inspect the [front audio contacts](../architecture/visuals/30-panel-check.svg) and [front Ethernet fixings](../../mechanical/PACKAGING.md#panel-seating) on a sample.

## What ships first

The standard mixer works with its [expansion slot empty](../architecture/WIRELESS-MONITORING.md#motherboard-reservation). The [front](../architecture/visuals/02-front.svg) has a Wi-Fi antenna and a covered position for a future TX antenna. Use Ethernet or the hotspot for control and Main L/R playback. PHONES carries Main L/R with a local volume knob. The app shows all status and meters. The band uses [wired AUX mixes](../architecture/PRODUCT-CONCEPT.md#example-patch-list).

## Future option

One removable FLEX Monitor TX in any supported unit can serve a [group of up to six](../architecture/visuals/28-linked-cue.svg). The engineer selects one stereo cue on the app or a compatible surface and listens through FLEX Monitor RX. The [evidence review](../research/WIRELESS-FEASIBILITY.md) records candidate components, limits and unverified targets. The [kit roadmap](../ROADMAP.md#optional-flex-monitor) is separate from the initial release.

## Mixer layout

The mixer connects to a PC or compatible phone as a **USB-C audio device**. The first proposed charging trial is 5 V at 1.5 A from the internal supply. USB host mode and the direct USB control surface are deferred. [LINK A and LINK B](../architecture/LINKED-MIXERS.md) connect adjacent mixers. Each mixer has its own rear switched AC inlet with a plastic rocker.

The [front panel](../architecture/visuals/02-front.svg) keeps twelve assignable sockets plus fixed Main L/R. Start with six inputs and six sends, then choose either direction and either plug at each position in the [patch planner](../architecture/patch-planner.html). See the [custom lead list](../architecture/PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h).

The [coordinate table](../architecture/visuals/panel-centres.csv) covers 20 front features and three rear features. Confirm finger clearance with real plugs and both antenna positions in use.

## Next task

Run [T02 and T08](../ROADMAP.md#priority-feasibility-tasks) with a real event patch and the [A4 sheets](../architecture/visuals/mockup-a4.pdf). Confirm the blank dimensions and test both socket types in a 1.5 mm panel sample. Check one socket in both directions, the loaded tray and [slot clearance](../validation/TEST-PLAN.md#v19-standard-mixer-with-empty-slot) before committing to hardware.

## Evidence still needed

| Area | Open question |
| --- | --- |
| Socket changeover | Verify [voltage limits](../research/POWER.md#connector-voltage-review), all four XLR/TRS and direction combinations, and isolation during changes. Test [V18](../validation/TEST-PLAN.md#v18-socket-direction). |
| Mechanical fit | Check body and plug clearance, knob reach, handle loads, side joints, access to both rows, antenna movement, tray restraint and covers under [V11](../validation/TEST-PLAN.md#v11-mixer-fit). |
| AC power | Have a qualified designer review the [power bay](../research/POWER.md), safety, load budget, EMC and cooling before powered tests. |
| USB audio and charging | Compare [native stereo and Windows ASIO](../decisions/ADR-004.md#audio-profiles-and-drivers). Test both attachment orders, charge refusal, port faults and simultaneous recording in [V22](../validation/TEST-PLAN.md#v22-usb-audio-and-charging). |
| Standard release | Verify Wi-Fi, Ethernet and network Main playback without a TX card under [V07, V08 and V19](../validation/TEST-PLAN.md#v19-standard-mixer-with-empty-slot). |
| Future kit | Evaluate latency, dropout recovery, cue isolation, battery life, clip fit, output protection and radio coexistence under [V16, V20 and V21](../validation/TEST-PLAN.md#flex-monitor-validation). |
| Linked mixers | Test discovery, channel mapping, one PC interface, physical stability and failure behaviour. |
| Active capacity | Verify the extreme assignments, the 6/6 starting patch, Main pair, independent mixes and the proposed USB channel counts separately. |
| Engineering | Supply rating, internal fit, timing, drivers and implementation remain open. The [hardware tests](../validation/TEST-PLAN.md) have not run. V17 is deferred with USB host mode. |

No mechanical fit, mass, battery life, RF performance or latency result has been established.
