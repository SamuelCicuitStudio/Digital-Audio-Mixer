# BETTY front USB board C3

[Single sheet](handoff/BETTY-USB.pdf) | [Details](review/detail-views.pdf) | [Signal index](signals.html) | [Interface review](../../docs/USB-REVIEW.md)

Both USB-C sockets face forward on the existing 38 x 26 mm placement study. Their axes are 33.18 mm above the enclosure datum. The left socket J5 is at X 202 mm and the right socket J1 at X 223.5 mm.

| Socket | Data | Power |
| --- | --- | --- |
| J5 COMPUTER | USB 3.0 to FX3 with USB 2.0 HS fallback | Receives PD through J4 and W13 |
| J1 HOST | USB 2.0 HS to STM32 | Supplies accessories through J6 and W15 when AC allows |

**Schematic review only.** MAIN has not yet adopted the [C3 cable assignment](W08.csv). The saved PCB and coordinates predate this schematic. Do not build or connect the boards from this revision. The assembly hold excludes J5, J6, D1 through D3 and C11 through C14.

TraceForge checked 106 terminals. KiCad ERC reported zero errors and zero warnings. The single sheet uses named connections for 16 signals between the socket and cable groups. See the signal index to trace each end.
