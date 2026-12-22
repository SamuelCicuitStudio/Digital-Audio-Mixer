# BETTY interface review

For new schematics follow the [physical board handoff](../../docs/architecture/BOARD-HANDOFF.md). Its proposed 1.8 V assignments supersede the historical capacity study for drawings.

[Interactive map](../board-ui/html/index.html) · [Contract v0.1](betty-system-v0.1.json) · [Register transactions](../docs/INTEGRATION-INTERFACE.md) · [Package study](../docs/PHASE-9-RESULTS.md)

[![BETTY FPGA bank allocation and feature inspector](../board-ui/assets/previews/board-explorer.png)](../board-ui/html/index.html)

Open the [board UI folder](../board-ui/README.md) from a local checkout. Keep its HTML, CSS, scripts and assets together. It runs offline without a server. The footer links open the public source documents. Choose **With DDR** to compare budgets, then select a bank and a feature. **RTL signals** searches the actual internal ports and exports the visible rows to CSV. **Freeze review** separates product requirements from provisional engineering decisions.

## Proposed board signals

The [system wiring guide](../docs/FPGA-INTERCONNECT.md) follows the analog and digital paths. The [CSV](board-signals.csv) itemises the FPGA bank reservations, including the optional memory example. The signal names are proposals. Dedicated configuration pins and analog circuits are documented separately in the guide.

From `fpga/`, run `python3 audit/wiring.py` to expand bus widths and compare each group with the [board study](../reports/audit/board.json). Optionally pass `--cubemx /path/to/STM32CubeMX/db/mcu/STM32H7S3L8Hx.xml` to check the USB, SAI and SDMMC1 functions in the guide and the 30 additions in [controller-pins.csv](controller-pins.csv) against a local CubeMX installation. The check covers alternate functions and collisions within that subset. Use [the 60-pin CubeMX check](../../scripts/firmware/stm32/pins/check_pins.py) for the full provisional map. SW1 is local to the supervisor.

## What v0.1 fixes for comparison

This snapshot records the names, directions, widths and intended clock domains for [`betty_system`](../rtl/top/betty_system.v) on [revision T](../reports/implementation/S028T-regression.json). Compare a new bridge against this boundary. The three internal PERIOD constraints are test conditions. The [register map](../docs/INTEGRATION-INTERFACE.md) is the companion behavioral description. Only the port shape and internal clock declarations are checked mechanically. This is a review baseline. It does not approve an external bus, part list, register compatibility guarantee or production wiring.

| Feature | Into core | Out of core | Proposed board interface |
| --- | ---: | ---: | --- |
| ADC and DAC | 4 | 2 | Two TDM8 lanes each way with common converter bit clock and frame sync |
| USB | 5 | 3 | Six serial positions to a USB controller. Attachment and enable are internal sideband controls. |
| Timing | 4 | 0 | Clock distribution, reset and recovery need implementation. |
| Supervisor | 1 | 0 | Mute at the core. Board study adds SPI and an independent permit. |
| Diagnostics | 0 | 1 | Board budget reserves four observations. |
| NETWORK | 11 | 9 | External adapter for a PHY plus session and link state |
| LINK A and B | 22 | 22 | Two independent adapters, each with a tentative 16-position budget |
| Management and register control | 60 | 43 | One candidate 14-position bus must bridge 81 register bits and 22 management bits. |
| **Total** | **107** | **80** | **Zero assigned package locations** |

The 187 bits describe a prototype. Internal mixing, EQ, compression and routing use the shared control and sample paths. They consume no dedicated front-panel FPGA pins. The 112-position board study includes configuration, debug and expansion reservations that do not appear in that prototype. Adding optional memory raises the count to 168. Six further positions are held for clock mates in either profile. The remaining 167 or 111 positions have bank-specific restrictions. Bank 13 has only four unreserved positions in both examples.

## How to revise the contract

1. Identify affected producers, consumers, clock crossings and transaction behavior. Review loss, reset and recovery. Keep the current version for comparison.
2. Version any change to directions, width, meaning, sample order, timing guarantees or transaction sequencing. Update the adapter specification and both sides of the test. Point the generator and viewer links at the reviewed version.
3. Repeat the paired regression on the new sources. Regenerate the map from the matching evidence. The checker rejects a different source digest, port shape, clock constraint or inconsistent bank total.
4. Review [all hardware gates](../docs/FPGA-DEVELOPMENT-ROADMAP.md#hardware-selection-gate) separately. Require measured timing, board-specific electrical compatibility, recovery tests and independent mute behavior before a physical release.

## Reproduce

From `fpga/`, use Python 3.11 or newer. Only the optional browser test needs Playwright and its Chromium browser.

```bash
python3 scripts/board_view.py --check
python3 -m unittest discover -s tests/regression -p test_board_view.py
python3 audit/board_view_test.py
```

To regenerate after a reviewed change, run `python3 scripts/board_view.py`. The [generator](../scripts/board_view.py) validates the contract, package budget, Yosys port connections, timing and regression evidence. It writes the [data snapshot](../board-ui/js/generated/board-data.js) and copies the BETTY mark. The [UI guide](../board-ui/README.md) covers the page structure and preview refresh.
