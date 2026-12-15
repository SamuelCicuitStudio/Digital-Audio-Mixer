# Vivado clock constraints

The [system XDC](system.xdc) translates the three period checks in the [ISE UCF](../ise/system.ucf). All use a 50% duty cycle. Both flows target the same integrated [Verilog top](../../rtl/top/betty_system.v).

| Input | Timing name | Period | Purpose |
| --- | --- | ---: | --- |
| `clk` | `core_clk` | 8 ns | Mixer, network byte interface and LINK logic |
| `adc_clk` | `converter_clk` | 20 ns | Local converter TDM interface |
| `usb_clk` | `peer_clk` | 20 ns | Controller TDM interface |

The core target is 125 MHz. The other two checks model 50 MHz timing budgets. They do not select oscillators, audio sample rates or USB signalling speeds. The USB peer is an audio bridge. There is no USB device controller in this build.

## How to read the reports

The [build](../../projects/vivado/README.md) checks all three clock periods after synthesis and again when reopening each checkpoint. The XDC adds no pin assignments, delays or timing exceptions. Vivado therefore analyzes transfers between clock ports with their default timing relationships. Read same-clock results separately from cross-clock paths. Real hardware must justify each relationship.

1. Read `clocks.rpt`, `coverage.rpt` and `interaction.rpt` alongside `timing.rpt`. External inputs and outputs without modeled delays cannot be signed off.
2. Compare `cdc.rpt` with `cdc_independent.rpt`. The [report script](../../projects/vivado/report.tcl) first reports the unmodified design, then groups the three clocks as asynchronous **only in memory for the final diagnostic**. It exits without saving that change. No timing metric comes from the diagnostic grouping.
3. Inspect FIFO data, Gray pointers, resets and status transfers in the [clock review](../../docs/FPGA-CLOCK-MEMORY-REVIEW.md). A structural check cannot establish metastability margin, board skew or drift tolerance. Physical interfaces still need clock relationships, I/O delays, electrical constraints and measured validation.

[Hardware prerequisites](../../docs/HARDWARE-REQUIREMENTS.md) · [AMD timing summary](https://docs.amd.com/r/2025.2-English/ug835-vivado-tcl-commands/report_timing_summary) · [AMD CDC coverage](https://docs.amd.com/r/2025.2-English/ug835-vivado-tcl-commands/report_cdc)
