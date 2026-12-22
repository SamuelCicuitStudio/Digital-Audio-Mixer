# BETTY current evidence

Read sheets 2 to 4 together. The installed capability of a branch remains open until the protection settings, PCB, cable, cooling, startup and simultaneous loads are qualified. No figure below grants permission to power a socket.

| Stage | Data source | Interpretation |
| --- | --- | --- |
| RPS | [Mean Well RPS-65-24](https://www.meanwell.com/Upload/PDF/RPS-65/RPS-65-spec.pdf#page=2) | 24 V at 2.71 A nominal before system derating. HOST shares this supply. |
| U86 | [TPSM63606](https://www.ti.com/lit/ds/symlink/tpsm63606.pdf) | 6 A module rating. DNP. The HOST request cannot exceed the spare AC budget. |
| U91 | [R596 and input protection](../../docs/architecture/USB-POWER.md) | The proposed 2.77 A nominal trip point falls below the 2.90 A limited estimate. The COMPUTER power path remains disabled even with a 3 A source. |
| U103 | [TPS25751D §6.3.1](https://www.ti.com/lit/ds/symlink/tps25751.pdf#page=8) | 3 A VBUS ceiling from PP5V, up to 315 mA VCONN. Account for both and verify W15 voltage drop. |
| U105 | [TLV755P](https://www.ti.com/lit/ds/symlink/tlv755p.pdf) | 500 mA part limit. Check dissipation at the measured HOST controller load. |
| U99 | [TI TPSM82866A](https://www.ti.com/lit/ds/symlink/tpsm82866a.pdf#page=14) | Proposed 1.2 V regulator. Its 6 A ceiling shares upstream U60. Verify effective capacitance and the [FX3 PHY transient](../docs/USB-REVIEW.md#fx3-power-and-reset). |
| U60 | [TI TPSM63606](https://www.ti.com/product/TPSM63606) | 6 A module. At 5 V this bounds the downstream input budget at 30 W before other loads and losses. |
| U62 through U67 | [TI TPSM82866A](https://www.ti.com/product/TPSM82866A) | 6 A device class per branch. Sum branch output watts divided by conversion efficiency, then add direct 5 V loads. Individual margins remain unknown. |
| U61 | [TRACO THN 15-2421WI](https://www.tracopower.com/model/thn-15-2421wi) | 1.5 A per leg. The [peak screen](../docs/MAIN-POWER-REVIEW.md) assumes coherent signals on all 26 ear drivers. Measure transient response. |
| U80 | [TRACO THN 15-2425WI](https://www.tracopower.com/model/thn-15-2425wi) | Two 24 V legs at 315 mA. The series path carries the same current. |
| U81 | [Analog Devices LT3012](https://www.analog.com/en/products/lt3012.html) | 250 mA device limit. Check temperature and dropout. |
| U87 | [TI TPS26601](https://www.ti.com/lit/ds/symlink/tps2660.pdf) | 60.4 kΩ gives roughly 229 mA nominal breaker threshold. The low overvoltage trip overlaps the regulator range. |
| U91 | [TI TPS26630](https://www.ti.com/lit/ds/symlink/tps2663.pdf) | R596 at 6.49 kΩ targets 2.77 A nominal. This leaves a 0.13 A shortfall against the 2.90 A limited allowance. R597 defaults to inhibit. D14 remains unpopulated. |

The [scenario sweep](../power/usb-budget.csv) and [policy assumptions](../../docs/architecture/USB-POWER.md) estimate COMPUTER demand. Repeat with final FX3 consumption and measured losses. The 15 W HOST output remains a separate AC-only proposal. Connector and harness limits are unresolved.

