# Current progress

[Mixer overview](../../README.md) · [Handbook](../README.md) · [Roadmap](../ROADMAP.md) · [Development log](SESSION-LOG.md)

**13 December 2026 · Product concept · [S008](SESSION-LOG.md#s008)**

[![Rack-mounted mixer concept](../architecture/visuals/23-installed.png)](../architecture/PRODUCT-CONCEPT.md)

## What changed

All twelve female combo inputs, twelve male AUX outputs and two male Main outputs now face the engineer, alongside the summary screen and Main headphone jack. The [rear panel](../architecture/visuals/03-rear.svg) carries both USB ports, control LAN, both digital links, antennas and power. Both sides remain free of plugs. See the [product guide](../architecture/PRODUCT-CONCEPT.md), [gallery](../architecture/visuals/README.md) and [previous design report](S007-REPORT.md).

The mixer jack and phone or PC monitor playback always carry Main L/R. The app selects what each receiver hears. The pack’s arrows choose the wireless range. Neither receiver version selects the audio source locally.

## Next task

Continue [T02](../ROADMAP.md#first-milestone) by assembling the [three A4 sheets](../architecture/visuals/mockup-a4.pdf) at actual size. Align sheets 1 and 2 at both crosses. Test the proposed 442 × 160 × 86 mm case with removable ears in a 19-inch rack. Run the [fit checks](../architecture/PRODUCT-CONCEPT.md#fit-check) with all sockets occupied and record any obstruction, loaded depth and cover clearance before freezing the design.

## Evidence still needed

| Area | Open question |
| --- | --- |
| Mechanical fit | Can a gloved hand release the centre plugs with the rack fully patched? Can the ears, rack rails and covers accommodate a fully patched unit in 2U? |
| Receiver | Can both versions indicate the range reliably? Check weight with battery and clip, comfort, coverage and recovery. |
| Linked mixers | Test discovery, channel mapping, one PC interface, physical stability and failure behaviour. |
| Active capacity | Validate the proposed simultaneous 12 inputs, 12 AUX and two mains, independent cues and 96 × 96 USB option separately. |
| Engineering | Supply rating, internal fit, timing, drivers and implementation remain open. The [tests V01–V17](../validation/TEST-PLAN.md) have not run. |

No mechanical fit, mass, battery life, RF performance or latency result has been established.
