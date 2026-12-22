# ASM2464PDX startup circuit study

Open the [A4 schematic](handoff/PDX-Reference.pdf), [KiCad project](PDX-Reference.kicad_pro) or [editable sheet](PDX-Reference.kicad_sch). The [TraceForge Studio input](PDX-Reference.json) and local symbol libraries accompany the drawing. All components are excluded from PCB transfer and the assembly BOM. **Never use this partial symbol to lay out the bridge.**

## Scope and origin

The [Openchips snapshot](https://github.com/openchips/JITx-ASM2464PDX_design/tree/0ef6ff9c09ce494f2fef8ad62c931fc61d817662) supplies JITX source and a saved design. This study translates ten U4 connections, X1, U5, the reset components and bias resistors. See [main.stanza](../JITx-ASM2464PDX_design/main.stanza), the [device declaration](../JITx-ASM2464PDX_design/components/Asmedia/ASM2464PDX.stanza) and the [upstream licence](LICENSE.openchips). The upstream project explores four M.2 links. BETTY needs one FPGA endpoint.

* [Snapshot pads](snapshot-pads.csv) indexes the saved graph by reference and pad. [Bridge pins](bridge-pins.csv) lists 273 model positions and identifies seven proposed BETTY contacts. In the saved graph 97 bridge positions have no physical peer, including 32 declared NC. Some interfaces are expressed as JITX constraints. These counts cannot prove an open circuit on a built board.
* The [terminal export](handoff/terminals.csv) covers 38 pins, 14 nets and 11 parts. All 703 pairwise connectivity checks agreed after resolving U5 pin 4 from the explicit ground connections in the top-level and Winbond source. The saved graph alone shows a local ground there.
* The [KiCad report](handoff/erc.json) shows zero violations for the excerpt. [TraceForge](summary.json) reports zero printed collisions and wire crossings. The supplementary [detail review](review/publication-report.json) flags incomplete enlargement on page 2. Use the vector A4 PDF for close inspection.

## Engineering decisions still open

1. Confirm U4 SPI data direction. The source maps DO to DO and DI to DI on U5. Keep those connections flagged until the vendor confirms the pin conventions, supported flash and configuration image.
2. Verify C28 across XI and XO against the crystal load requirements. Check the source values for the CC and high-speed passives before using any power or lane circuit. The excerpt omits those networks, USB-C, PCIe and supply sequencing.
3. The part numbers and ratings for R10–R13 and R15 are illustrative. The source specifies the resistances. R14 and C29 use the supplier references [C168199](https://www.lcsc.com/product-detail/C168199.html) and [C1518208](https://www.lcsc.com/product-detail/C1518208.html).

Review [BETTY's connector and reference clock decisions](../../hardware/USB-REVIEW.md) before designing the production circuit. The [ASMedia overview](https://www.asmedia.com.tw/product/bDFzXa0ip1YI7Wj1/C64ZX59yu4sY1GW5.html) identifies features. The reference pin table, land pattern, firmware and power policy still require vendor confirmation.
