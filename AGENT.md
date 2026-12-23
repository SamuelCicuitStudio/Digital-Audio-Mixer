# TraceForge Router — Schematic Studio agent guide

Use this guide for new schematics, revisions and drawing reviews. The agent owns the electrical facts, functional boundaries and visual acceptance. TraceForge Schematic Studio computes symbol positions, wire paths, sheet geometry and supported checks. Keep project-specific recipes and exceptions with the design.

**Read the operating workflow first.** Then use sections 1–9 for the circuits being drawn and sections 10–12 for revision, review and delivery. The placement guidance describes what to aim for. Only documented commands and settings are tool inputs. The diagnostic thresholds and visual checks below are review guidance, not built-in guarantees.

## Choose the right entry point

| Starting point | Use | What to preserve or check |
|---|---|---|
| New board with reviewed pin maps and named nets | `plan`, then `author` on an intent file | Resolve support ownership and interface roles before rendering |
| Explicit blocks, custom native circuits or a difficult hierarchy | `plan`, then `build` for composition studies or `author` for the full handoff | Preserve block IDs, cross-block links and embedded-symbol sources |
| Previously authored Studio folder | `edit` with a narrow JSON patch into a fresh directory | Compare the saved source to the latest native edits before rebuilding |
| Existing KiCad drawing with valuable manual work | `inspect` and `audit` first, then a scoped preview, field adjustment or native block | An arbitrary KiCad directory is not an authored revision archive |
| Complete electrical inventory and a deliberate single-sheet redraw | `redraw` with a functional plan | This reconstructs artwork. It cannot recover the original drawing from a netlist alone |
| Several physical PCBs | `author` on a system manifest | One project per board, explicit cable contacts between boards |
| Existing native drawing needing a separate review document | `publish` | Keep the drawing and the publication distinct |

## Operational workflow

### A. Set up a reproducible session

Run commands from the TraceForge Router checkout's `schematic-authoring` directory. Read its `AGENTS.md`, `studio/README.md` and the relevant topic guides. Use the checked-out CLI's `--help` to resolve version differences. The PowerShell examples assume a repository virtual environment, Python 3.11 or later and KiCad 10 with its CLI. On a new machine follow the installation instructions in `studio/README.md` and `studio/requirements.txt`.

```powershell
$py = '..\.venv\Scripts\python.exe'
$run = Join-Path $env:TEMP ('studio-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $run | Out-Null
& $py -B -m studio --help
& $py -B -m studio describe --brief
& $py -B -m studio lessons --operation author --limit 3
```

Use the actual operation for lessons. Skip history if unavailable or disabled. Treat previous suggestions as observations. For tests, isolate the log by setting `$env:STUDIO_LESSONS_DIR = Join-Path $run 'lessons'` in the test session.

When several agents use the tool, use independent run folders, logs and output paths. Pin a stable checkout or isolated worktree if another session is modifying the renderer. Keep the engine directories and templates at their expected relative paths. Avoid editing a shared installation, clearing another session's cache or launching multiple full builds for the same input. Use `--no-cache` with author or edit for an independent render, or `build --cache PATH` with a private cache. Keep published artifacts separate from work directories.

### B. Learn the input format with a small working example

These are bundled examples. Run the setup above once. All output directories in this guide are distinct. On another attempt use a new run directory.

```powershell
$src = 'studio/trial-kit/compact.json'
& $py -B -m studio describe --kit studio/trial-kit/parts.json
& $py -B -m studio plan $src --brief
& $py -B -m studio author $src --draft --brief --no-cache -o "$run/draft"
& $py -B -m studio find "$run/draft" U8.3
& $py -B -m studio inspect "$run/draft" --brief
& $py -B -m studio audit "$run/draft" --details
```

Read each command's response before continuing. Stop on a failed input or blocked build. Open the native schematic and the gallery. Trace the searched terminal to its actual endpoint. A draft is useful for geometry, ownership, SVG, XML and available source-pin checks. ERC, complete component checks and the final handoff are pending.

For an agent that sends JSON, the Node adapter accepts requests on stdin from the same directory. Run it as an alternative to the equivalent CLI operation.

```powershell
'{"operation":"plan","input":"studio/trial-kit/compact.json","brief":true}' |
    node authoring/tool.mjs
```

Use `input` for a path, or `project` for an inline design where supported. Relative references in a file resolve from that file. Inline requests need paths relative to the working directory used by the adapter. Avoid mixing paths from different sessions.

### C. Encode facts once, then give Studio the minimum useful constraints

1. Start with a name, revision, descriptive title and an inventory. Use a reviewed KiCad library profile or explicit device pins. Use `& $py -B -m studio profile LIBRARY.kicad_sym SYMBOL -o PROFILE.json` to extract pin facts. Check the package, pin roles and intentional opens.
2. In `intent`, list `power_nets`, `ground_nets`, `devices` and `components`. Give a profiled device a `connections` entry for each physical pad. Use JSON `null` only for a confirmed open. Keep net names unique where signals differ.
3. Put repeated passive facts in a `catalog`. Each instance gets its own `ref`, catalog `part` or explicit properties, and ordered `between` terminals. Include supplied ratings and footprint fields. Never infer a rating solely from package size.
4. Inspect automatic support assignments. Use `support` for a known device owner and `supportPin` for a known physical supply contact. Check `bypassReview` after rendering. Use `group` for related devices sharing a frame or `separate: true` for an independent block. Check for double ownership before combining blocks.
5. For explicit composition, define `blocks`, their renderer and model, and `links` keyed by signal name with the actual endpoint roles. Use `ports` for exposed signals of a standalone child. Keep the `globals` allowlist narrow. Same-name power symbols can join otherwise unrelated sections.
6. Put concise engineering instructions in the top-level `annotations` register. Anchor to a `ref` or `pin`, optionally assert its `net`, use `text` for the visible instruction, and keep supporting detail and source in `detail` and `source`. Check the printed status and the test-point register. See `studio/annotations.md`.

Example fragments for a hypothetical device with a verified supply on pad 12. Substitute actual references and a valid local catalog entry.

```json
{"ref":"C7","part":"Bypass","between":["VDD","GND"],"supportPin":"U2.12"}
```

```json
{"annotations":[{"kind":"pcb","pin":"U2.12","net":"VDD","text":"Place C7 at this supply pin with a short return."}]}
```

### D. Select the authoring model and renderer

Most designs should start with the intent workflow. Use explicit blocks when the support network, symbol choice or preservation requirement needs tighter control. Read `studio/renderers.md` for accepted inputs. Use the renderer's own examples for its schema.

| Renderer or pathway | Practical use |
|---|---|
| `device` | Individual devices, recognized headers and flexible pin banks. Check whether the actual symbol family was recognized. |
| `circuit` | IC and local support, recognized converters, switching networks and functional subcircuits. Keep the complete topology available to the renderer. |
| `passive` | A chain, shunts, bank or divider of two-terminal components. Do not detach feedback from its owner just to simplify generation. |
| `mcu` and `storage` | Package profiles with matching instances, recipes and supported unit modes. Confirm single or split units retain their physical identity. |
| `usb` | Supported standalone USB 2.0 Type-C sink profiles. Other roles and high-speed paths require their own verified circuit facts. |
| `native` | Reviewed standalone KiCad artwork with embedded symbols. Preserve its local wiring, fields and intentional opens. Keep its archived source files. |
| Functional inventory via `redraw` | Explicit single-sheet circuits, branches, device banks and known motifs. See section 10 before using this on existing work. |

When a discrete component is recognized but the topology is rejected, first check whether its companion components were split into unrelated blocks. Restore the actual stage or select an appropriate supported motif. If the topology remains unsupported, use reviewed native artwork or report the missing capability. Never hide the failure with an IC box or disable an electrical check.

### E. Study page organization before the full build

```powershell
$study = 'studio/examples/processor-interfaces.json'
& $py -B -m studio plan $study --map "$run/interfaces.svg" --brief
& $py -B -m studio plan $study --floorplan "$run/architecture.svg" --brief
```

Use the map to inspect relationships and the floorplan to study block arrangement. Inspect ownership, cut signals, rejected candidates and proposed sheet counts. These study files do not supply KiCad coordinates. Confirm the final parent and children on native plots.

Start with automatic sheets. For a real design boundary use `policy.sheets` with `auto`, `single` or `hierarchy`. Use `maxPaper`, `maxBlocks`, `together`, `apart` and `buses` selectively. Explicit `sheets` determine membership. Edit them directly instead of overriding them with `--sheets`. Use `ordered: true` only where a fixed order improves reading. For a system manifest set policy on the individual boards.

Example policy to merge into a design after checking its interfaces:

```json
{
  "policy": {
    "sheets": "auto",
    "floorplan": {"mode":"auto","strategy":"auto","interfaceBraces":true},
    "functionalGrouping": {"mode":"organize","automatic":true,"gap":2.5},
    "symmetry": {"symbolUnits":"auto","hierarchicalSheets":"auto"}
  }
}
```

- `floorplan.mode` set to `auto` enables a native candidate on eligible parent topologies. A preview or study strategy alone does not force the final page. Inspect the selected strategy and fallback reason.
- Use roles and side preferences when central controllers, opposing connectors or support sheets are ambiguous. Declare symmetry families only for real peers. Compare with unconstrained placement so a single outlier cannot inflate every sibling.
- `functionalGrouping` names existing terminals. `annotate` keeps existing pin rows. `organize` permits reordering and spacing before routing. For explicit groups, use the symbol reference and physical pin numbers or sheet ID and signal names. A brace does not create connectivity.
- Check both ends of grouped interfaces. Automatic interface braces apply to eligible direct banks of at least three signals. Explicit functional grouping takes precedence. Review fragmented or missing groups in the report.
- For parallel memory inspect `parallelRows`, `memoryTrace` and the applicable wire or bus verification results. Check bit swaps, individual controls and series nodes. Specify verified `termination` roles as `series`, `parallel` or `differential`. Compare direct wiring and native buses where useful.
- For repeated channels and shared buses, test the complete relationship on one representative instance. Check every variant after expansion, including mirrored connectors and alternate pin maps.

See `studio/FLOORPLANNING.md`, `studio/FUNCTIONAL-GROUPS.md`, `studio/hierarchy.md` and `studio/NATIVE-BANKS.md` for current eligibility rules.

## 1. Start with the circuit the reader needs to see

Before rendering, inspect the actual native sheets, the latest plots and the project recipe. Identify good existing artwork. Preserve it when revising unrelated circuitry. A native drawing and a regeneration from a list of terminals can produce completely different layouts in the same tool.

For each block, write a short drawing plan in the working notes.

| Decision | What the plan must identify |
|---|---|
| Reading path | Source, conditioning, controlled element, load and return |
| Anchor | Device or physical boundary around which to place the circuit |
| Local relationships | Components that must be understood together |
| Continuous wires | Paths the reader should follow without searching for labels |
| Interface | Nets crossing the boundary, their directions and destinations |
| Geometry | Preferred pin edges, branch directions, repeated lanes and reserved space |
| Explanation | What the reader needs to know about operation, defaults or placement |

For example, plan a power switch as one circuit. Put the protected input and switched output on the same horizontal path. Put the gate below it. Place the bias resistor and clamp between the **same two visible nodes**. Follow the gate resistor to the physical switch pads. Draw the auxiliary supply branch separately at the actual takeoff point.

Do this before deciding the paper size. Do not start by making a grid of named rectangles.

### Decide how much to regenerate

- For a symbol correction, preserve the block and adjust the local wires and fields needed to accommodate the symbol.
- For a poor circuit layout, rebuild one coherent stage and its immediate interfaces.
- For a poor floorplan, move complete circuits before disturbing their internal geometry.
- For a repeated pattern, correct and review one representative circuit, then apply its template to the other instances. Include the variant with the longest captions or most support components.
- When an inherited layout is better, identify why. Preserve the useful pin order, proportions, feedback route, connector orientation or annotation placement explicitly.

Record which renderer handled each difficult block and why. Distinguish native import, topology recognition, functional symbol generation and generic device fallback. Where the result is poor, inspect the decision that selected the renderer before changing coordinates.

## 2. Control whitespace at four independent levels

Excess space often enters the drawing more than once. Diagnose it from the inside out.

| Level | Typical symptom | First correction |
|---|---|---|
| Symbol | A tall empty IC or connector with widely separated contacts | Recompute pin groups and separate pin pitch from branch pitch |
| Circuit | A small circuit surrounded by long stubs and isolated parts | Bring support parts back to their owners and align endpoints |
| Section | A compact circuit floating in a large frame | Fit the frame to measured content and remove inherited row height |
| Sheet | A large empty strip or corner, or a jump to a larger paper size | Repack independent sections, try other orientations and repeat the fit |

**Never make small components look larger by enlarging all symbols to fill the page.** Restore useful proportions first. Keep the approved symbol scale, readable text and an intentional hierarchy of titles, labels and fields.

### Measure the drawing before allocating frames

1. Place the electrical content locally, without its decorative border.
2. Measure symbol bodies, pin artwork, pin names and numbers, wires, junctions, power glyphs, labels, no-connect marks, visible fields, braces, notes and title.
3. Apply rotations, mirroring, justification and actual font extents. Include the drawn extremity of a ground triangle or power arrow. Exclude hidden properties, invisible construction objects and stale empty reservations.
4. Keep three measurements per section. Measure the electrical drawing alone, the drawing with annotations and useful margins, and the final allocated rectangle.
5. Calculate the natural frame from the second measurement. Measure again after routing and text wrapping.
6. Use the actual title block and border exclusions when packing the sheet. An exclusion in one corner should not automatically consume a full-width strip.

Use these metrics together. A bounding rectangle is an envelope, not a count of colored pixels.

    frame utilization = natural frame area / allocated frame area
    horizontal expansion = allocated width / natural width
    vertical expansion = allocated height / natural height
    sheet utilization = sum of natural frame areas / usable drawing area
    frame coverage = sum of allocated frame areas / usable drawing area

High frame coverage can coexist with poor sheet utilization. Never reward larger empty rectangles as an improvement. A tight frame around a badly stretched symbol can also score well. Inspect symbol dimensions and circuit spacing separately.

Suggested initial review triggers, adjustable for house style and project needs:

- Flag a frame below 65% utilization. Investigate a frame below 45% before accepting the page.
- Flag a width or height more than 1.5 times its measured natural dimension.
- Compare repeated stages. Investigate more than 15% difference in corresponding dimensions when the circuits have equivalent content.
- Flag large empty strips inside a device, between neighboring sections, at the bottom of a stack or at the right of a row. Identify what actually requires the space.
- Flag apparent density improvements caused by hiding ratings, shrinking text, suppressing captions, moving notes into unrelated tables or replacing direct wires with labels.

These are diagnostic defaults. A deliberate isolation boundary, long bus, alignment corridor or reserved variant may justify space. Record the reason. Do not make a sparse circuit artificially dense to satisfy a ratio.

### Pack by natural size

- Give a row a maximum height for packing purposes. Draw each member's border around its own content.
- A stack may end early. Keep unused space available to neighboring blocks. Never automatically assign the remainder to its last child.
- A short last column may stay short. Never double its width merely to close the row.
- Permit a tall block to span several short neighbors. Allow two short blocks to occupy the space next to a tall block.
- Align headings, primary signal paths, connector faces and repeated rows. Matching every outer border is optional.
- For sparse helper content, consider a small inset, a shared service strip or a compact subsection. A mounting-hole bank does not need the footprint of a controller section.
- Keep repeated channels equal in **useful geometry**. Do not pad every channel to match a single exceptional variant.
- Avoid nested decorative frames. Each boundary should explain a real functional distinction.

Generate several candidates from the same measured circuits. Try landscape and portrait, two or more columns, short stacks, spans and alternative groupings. Compare a hand-specified arrangement with an independently packed candidate. If a smaller sheet fails, identify the limiting block and the number of grid units by which it fails. Resize the offending arrangement before accepting a larger sheet.

Reject collisions, clipped content, unreadable text, misleading symbols and ambiguous connectivity first. Among valid candidates, prefer visible important paths, consistent repeated circuits, fewer crossings and detours, lower frame inflation and a smaller practical page. Never choose solely by frame coverage or minimum sheet count.

## 3. Symbol selection is a functional decision

Inspect the part function, terminal roles, package and actual connections. A reference prefix alone cannot distinguish a TVS array from a rectifier, a solder pad from a fitted connector, or a switch header from a physical switch.

Prefer a verified standard schematic symbol. If a suitable one is unavailable, build recognizable artwork with the proper terminals. Preserve numbers and meanings when rotating, mirroring or regrouping. Check the rendered result, including hidden pin names and the direction of polarized elements.

| Physical function | Preferred representation | Frequent failure to prevent |
|---|---|---|
| Resistor, capacitor, inductor | Conventional two-terminal symbol and compact field stack | Generic two-pin IC, ambiguous polarity, rating text over a wire |
| Polarized capacitor | Explicit polarity marking on the actual positive terminal | Plus sign hidden under the reference or reversed after rotation |
| Ferrite bead, fuse, PTC | Appropriate series symbol with function and relevant rating | Indistinguishable generic resistor in a protected power path |
| Rectifier, Schottky, Zener, LED | Correct diode family artwork with recognizable cathode and LED arrows where applicable | One generic diode for every function or a rectangular IC |
| Unidirectional or bidirectional TVS | Correct protection artwork and connection to the real return | Ordinary rectifier symbol for a bidirectional clamp |
| MOSFET, BJT | Conventional semiconductor symbol with correct terminal orientation and channel type | Single transistor split into units or redrawn as a box |
| Dual transistor package | Separate functional units when useful, with one shared physical reference | Treating duplicate package pads as independent transistors |
| Operational amplifier, comparator | Triangle with correct input signs and accessible output | A pin-order rectangle that hides feedback or hysteresis |
| Crystal, resonator, oscillator | Passive resonator or powered oscillator according to the actual device | Oscillator drawn as a two-pin crystal |
| Mechanical switch | Contact artwork showing real poles, throws and normal state | Drawing an external switch as if fitted on the PCB |
| Jumper or solder bridge | Open, closed or selectable bridge artwork corresponding to assembly intent | A permanent short or an ordinary test point |
| Test point | Recognizable single access point at the measured net | Empty IC or an extra series device |
| Connector, header, wire pads | Compact numbered contacts matching the actual board interface | Tall blank rectangle with lines entering arbitrary sides |

Use recognizable custom symbols when the device has no direct library equivalent. Avoid inventing unverified internal circuitry. A functional IC rectangle is appropriate for a real IC when it communicates the relevant function better than internal artwork.

## 4. Discrete circuits and protection

### Transistors and switches

- Orient the main conduction path first. Place control circuitry on the side that gives the shortest readable connection to gate or base.
- Keep the source or emitter reference visible. Draw the bias element and clamp back to the node they actually reference.
- Show parallel devices as parallel branches between common visible rails. Do not force the reader to infer a parallel network from repeated labels.
- Place a series gate or base resistor on its control wire. Place the control header or actual driver near the free end.
- Keep distinct the gate-control path, main switched path and any auxiliary feed. Avoid drawing an auxiliary jumper as if all load current must traverse it.
- Use a body-diode depiction whose direction agrees with the mapped terminals. Keep the reference and part number outside the conduction and gate paths.
- If using a symbol for a package with a duplicate tab connection, preserve the electrical relationship without creating a second apparent switch.

### ESD and TVS protection

Start at the exposed connector. Identify the protected lines, the clamp return, any steering supply and whether the component is a shunt or a true flow-through device.

**Single shunt.** Draw the signal continuously. Branch at a visible junction into the TVS and then to its actual return. Place the protection beside the connector-side node. A shunt must not look like a series filter.

**Two-line CAN protection.** Place CANH and CANL on parallel tracks from transceiver to connector. Put the protection beside the connector and branch both lines visibly to its signal pins. Keep the common terminal and return short and visible. Place the termination resistor and jumper in a separate vertical column across the pair. Do not insert protection in the termination branch.

**Multi-line arrays.** Place the protected lines in the same order at the array and connector where the actual mapping permits. Put a compact array adjacent to its owning group. Show each protected signal pin, the actual reference or steering supply and its return. Use verified internal protection artwork when available. Otherwise use a compact, explicitly named protection symbol with meaningful signal names and supply pins.

**Shared array across connectors.** Place the array between or immediately adjacent to the served connector groups. If direct wiring would produce excessive crossings, use short aligned labels at both ends and a concise ownership caption. Never leave a bank of anonymous protection boxes in a distant corner.

**Flow-through device.** Only show entry and exit terminals when they exist on the actual part. Preserve separate physical pins even where the internal path joins them. Never invent a second signal pin for a one-terminal clamp channel.

For all cases, preserve chassis, shield, logic ground, analog ground and supply distinctions. The schematic must state where transient current returns without implying a different electrical connection. Add a brief connector-side placement note when useful.

## 5. PCB interfaces, headers, cable ends and service contacts

### Identify what is physically on this board

| Interface | How to draw it |
|---|---|
| Direct soldered wires | Numbered wire-pad or solder-terminal artwork. State cable destination and conductor function. |
| Pin or socket header | One recognizable contact per circuit, compact regular pitch, visible numbering and pin-one indication when relevant. |
| Keyed wire-to-board connector | Header artwork with contact order, connector family or mating description and cable ID. |
| Remote panel connector wired to pads | Draw the local pads. Identify the remote connector in the caption or a clearly marked off-board inset. |
| Board-to-board mezzanine | Identify both boards and mating references. Group contacts by actual interface, retain row and pad IDs, and show returns and reserved positions. |
| Multi-row header | Preserve odd/even or row-letter numbering. State the reference view when a cable or mating face changes apparent order. |
| Debug or programming header | Show reference voltage, clock, data, reset, return and any key. Mark DNP without obscuring the contacts. |
| Switched jack | Show the actual normalled contacts and their resting state, with the plug function identified. |
| Shield and mechanical tabs | Distinguish connected shield contacts from mechanical mounting features. Do not invent a ground connection. |
| Mounting hole | Use compact mechanical artwork. Show a connection only for an electrically connected feature. |

### Keep connector pitch independent of branch spacing

This is a priority rule. A three-pin header with two resistor networks must remain visibly a three-pin header.

1. Establish a compact, regular contact pitch from the actual contact artwork and readable numbers.
2. Leave a short straight exit from each contact.
3. Fan out to the circuit lanes outside the connector body using aligned orthogonal bends.
4. Put pull-ups, filters, clamps and resistor field stacks on the expanded lanes.
5. Use one clear ground branch or return spine where appropriate.
6. Keep the contact sequence intact. Never spread two contacts several centimetres apart just to fit a resistor's ratings.

For a seven-way harness carrying axes and buttons, use one compact seven-contact symbol. Organize the external RC filters and button pull-ups into separate aligned groups. A connector must not become a full-height wall separating its own circuits.

For a two-pad external switch, draw two solder contacts with their numbers. Route the control wire directly to one and the return downward from the other. If the remote switch is useful for understanding, show it outside the PCB boundary with an explicit off-board note.

### Cable and board mapping

Keep the visible connector number, local pad number, net identity, mating destination and cable orientation understandable together. Use an adjacent compact mapping table for a real reversal or nontrivial permutation. Clearly distinguish a board-side view from a mating-face view.

For high-count connectors, preserve recognizable contact artwork while dividing the symbol into logical banks if necessary. Keep each bank's physical reference, unit, pin range and destination legible. Use a single reference for one physical connector. Account for every occupied, spare, return and intentionally unused contact.

## 6. Controllers, bypass networks and supply units

- Group pins by electrical use. Keep pin numbers attached to the correct physical terminals while arranging the symbol in functional order.
- Start small controllers as one compact unit. Compare with a split version if supply banks or unused pins dominate the height.
- Do not allocate the full height of a capacitor plus all rating fields to each individual supply pin. Keep pins compact and fan out to a nearby bypass row or bank.
- Group same-domain bypass capacitors on a shared visible rail where valid. Preserve individual pin ownership with short captions or a pin-to-capacitor key.
- Keep VCAP, reference, analog filtering, separate I/O domains and bulk storage distinguishable. Respect actual connections even when nominal voltages match.
- Keep crystal and load components close to the oscillator pins. Keep reset, boot, debug and enable circuitry beside the associated pins.
- Place exposed-pad and ground pins together when appropriate. Keep no-connect crosses attached to a visible pin stub on the symbol edge. A detached name floating near a ground symbol is a rendering failure.
- For large devices, split by meaningful function or bank. Make the power unit and associated bypass easy to find. Avoid tiny isolated units in large empty frames.

## 7. Regulators, feedback and analog circuits

### Switching converters

Place the energy path first. For a buck, arrange the input capacitors beside VIN, SW leading to the inductor and then to the output capacitors. Route the sense path from its actual output node back to FB. Place BOOT next to SW with the bootstrap capacitor visibly bridging them. Keep the local VCC bypass, compensation, soft-start, enable and status pins accessible.

Size the regulator body from its actual pin groups. Adding PG, a sense input or one optional control pin should reserve local space. It should not force every pin to a larger pitch. An unused PG still needs a visible pin and attached no-connect mark. Inspect the final rendered location after any compact-layout optimization.

For boost, inverting, isolated or other supplies, derive the arrangement from their real topology. Avoid applying a buck topology to an incompatible circuit.

### Linear regulators and references

Keep the input, device and output in one compact reading path. Place capacitors at their owning nodes. Keep adjustment, noise-reduction and enable parts local. A three-terminal supply can share a row with another small circuit without borrowing the taller circuit's frame height.

### Amplifiers, filters and converters

Use the amplifier's input signs and feedback path as the anchor. Draw the feedback loop continuously whenever practical. Align matched differential legs and keep polarity clear. Place input coupling, bias and shunt parts on their own paths. Put the reference network beside the pin or stage it serves.

For ADCs and DACs, align channels and separate analog signal groups, digital timing, control and supply domains. Put LDO, filter, common-mode and reference capacitors beside the correct owner. Avoid independent distant boxes containing only a capacitor or two.

## 8. Wires, power symbols, braces and visible fields

### Routing order

Align endpoints, reorder eligible schematic pins, rotate or mirror the appropriate symbol, move local support, reserve a routing lane, then reconsider the frame. Use labels where they reduce genuine complexity. A short local relationship should rarely require a search for the matching label.

Keep differential pairs parallel and related signals consistently ordered. Avoid tiny last-minute steps at connector exits, gratuitous U-turns, long perimeter detours, hidden junctions and ambiguous wire crossings. A wire must never pass through unrelated artwork or a field.

Positive supply symbols normally point upward. Ground symbols point downward. Place a short orthogonal stub on a side-facing terminal. Combine close same-net returns on a visible spine when useful. If facing symbols collide, move the complete symbol and stub horizontally, then recheck both the glyph and caption against the surrounding fields.

### Signal grouping and braces

- Plan groups before pin placement. Reserve more space between groups than between pins in the same group. Apply spacing along the appropriate axis on all four edges.
- Braces must span only their actual members. Align sibling braces on a common spine close to their pins.
- Reserve separate caption space for opposite banks. Each brace must face its owning pins. Avoid duplicate inner and outer braces repeating the same meaning.
- Prefer horizontal captions. Choose a consistent readable size and orientation across siblings. Shorten redundant wording or reserve local space before rotating isolated captions.
- Apply identical rules to sheet symbols, IC units and connector banks. Check the actual plot after mirroring.

### Information hierarchy

Make the reference, part identity and essential values easy to read first. Keep supporting ratings in a consistent stack close to the part. Separate inductor RMS current, saturation current and DCR. Preserve capacitor voltage, dielectric and tolerance and resistor power and tolerance when supplied and relevant.

Keep useful notes close to the region they explain. Favor operating conditions, default switch state, cable mapping, placement intent and short verified calculations. Remove headings that repeat a reference without explaining function. Wrap notes to a sensible line length. One long text line must not dictate the width of an entire sheet.

## 9. Hierarchy and repeated circuits

Use a single sheet when a coherent circuit fits at readable scale. Use hierarchy when a meaningful functional boundary reduces complexity. Avoid a separate page for every minor component or connector.

Plan parent sheets from the connections between children. Put strongly connected blocks together. Reserve space for title, ports, bus lanes, groups and braces before choosing sheet-symbol dimensions. Compare the final native root with the planned architecture. A correct planning SVG does not establish a readable KiCad parent page.

For repeated channels align connector rows, protection, filters, amplifiers and outputs. Keep the same relative geometry unless the circuit actually differs. Place variations in the smallest local region that needs to change.

## 10. Revise a drawing without losing good work

Start with the live project. Compare its current native sheets with the most recent authored source and plots. If the user changed a sheet after generation, reconcile that change before rebuilding. Keep the pre-change netlist, render and intended change list for comparison.

### A. Select the narrowest operation

The commands below are independent recipes. Substitute actual input paths for the descriptive filenames. A preview goes to a fresh location outside the live source. Inspect the result before applying it.

| Situation | Command or sequence |
|---|---|
| Read the existing sheet tree | `& $py -B -m studio inspect $root --details` |
| Inspect presentation findings | `& $py -B -m studio audit $project --details` |
| Move fields and expose supported ratings on a standalone sheet | `& $py -B -m studio fields $sheet --ratings -o "$run/fields.kicad_sch"` |
| Reuse and annotate a KiCad clipboard selection | `& $py -B -m studio fragment selection.txt --reserve C1 -o "$run/fragment"` |
| Compare recognized generic header geometry | `& $py -B -m studio symbols $before $after` |
| Preview groups on a self-contained native hierarchy | `& $py -B -m studio group-preview $root --config groups.json --brief -o "$run/groups"` |
| Verify and emit a reviewed group preview | `& $py -B -m studio group-apply "$run/groups" -o "$run/grouped"` |
| Study reflow of an eligible generated parent | `& $py -B -m studio floorplan-preview $root --config layout.json --brief -o "$run/reflow"` |
| Apply a source or policy patch to an authored archive | `& $py -B -m studio edit $previous patch.json --brief -o "$run/revision"` |

For **group preview**, use the inner grouping settings object in `groups.json`, without the surrounding policy. For example, the following fragment names two existing pairs on an illustrative symbol. Substitute actual pins and roles.

```json
{
  "mode": "annotate",
  "automatic": false,
  "groups": [
    {"owner":"U6","kind":"symbol","label":"I2C","members":["9","8"],"order":0},
    {"owner":"U6","kind":"symbol","label":"UART","members":["5","6"],"order":1}
  ]
}
```

For sheet groups use `kind: sheet`, the sheet ID as owner and actual signal names as members. Open the preview's `index.html` and `preview.json`. Compare native plots, inspect suggestions and export any revised settings. Re-run the preview for those settings. A browser selection alone does not regenerate KiCad geometry.

For **floorplan preview**, first confirm eligibility in `studio/FLOORPLANNING.md`. It requires a matching saved plan and a supported generated parent. The config can include `floorplan`, `symmetry` and `functionalGrouping`. Check the supported `compactFrames` and `repairPowerPorts` options when reviewing detached frames or power exits. Compaction can recover space on the current paper. Re-run the actual layout search to evaluate a smaller sheet. For existing buses review `studio/NATIVE-BANKS.md` before changing unit or overview groups.

For **source edits**, keep `source.json` and any `source-files` together. To try the example policy in section E, save that entire JSON object as `policy.json` in the run directory, then run:

```powershell
& $py -B -m studio edit "$run/draft" "$run/policy.json" --brief --no-cache -o "$run/revision"
```

Use a focused patch for one purpose. For example, `{"parts":{"SW2":{"separate":true}}}` requests separate treatment of an existing part. A connection patch such as `{"connections":{"U1.4":{"from":"WAKE_N","to":"ENABLE_N"}}}` is an electrical change to one terminal. Use it only when authorized. Explicit block designs accept project-level title, revision and policy edits. Device and pin patches need intent. For a system, revise the particular board input and re-author the manifest.

### B. Use functional redraw for a prepared single-sheet inventory

```powershell
& $py -B -m studio redraw $inventory -o "$run/redrawn"
```

Check all four inputs relative to the inventory folder.

| File | Meaning |
|---|---|
| `review/parts.json` | KiCad fields by physical reference |
| `review/visible.json` | Visible field names and order |
| `review/authoring/terminals.json` | Physical pad, pin name and net, with intentional opens recorded explicitly |
| `review/authoring/plan.json` | Functional sections, units, facing pins, support paths, rails, groups and optional row arrangement |

Describe each device row from a real pin or comma-separated tied pins. Series references follow the signal. A nested list describes a branch from the current node. Recheck the node before and after every series element. A shunt on the wrong side of a series resistor changes the circuit.

- For supported converters, identify the switching and feedback nets and the actual stage members. Include the bootstrap, status and sense functions. Inspect the resulting topology and every pin exit.
- Use `fieldProfile: engineering` for supported additional ratings and `captions` for function names. Use `functionInPlaceOfValue` selectively where long values interfere with reading. Confirm the native value is retained.
- Use appropriate supported glyphs such as `header`, `crystal` or `dualSchottky` on suitable devices. Consider `groundBank` for tied returns and the `driven_switch` motif for a supported driver-to-gate path.
- For `rows`, name every section once. A nested list inside a row can stack several shorter sections in a column. Compare the result to packing without forced rows. Look for the last child absorbing unused height and the last column becoming unnecessarily wide.
- Read `review/layout.json`. Compare measured frames, final section rectangles, rejected paper trials, `sectionFill`, `frameFill` and the actual rendered sheet. Apply section 2 to explain the first cause of wasted space.

Use the multi-page composer when the design calls for hierarchy. Check optional land-pattern recipes before a redraw because they can change the generated footprint assignments. A drawing-only revision must preserve the intended physical interface.

### C. Diagnose the first failed decision

This is the practical order to use when a large design fails repeatedly. Work on one representative circuit before paying the cost of a full build.

| Symptom | Inspect first | Corrective action and evidence |
|---|---|---|
| A converter has no local capacitors | Lowered owner and separate passive groups | Put the actual bypass and filter network with the owner. Verify each capacitor appears once and the pin-to-cap wire is visible. |
| Incomplete paired interface | Expected physical pads versus the selected circuit's rendered units | Find the missing or duplicate component. Check whether a support resistor moved to a different owner between revisions. Do not bypass the completeness check. |
| A diode or transistor becomes a box or drawing is refused | Device recognition and surrounding topology | Supply the full supported relationship, including driver or branch, or preserve verified native artwork. Check polarity and terminal positions on the plot. |
| No clear hierarchical wire exit | Pin side, nearby fields, return stubs and the location of the consuming stage | Try a clearer facing edge. Keep a tightly coupled sense or attach circuit together if it belongs on the same page. Recheck the resulting sheet boundary. |
| Ground touches a capacitor rating | Actual glyph and transformed text bounds | Stagger the supply branch horizontally or change local pin spacing. Replot both neighboring components. |
| A parent differs from the architecture study | Candidate eligibility, selected strategy, buses and explicit sheet constraints | Read the actual plan and fallback reason. Preview the parent and compare native sheet pins to child ports. |
| A smaller sheet is rejected | Natural frame dimensions, largest row, forced order, title exclusion and wrapping | Try independent stacks, shorter local notes and compact pin banks. Check `sideStack` where available. |
| A result changes between agents | Checkout, input revision, native imports, renderer choice, profiles, policy, adapters and cache | Reproduce the same small case with isolated outputs and one uncached run. Change one variable at a time. |

When a project needs a specialized adapter, document the exact split between stock Studio behavior and project-specific logic. Keep the adapter in the project's tooling area. A custom renderer should consume the same verified inventory, account for every pad, and pass the same native comparisons. Avoid one-off edits to generated SVGs, hardcoded reference-specific behavior in the general renderer and hidden changes to shared installations.

## 11. Verify and deliver

### Build, inspect and trace

For an intent file, run the full workflow below after accepting the draft. Use the actual design file in place of the trial input. For an explicit block study, the second command shows an alternative composition workflow. Do not run both on every iteration.

```powershell
& $py -B -m studio author $src --brief --progress-file "$run/events.ndjson" -o "$run/full"
& $py -B -m studio build studio/examples/control.json --compare --cache "$run/cache" -o "$run/study"
```

Use `--progress` for live status. Use `--compare` to measure generated alternatives when a choice is difficult. It does not enumerate every imaginable layout. Use `build --fast` for quick studies, `build --flat` to test a single-sheet composition and `build --strict` for a strict review gate. Use `--no-publish` to omit the separate review publication where supported. This differs from `--draft`.

Review the actual outputs that apply to the operation.

| Output or command | What to examine |
|---|---|
| `summary.json` and command status | Draft or full, drawing and delivery status, pin checks, missing facts and elapsed time. A successful exit may still require review. |
| `report.json` and `plan.json` | Selected sheets, placement decisions, alternative costs, fallback links, wire crossings, power and grouping findings |
| `index.html`, `signals.html` where generated and `find` | Trace references, units, pads, nets and notes to the actual plotted endpoints |
| Native root, child sheets, SVGs and schematic PDF | Compare the intended floorplan with the actual presentation at page, circuit and pin scale |
| `netlist.xml`, ERC and `handoff/review.json` | Actual connections, part completeness and unresolved findings |
| Handoff records where generated | Review terminal locations, support ownership, placement notes, test access and parts list |
| `review/detail-views.pdf`, review manifest and publication report | Offline detail views, missing coverage, warnings and traceability to current native drawings |

Use `inspect` for hierarchy and `audit` for presentation. Verify recognized headers with `symbols` where appropriate. Zero recognized samples provide no evidence about other connector families. For a visual-only change compare the physical terminal groups, intentional opens, scoped names, values, footprints and DNP states with the baseline. Check that the same board connections survive. Escalate any unexpected electrical change separately.

For an existing project, `& $py -B -m studio docs $project --dry-run` reviews documentation settings. Use `publish` when the schematic is accepted and only the offline review needs refreshing.

```powershell
& $py -B -m studio publish "$run/full" --mode engineering -o "$run/review"
```

See `studio/publishing/README.md` for optional PDF dependencies, themes and view settings. A clean publication does not resolve an ERC warning. Keep one current published set. Store intermediate experiments outside the delivered folders.

### Multi-board systems and explanatory diagrams

Use one manifest containing `boards` and explicit cable endpoints. Read `studio/examples/remote-panel.json` and `studio/hierarchy.md`. Trace each conductor across the actual two connector contacts, including reversed cable order, returns and shields. A sheet boundary and a physical cable represent different relationships.

Review generated system views and the questions in the audit. Read `studio/diagrams/README.md` before creating reviewed engineering plates. For an existing netlist, use the following discovery workflow.

```powershell
& $py -B -m studio analyze --board "Board=$run/full/netlist.xml" -o "$run/digest.json" --draft-views "$run/views.json"
& $py -B -m studio diagrams --board "Board=$run/full/netlist.xml" --brief-only -o "$run/questions.json"
```

For several boards repeat `--board NAME=PATH` and provide the verified harness CSV to `diagrams --harness`. Choose subjects according to what the reader needs to trace. Separate power distribution, sequencing, clock sources, control buses and primary signal paths when combining them would obscure relationships. Show pull-ups, switching or protection where they explain behavior. Resolve the generated questions and review the manifest before rendering with `& $py -B -m studio diagrams MANIFEST -o OUTPUT`. Keep unverified current, timing and startup assumptions explicit.

## 12. Acceptance and feedback

Apply the relevant checks below to the drawing. When improving the tool itself, turn a recurring failure into a minimal anonymous fixture. Use measurable relationships instead of saved coordinates or project-specific references.

### Minimum regression tests

1. Place two equivalent 80-unit CAN sections beside a 274-unit controller. Both CAN sections must remain close to natural height. Leave the remaining space for another block.
2. Put a short service strip last in a stack and a small regulator last in a row. Permute the order. Neither should suddenly grow because it became last.
3. Give a three-contact header two long pull-up networks. Verify that external wire lanes spread while contact pitch stays compact.
4. Add a fifth field to a bypass capacitor. Verify the nearest ground symbol and the next component's fields remain clear.
5. Add an unused PG pin to a compact regulator. Confirm that its pin touches the symbol body, its number and name are visible, and its no-connect is clear of the return.
6. Render a two-line protector and selectable termination. Confirm the main pair remains continuous, both clamp connections are visible and the termination is a separate branch.
7. Render a single MOSFET, Zener and two solder pads. Reject generic IC boxes and unnecessary multi-unit representations.
8. Mirror a connector and a multi-bank IC. Recheck all pin numbers, caption orientation, group gaps, brace proximity and power-symbol direction.
9. Render a large symbol with excessive internal blank rows in a perfectly fitted frame. The symbol-level review must still flag it.
10. Regenerate the same recipe twice with isolated caches. Compare measured placements and explain material differences.

### Final visual review

Export the native drawing and inspect it at three scales. At full page, check the architecture, relative density and unused space. At section scale, trace the main electrical paths and support ownership. At pin scale, inspect contacts, small fields, polarity marks, no-connects, junctions and power glyphs.

For each rejected section, report the symptom, the first placement decision that caused it, the correction and the rendered evidence. Include before-and-after frame sizes, natural size, paper choice and any remaining exceptions. A clean automatic ink report cannot establish that the drawing is understandable.

Preserve terminal assignments while moving artwork. Keep the source recipe and published drawings consistent. Correct recurring faults in the reusable renderer or planner and retain a small visual regression fixture. Finish with a concise account of which pages were actually inspected.

### Close the loop

Report the selected source and renderer, scope of the change, native comparisons, sheets visually inspected and remaining exceptions. State whether the result is a plan, draft, reviewed drawing or full handoff. Explain any deviation from the intended organization.

If a specific obstacle required a workaround or unexpected retry, use the returned `lessons.run` ID to record an anonymous finding and a concrete improvement. Omit paths, project identifiers, client details, inventories and raw logs. Use `--worked` only after checking the result. See `studio/LESSONS.md`.

```powershell
& $py -B -m studio lessons --run $runId --difficulty $observedIssue --fix $proposedImprovement
```

Use `& $py -B -m studio feedback $archive` to read measured results from a saved feedback ZIP. Keep project-specific lessons separate from general drawing rules.
