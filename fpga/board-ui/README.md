# Betty FPGA board UI

[Open the board map](html/index.html) · [Internal contract](../contracts/README.md) · [Board study](../docs/PHASE-9-RESULTS.md)

[![BETTY interface map with the mixer-only budget and converter signal inspector](assets/previews/board-explorer.png)](html/index.html)

Open **`fpga/board-ui/html/index.html`** in a browser from the checkout. Keep the entire `board-ui` directory together when copying it. The interface works locally without installation, a server or an internet connection. The documentation links in the footer open GitHub.

- **Bank plan** shows the proposed reservations. Compare the mixer with and without optional memory. Select a bank, then a feature to see its budget and outstanding work.
- **RTL signals** lists all 36 ports. Search for `adc_in` or `converters.sd_in` to follow the same connection from either end. Select a direction or feature and export the visible rows as CSV. The last column names direct RTL connections. Logic inside the top is identified by its Yosys cell type.
- **Freeze review** separates agreed product behavior from the versioned core interface and the open board decisions. The view is a static engineering reference. It does not connect to a mixer.

## Where to edit

| Location | Responsibility |
| --- | --- |
| [html/index.html](html/index.html) | Entry point, navigation and page structure |
| [css/base.css](css/base.css) | Typography, colors, layout and shared controls |
| [css/banks.css](css/banks.css) | Bank diagram, allocation bars and inspector |
| [css/views.css](css/views.css) | Signal table, review and footer |
| [css/responsive.css](css/responsive.css) | Small-screen layouts |
| [js/shared.js](js/shared.js) | Shared state, data access and presentation helpers |
| [js/banks.js](js/banks.js) | Memory budgets, bank selection and feature details |
| [js/signals.js](js/signals.js) | Port filters and CSV export |
| [js/app.js](js/app.js) | Startup, navigation and document links |
| [js/generated/board-data.js](js/generated/board-data.js) | Generated evidence snapshot. Update the source contract and reports, then regenerate. |
| [assets/brand/betty.svg](assets/brand/betty.svg) | Local copy of the [canonical mark](../../mechanical/labels/Betty.svg) |
| [assets/previews/board-explorer.png](assets/previews/board-explorer.png) | Chromium capture used by the handbook |

The browser loads deferred scripts in the order shown in the HTML. This allows the local file to use its generated data without fetching JSON over the network. The generator only refreshes the data and logo. It preserves edits to HTML, CSS and application logic.

## Refresh and check

Run these commands from `fpga/`. The first two use Python 3.11 or newer. The browser check also needs Playwright with Chromium.

```bash
python3 scripts/board_view.py
python3 scripts/board_view.py --check
python3 audit/board_view_test.py board-ui/assets/previews/board-explorer.png
```

To verify the [logical connections](../reports/audit/port-map-U.json) with Yosys 0.33, compare the current [U hierarchy](../reports/audit/structure-U.json) and [regression](../reports/audit/regression-U.json), then run the following commands using a fresh output folder.

```bash
bash audit/port_map.sh build/port-check
python3 audit/port_map.py build/port-check build/port-check.json
python3 -c "import json; assert json.load(open('build/port-check.json')) == json.load(open('reports/audit/port-map-U.json'))"
```

The reader checks port names, widths, directions and every connected bit against the v0.1 contract and revision U sources. The connection names stop at the first module boundary or local logic. They do not identify package balls. Follow the [change review](../contracts/README.md#how-to-revise-the-contract) before replacing the snapshot.
