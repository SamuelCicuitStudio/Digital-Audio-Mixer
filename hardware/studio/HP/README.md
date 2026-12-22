# BETTY HP · C2

[Single A4 circuit](handoff/BETTY-HP.pdf) · [Placement](locations.csv) · [Assembly list](handoff/bom.csv)

The front PHONES jack and LEVEL knob share a 38 × 30 mm two-layer board. Face the operator with the Neutrik ring on the left and RV1 on the right. The ring and H1 support the board. Plug in W03 and W04 before installing the USB shelf. Leave the ring loose until both axes line up.

| Endpoint | Electrical path | Physical position from rear left, mm |
| --- | --- | --- |
| J1 NRJ6HF | Tip left, ring right, sleeve return. Switched terminals are open. | Origin (15.73, 14.30), −90°. Panel center at case X 202. |
| J2 JST PH | W03 to MAIN J103, pins 1 left, 2 return, 3 right. Return joins at MAIN R226. | (24.15, 5.30), 180°. Rear exit clears the jack body. |
| RV1 Bourns 10k linear | The wiper sets a control voltage. No headphone current goes through RV1. | (30, 24.60). Panel center at case X 223.5. |
| J3 JST ZH | W04 to MAIN J104, pins 1 low, 2 wiper, 3 reference. R229 and C345 filter the signal to CORE U2 M1. | Pin 1 at (31.90, 8.55). Top entry. |
| H1 | 2.3 mm NPTH for the floor support behind RV1. | (30, 16). |

The local NRJ6HF_Panel footprint derives from KiCad 10 Connector_Audio / Jack_6.35mm_Neutrik_NRJ6HF_Horizontal. Its silkscreen ends 0.30 mm inside the front edge. TraceForge compared all nine contact and locating-hole records with the original. Check shaft rotation, tab slots, panel thickness and plug clearance against samples. The jack uses a Neutrik model. The headers and potentiometer use clearance envelopes.

The drawing check covers 17 terminals with no crossings or printed conflicts. KiCad reports zero placement and parity violations. Eight unrouted items remain.
