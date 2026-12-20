# Vivado clock constraints

## C1 local live target

[c1-pins.xdc](c1-pins.xdc) sets the common pad map and 125 MHz core. [c1-live.xdc](c1-live.xdc) adds the two incoming bit clocks, converter and translated SAI timing, and bounded asynchronous I/O. The [build](../../projects/vivado/c1_live.tcl) applies the FIFO pointer skew and datapath limits after synthesis. Review the [I/O assumptions](../../docs/LIVE-C1.md#why-usb-playback-samples-a-full-cycle-later) before committing MAIN.

## Registered interface on AE

The [final phase report](../../reports/audit/vivado-AE-peer.json) uses the [187 assigned pads](prototype.csv), [98 reservations](reservations.csv) and [registered wrapper](../../projects/vivado/betty_prototype.v). Keep the 1.8 V bank supplies and compatible external devices. The four TDM outputs use 8 mA FAST slew to meet their half-cycle budget. Other outputs use 8 mA SLOW. The four TDM settings in [registered.xdc](registered.xdc) override the base table.

The 125 MHz parallel device and FPGA share a clock source. The proposed external device clock lags the FPGA clock pin by 2.40–2.60 ns. It launches inputs 0.50–1.00 ns later including the board path, requires 1.00 ns setup and 0.25 ns hold, and captures the previous outgoing word at its next edge. The 50 MHz USB audio clock named `peer_clk` is unrelated to this phase choice.

| Core interface | Calculation | XDC delay |
| --- | --- | ---: |
| Earliest arrival | 2.40 + 0.50 | 2.90 ns |
| Latest arrival | 2.60 + 1.00 | 3.60 ns |
| Output setup | 1.00 − 2.40 | −1.40 ns |
| Output hold | −0.25 − 2.60 | −2.85 ns |

[peer.xdc](peer.xdc) replaces the earlier 3 ns budgets on the already routed checkpoint. Both output limits move together, with an extra 0.10 ns phase tolerance on each edge. The 3 ns assumption failed 76 output holds. No internal clock period, routing or CDC limit changed. A different clock source or a peer that cannot meet these windows requires a new timing analysis.

**Bus latency.** Core inputs have two rising-edge registers, and outputs have two more. The internal two-edge read becomes six FPGA rising edges from sampling the address through registering the result. Hold the address stable through those edges. Allow the output flight time and receive on the following external edge. Keep strobes low and reset asserted through startup. A write strobe must still be a single input cycle. Account for round-trip latency in management flow control. A peer cannot treat a delayed ready flag as a same-cycle credit. Test any future handshake adapter and LINK schedule end to end before connecting more units. TDM data bypasses this parallel pipeline.

## Clock crossing assessment

The core owns tick, register access, management, LINK words, network bytes and control status. The converter and USB audio bridges each receive on rising BCLK and transmit on falling BCLK. They share one reset-release chain per side for the two FIFOs. A third chain per bridge releases the event counters. The [hierarchy check](../../reports/audit/diagnostic-clocks-AE.json) found six release chains, four FIFOs, 32 Gray pointer bits and 12 status and event bits. Each status bit is an independent event or sticky level.

- **Pointer control.** The synchronized Gray pointer gates access to a complete frame. The four inter-clock delay constraints cover all four directions. Worst margin was 4.376 ns against 7 ns. All eight [bus skew limits](board_crossings.xdc) passed. Worst measured skew was 1.075 ns against 4 ns.
- **Stored data.** The [audit](../../audit/peer.py) classified all 620 CDC-1 and four CDC-10 entries as FIFO storage to serial transmit registers. The four CDC-10 entries end at bits 255 and 511 in each bridge. Another 576 CDC-15 entries end at the two receive registers. The remaining 12 CDC-6 groups are the Gray buses and independent event or status bits. No CDC warning was waived. The [384-bit FIFO proof](../../reports/audit/fifo-proof-AE.json) checks ownership, flags and storage updates for ideal digital edges. It cannot establish metastability margin or physical reset behavior.
- **Unresolved methodology findings.** Two LUTAR-1 warnings identify asynchronous assertion from decoded logic. A glitch may reset a queue unexpectedly. TIMING-9 and TIMING-10 require review alongside the payload classifications. TIMING-18 flags the opposite edges of all ten single-data-rate TDM signals. Each has minimum and maximum coverage on its intended edge. Verify those edges against the chosen peers. SYNTH-16 flags the control RAM address collision risk. The receive proof checks valid use of its head. SYNTH-6 and the DSP pipeline warnings remain optimization advice.
- **Clock drift.** The ideal external reference held all 24 simulated cases, sample feedback held 16 and delayed feedback held none. A FIFO only absorbs limited phase and frequency differences. Select a common reference or validated recovery scheme. Clock recovery for future PHYs remains outside these three domains.

## Parallel prototype

Use the [build checklist](../../../docs/progress/FPGA-NEXT.md), [active connections](prototype.csv) and [reserved user pads](reservations.csv) together. This is a new-board proposal. Use 1.8 V on all six user banks with compatible peers, no DDR and x4 flash positions held. Bank 16 uses D17 for the core, C18 for converters and B17 for USB audio. The opposite clock pins remain free.

After clock-only synthesis the AC flow reads [pin properties](prototype.xdc), [external budgets](interfaces.xdc) and [crossing bounds](crossings.xdc). AC assumes incoming core data arrives 0.5–1 ns after the reference edge and allows 1 ns setup and 0.25 ns hold at the receiving peer. TDM sources launch on falling edges with 0.5–2 ns delay. Receivers sample on rising edges with 2 ns setup and 0.25 ns hold. These are design proposals pending a timing model for each peer and PCB.

The four core-to-serial and serial-to-core directions use 7 ns maximum data-path delay. Eight Gray pointer buses have separate 4 ns skew limits. The limits are conservative design targets relative to the 8 ns fastest source period. The independent clock diagnostic is separate from implementation. Check the [AMD asynchronous signal guidance](https://docs.amd.com/r/en-US/ug903-vivado-using-constraints/Constraining-Asynchronous-Signals) and inspect skew, delay, queue ownership and reset together.

## Clock-only reference through AB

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
