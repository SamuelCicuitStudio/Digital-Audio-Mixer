# BETTY · Drawing index

[Product guide](../PRODUCT-CONCEPT.md) · [3D model](../../../mechanical/README.md) · [Network plan](../LINKED-MIXERS.md) · [Printed labels](../../../mechanical/labels/Betty-labels-A4.pdf)

![Twelve FLEX sockets, fixed Main pair and one control antenna](02-front.svg)

## Mixer

| View | Check |
| --- | --- |
| [Front](02-front.svg) · [Rear](03-rear.svg) | NETWORK on the front and LINK A/B on the rear. One Wi-Fi antenna and a panel-mounted RGB STATUS lamp. |
| [Top](04-enclosure.svg) · [Sides](05-side.svg) · [Pressed lid](../../../mechanical/assets/lid-view.png) | Body footprint, stock side profile and lid detail. The assembly adds fan slots. |
| [Connector guide](06-connectors.svg) · [Cable clearance](07-dimensions.svg) | XLR or 6.35 mm jack in each direction. |
| [Rack](23-rack.svg) · [Stack](16-stack.svg) | One box per 2U tray, up to six units with five jumpers. |
| [Internal plan](../../../mechanical/assets/board-plan.svg) · [Chassis](26-chassis.svg) · [Orthographic study](29-envelope.svg) | Board limits, fan and enclosure dimensions. |
| [Panel coordinates](panel-centres.csv) · [Contact study](30-panel-check.svg) | Two fixed Main connectors, twelve combo sockets and ten service and control features. Resolve panel contacts before cutting. |

## Signal paths

![Local USB, system Ethernet, intermodule links and wireless control](18-ecosystem.svg)

| View | Check |
| --- | --- |
| [Listening](17-listening.svg) · [FLEX allocation](19-allocation.svg) | Local Main and wired AUX, including all-input and all-output examples. |
| [End master](20-daisy.svg) · [Interior master](21-middle.svg) | One computer connection through NETWORK in either position. |
| [Scale](25-scale.svg) · [Bandwidth planner](../bandwidth.html) | Physical ports versus computer streams at selectable sample rates. |
| [Network traffic](28-network.svg) | Candidate separation between FPGA audio and controller traffic. |

## Rebuild and print

[Four A4 sheets](mockup-a4.pdf) · [Panels](print-panels.svg) · [Sides](print-sides.svg) · [Top](print-plan.svg) · [Reference](print-reference.svg)

Print landscape at actual size. Validate all four 50 mm bars. Use the separate panel sticker sheet for artwork alignment. These drawings are for evaluation only.

Run `node docs/architecture/visuals/build.mjs` at the repository root. It reads [chassis.mjs](chassis.mjs), the BETTY mark and panel labels, checks coordinate limits, and writes self-contained SVGs plus the centre schedule. For geometry changes follow the [CAD and label rebuild order](../../../mechanical/README.md#reproduce-the-study). The public study uses simplified connector shapes. The supplier assembly stays local.

After building the current CAD and SVGs, run `python scripts/docs/validation/check-concept.py --write` to regenerate the four A4 sheets and public viewer PNGs. Omit `--write` for a read-only check. Add `--with-vendor` to check a locally built supplier viewer too. The checks use Playwright with Microsoft Edge and PyMuPDF. They exercise both offline planners, including 1,638 bandwidth cases, and verify drawing references, scale bars, port identities and embedded labels.

[Earlier artwork and prompts](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer/tree/a13ad8b03f84b5924951018ca3ca7994eb8d73a2f1983ed96550fcaa36b7f217/docs/architecture/visuals) belong to earlier revisions.
