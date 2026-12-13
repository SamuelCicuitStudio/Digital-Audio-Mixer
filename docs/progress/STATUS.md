# Current progress

[Mixer overview](../../README.md) · [Handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**13 December 2026 · Product concept · [S009](SESSION-LOG.md#s009)**

[![Mixer body, bracket clearance and space for each section](../architecture/visuals/26-chassis.svg)](../decisions/ADR-008.md)

## What changed

The [first mechanical study](../decisions/ADR-008.md) uses the **Hammond RMCS19038BK1**, a 19-inch 2U aluminium chassis. The [panel coordinates](../architecture/visuals/panel-centres.csv) put 26 audio connectors in two front rows, 34 mm apart. The lower row rotates 180° to put both terminal fields near the centre. Equipment connections remain at the rear.

The 43 feature reservations fit the nominal panel openings in the drawing. The tightest XLR-to-bracket gap is **1.085 mm** before tolerances. The [product guide](../architecture/PRODUCT-CONCEPT.md) and [gallery](../architecture/visuals/README.md) distinguish the current drawings from earlier styling renders.

The mixer jack and phone or PC monitor playback always carry Main L/R. The app selects what each receiver hears. The pack’s arrows choose the wireless range. Neither receiver version selects the audio source locally.

## Next task

Continue [T02 and T08](../ROADMAP.md#priority-feasibility-tasks) with the [three A4 sheets](../architecture/visuals/mockup-a4.pdf). Measure the actual bracket openings and screw positions, then test connector samples in both orientations before preparing cutouts. Follow [V11](../validation/TEST-PLAN.md#v11-mixer-fit) for the loaded rack and carry checks.

## Evidence still needed

| Area | Open question |
| --- | --- |
| Mechanical fit | Can a gloved hand release the centre plugs with the rack fully patched? Can the ears, rack rails and covers accommodate a fully patched unit in 2U? |
| Receiver | Can both versions indicate the range reliably? Check weight with battery and clip, comfort, coverage and recovery. |
| Linked mixers | Test discovery, channel mapping, one PC interface, physical stability and failure behaviour. |
| Active capacity | Validate the proposed simultaneous 12 inputs, 12 AUX and two mains, independent cues and 96 × 96 USB option separately. |
| Engineering | Supply rating, internal fit, timing, drivers and implementation remain open. The [tests V01–V17](../validation/TEST-PLAN.md) have not run. |

No mechanical fit, mass, battery life, RF performance or latency result has been established.
