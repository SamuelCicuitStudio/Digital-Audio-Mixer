# Project files and TraceForge publication plan

Start at the [board gallery](../../hardware/studio/index.html) or the [system diagrams](../../hardware/system/BETTY-system-C3.pdf). A board gallery links to its native schematic, signal search, drawing set and review. CORE also has a board-specific diagram. The system book covers the entire assembly.

## Where to look

Choose a location by asking who edits the file, what consumes it and whether it can be regenerated. Extension alone cannot answer these questions.

| Content | Proposed home | Rule |
| --- | --- | --- |
| Human entry points | Project root | Keep the README, handbook, essential tool configuration and primary project files easy to open. |
| Editable design | Subsystem source directory | Keep versioned interface CSVs, PD policy JSON and schematic intent together with their consumers. |
| Shared engineering diagrams | hardware/system | Publish one system book and its audit together. Link from every board. Keep a separate board diagram only when it adds detail. |
| Board project | hardware/studio/BOARD | Keep KiCad files, local library tables and the opening gallery together. Respect tool-required filenames and relative library paths. |
| Sheet views | BOARD/svg | One drawing per sheet. Signal search opens the same drawing at the selected pin. |
| Inspectable evidence | BOARD/review | Detail views, ERC evidence, coverage, netlist comparison and a manifest tied to the current design revision. |
| Manufacturing exchange | BOARD/handoff | Schematic PDF, BOM, terminal map, placement and release notes. Generate transport archives outside the working tree. |
| Documentation and artwork | Subsystem docs and assets | Keep authored text, editable artwork and illustrations with the manual or app that owns them. Use relative links for shared artwork. |
| Build products and experiments | Ignored build directory for the producing tool | Store logs, screenshots, timing runs, temporary exports and failed attempts by run. Keep approved evidence separately. |
| Independent references | third_party | Preserve supplier layout, attribution and distribution restrictions. |

## TraceForge changes proposed for all projects

1. Have the generator declare each output with its owner, role, relative path, source revision and digest. Reserve tool-required paths. Resolve all links from this inventory, including the handbook and offline signal viewer.
2. Render one board into a fresh staging directory. Validate sheet counts, signal links, PDF references, source fingerprints and offline navigation before publishing. Flag stale handoffs explicitly when a design has changed.
3. Compare the previous manifest with the new one. Retire only previously generated files whose hashes still match. Preserve user edits, unknown files, native backups and imported libraries. Report conflicts before replacing a published set.
4. For a multiboard project publish shared documents once. For single-board projects allow the system view in the schematic. Omit empty sections and report missing required evidence explicitly.
5. Test by generating twice, renaming a sheet, removing a sheet, modifying an output manually and interrupting a build. Require stable paths, no duplicate plot trees, preserved edits and a usable previous release after failure.

## BETTY folder map

| Open this folder | You will find |
| --- | --- |
| hardware/docs | Design reviews, outstanding issues and board decisions |
| hardware/power | COMPUTER U85 and HOST U104 policy inputs, the USB budget and power sweep |
| hardware/source | TraceForge inputs, profiles and board definitions. Retired interface comparisons live in source/archive. |
| hardware/system | Shared diagram manifest, published book, evidence audit and current sources |
| mechanical/docs | Assembly constraints and packaging decisions |
| mechanical/tables | Board dimensions, mounts, connector axes, cable lengths, gaps, seats and component bounds |
| mechanical/assets | Enclosure views and board plan |
| mechanical/labels | Editable branding, panel artwork and label sheets |
| fpga/contracts | Pin, bus and protocol agreements used by both hardware and firmware |
| scripts | [Tools by subsystem](../../scripts/README.md) |

Studio still reads source.json, report.json, summary.json and netlist.xml from the project directory. Keep them there until every consumer supports the new layout. The gallery groups related files by purpose.
