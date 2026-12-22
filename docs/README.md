# BETTY engineering handbook

Start with [who does what](architecture/RESPONSIBILITIES.md). Follow the [control protocol](../protocol/README.md) from a tablet or PC to the firmware, then review [session storage](architecture/SESSIONS.md).

**[Interactive edition](../DOCUMENTATION.html)** · [How the handbook is built](../scripts/handbook/README.md)

Open `DOCUMENTATION.html` in a local checkout. Press **Ctrl K** or **/** to search across all chapters. Select a heading in the right column or use **On this page** on a small screen. Bookmarks and reading preferences stay in your browser.

[Feature list](FEATURES.md) · [Wi-Fi modes and recovery](decisions/ADR-005.md#wireless-operating-contract) · [Updates](architecture/OFFLINE-UPDATES.md) · [Overview](../README.md) · [Product charter](../PROJECT.md) · [Current status](progress/STATUS.md) · [Roadmap](ROADMAP.md) · [Change history](progress/SESSION-LOG.md)

## Find the code

The left navigation has **Firmware** for [STM32 and ESP32](../firmware/README.md) and **Software & drivers** for [BETTY Control and BETTY Audio](../software/README.md). The [FPGA](../fpga/README.md) has its own chapter. Open a project page to find its source, build entry and tests.

## Tablet control

Use an iPad or Android tablet to walk the room and adjust a monitor mix. Join BETTY’s hotspot and open the mixer page in a browser, or find the unit by name in the planned installed app. Both paths are designed to work without internet. See [one web console for firmware and Flutter](architecture/BETTY-CONTROL.md) for the build plan. The screenshots and walkthrough use a simulated mixer.

![Find BETTY on a tablet and adjust a monitor mix](../control-ui/assets/previews/tablet-guide.png)

[Rehearse the tablet workflow](../control-ui/index.html?demo=tablet) · [Browser console](../control-ui/index.html) · [Rear recovery button](../mechanical/board-fit.html#rear)

**Current engineering phase** · [FPGA workspace](../fpga/README.md) · [System specification](../fpga/docs/FPGA-ARCHITECTURE.md) · [Validation report](../fpga/docs/FPGA-VALIDATION-REPORT.md)

## Find a signal or connector

Start with the [signal path index](architecture/SYSTEM.md#follow-a-signal). In the [offline Architecture view](../DOCUMENTATION.html#/architecture), choose a topic and a drawing. Select the drawing to enlarge it, or **Read section** for the detailed guide. Use **View in architecture** under a diagram to return to that same view.

## Read from the system down

1. **Start with a show.** Review [operating modes and cabling](architecture/PRODUCT-CONCEPT.md), [current diagrams](architecture/visuals/README.md) and the [offline patch planner](architecture/patch-planner.html). Try [the operator console](../control-ui/README.md) and check [feature status](../control-ui/FEATURES.md).
2. **Size the group.** Choose the [master and channel map](architecture/LINKED-MIXERS.md). Download the [bandwidth planner](architecture/bandwidth.html) to compare module counts, patches, rates and local USB profiles offline.
3. **Follow the audio.** Trace the [FPGA and controller boundary](architecture/SYSTEM.md), [latency budget](architecture/LATENCY-BUDGET.md) and [power estimates](research/POWER.md).
4. **Inspect the product.** Open the [assembly study](../mechanical/README.md), [component list and PCB layout](../mechanical/docs/PACKAGING.md), [panel labels](../mechanical/labels/README.md) and [mechanical drawings](architecture/visuals/29-envelope.svg).
5. **Check the evidence.** Link [requirements](REQUIREMENTS.md) to [research](research/README.md), [decisions](decisions/README.md) and [verification](validation/TEST-PLAN.md).

## Find a subsystem

| Subsystem | Requirements | Research and design | Tests |
| --- | --- | --- | --- |
| FLEX input and output changeover | AUD-001–008 | R02, R03 · [Patch rules](architecture/PRODUCT-CONCEPT.md#changing-direction) | V01, V02, V18 |
| Local DSP and timing | FPGA-001–004, LAT-001–004 | [ADR-003](decisions/ADR-003.md), R04, R07 · [Timing budget](architecture/LATENCY-BUDGET.md) | V02–V04, V24 |
| Local USB 2.0 and PD | USB-001–006 | R05, R08 · [ADR-004](decisions/ADR-004.md) | V05, V06, V14, [V22](validation/TEST-PLAN.md#v22-usb-audio-and-charging) |
| NETWORK and BETTY Virtual Soundcard | NET-001–005 | R06, R12 · [ADR-010](decisions/ADR-010.md) | V07, V14, [V23](validation/TEST-PLAN.md#v23-network-audio-and-control) |
| Intermodule timing and group routes | LINK-001–003 | R07, R12 · [Chain design](architecture/LINKED-MIXERS.md) | V14, V15 |
| Browser and wired monitoring | MON-001, MON-006, NET-002 | R09 · [Listening paths](architecture/PRODUCT-CONCEPT.md#monitoring) | V07, V08 |
| Enclosure, panels and cooling | MECH-001–006 | R10 · [ADR-008](decisions/ADR-008.md) | [V11](validation/TEST-PLAN.md#v11-mixer-fit) |
| Electronics, power and release | HW-001–003, SRC-001, SYS-001 | R08, R11 · [Power study](research/POWER.md) | V09, V10, V12, V13 |

### Has the mixer achieved 250 µs of latency?

This is the target for the local analog path at 96 kHz. The team still needs impulse measurements under a documented load. Host and linked routes have separate budgets.

## How the handbook grows

Each subsystem chapter starts with the job it performs and the signals crossing its boundaries. It then links to the applicable requirements, calculations, alternatives, decision records, implementation files and verification evidence. Add a chapter when there is material to read. Until then, the table above leads to the open questions.

Keep one version of each fact. For example, update the latency calculation in the budget and link to it from the converter chapter. Keep the dated history in the development log.

## Publishing progress on GitHub

The [repository home page](../README.md) introduces the product. This handbook provides the reading order. The [roadmap](ROADMAP.md) defines what completes each phase. The [status page](progress/STATUS.md) answers what changed and what comes next.

For each meaningful update, revise the relevant technical page, check its links and evidence, then update the status page and append a dated [log entry](progress/SESSION-LOG.md). Publish these changes together so readers can follow a claim back to the revision that introduced it. Change the roadmap when a phase, dependency or completion criterion changes.

Keep private correspondence, credentials, supplier quotes under restriction and unpublished design files out of the public history. Link to primary sources and cite the exact revision and page used.

For each product release, publish the editable originals alongside the outputs people can send to a fabricator or load onto a board. Identify the matching revisions, tools, third-party dependencies, license notices and verification results. Use the [license guide](../LICENSE) to match files to terms. Where a vendor component cannot be redistributed, document how to obtain it and flag any impact on the build.

<details>
<summary>Maintainer reference — file layout, terminology and update procedure</summary>

```text
Digital-Audio-Mixer/
├── README.md                          # Public overview and reading paths
├── LICENSE                            # License guide by type of work
├── LICENSES/                          # CERN-OHL-P 2.0, MIT and CC BY 4.0 texts
├── PROJECT.md                         # Product vision and scope
├── docs/
│   ├── README.md                      # Handbook index and update procedure
│   ├── REQUIREMENTS.md                # Product requirements and measurable targets
│   ├── ROADMAP.md                     # Phases, gates and dependencies
│   ├── research/
│   │   ├── README.md                  # Research backlog and evidence rules
│   │   ├── POWER.md                   # Supply comparison and phantom load estimate
│   │   └── [topic folders]/           # Research reports, source indexes, comparisons
│   ├── architecture/
│   │   ├── PRODUCT-CONCEPT.md         # Mixer and event setup
│   │   ├── bandwidth.html              # Local and network payload planner
│   │   ├── patch-planner.html         # Offline twelve-socket layout tool
│   │   ├── visuals/                   # Mixer, network, rack and print views
│   │   ├── archive/                   # Earlier image versions
│   │   ├── LINKED-MIXERS.md           # Combined control, timing and PC audio
│   │   ├── SYSTEM.md                  # Current proposed block architecture
│   │   └── LATENCY-BUDGET.md          # Quantitative latency design and measurement model
│   ├── decisions/
│   │   ├── README.md                  # Decision register
│   │   ├── ADR-004.md                 # Local USB and charging
│   │   ├── ADR-010.md                 # System Ethernet and audio links
│   │   ├── ADR-008.md                 # Compact case and 2U tray study
│   │   └── ADR-TEMPLATE.md            # Architecture decision template
│   ├── validation/
│   │   └── TEST-PLAN.md               # Requirement-linked verification plan
│   └── progress/
│       ├── STATUS.md                  # Current state and next action
│       ├── S007-REPORT.md             # Earlier split-panel concept review
│       ├── SESSION-LOG.md             # Chronological start/stop history
│       └── SESSION-TEMPLATE.md        # New session template
├── hardware/                         # KiCad modules, assembly studies and BOMs
├── control-ui/                       # Offline operator console, local assets and browser tests
├── fpga/                             # Verilog, ISE project, models, tests, FPGA specifications and evidence
├── firmware/                         # STM32 supervisor and ESP32 radio
├── software/                         # Control preview and native Windows audio package
├── mechanical/                       # Case STEP, DXF, viewer, generator and checks
└── manufacturing/                   # Future fabrication/release packages
```

The mechanical folder contains fit studies. Create the remaining planned directories when the first design files are ready.

### Document lifecycle

- Give **requirements** stable `REQ-*` IDs, observable behavior and acceptance conditions. Label proposals until approved.
- Keep one **research report** per topic. Include a source index, document revisions, page and table references, alternatives, calculations, assumptions and unresolved questions. Respect download and redistribution restrictions.
- Link the **architecture** to requirements, research, interface versions and decision records. Document changes to approved designs.
- Use the [architecture decision template](decisions/ADR-TEMPLATE.md) to record significant choices, rejected alternatives, reasons and consequences. Keep earlier records and link their replacements.
- Keep **implementation files** and module documentation together. Link to them from status notes.
- Define **verification tests** before claiming success. Record setup, hardware and software revisions, conditions, raw results, pass or fail and limitations.
- Record **progress** in the current snapshot and append to the historical log. Use verified Git revisions to identify changes.

### Status terms

| Term | Meaning |
| --- | --- |
| CONFIRMED | Explicitly requested or approved product direction |
| PROPOSED | Awaiting approval |
| OPEN | Question unresolved |
| IN PROGRESS | Work underway |
| BLOCKED | A named dependency prevents progress |
| VERIFIED | Supported by cited evidence or a completed test, as appropriate |
| DONE | Acceptance criteria met with linked evidence |
| DEFERRED | Set aside for possible future review. No implementation or acceptance gate in this revision. |
| SUPERSEDED | Replaced by a named decision |

Only record a part as selected after a decision. A written plan establishes intent. Implementation and verification require their own evidence.

### Work session protocol

1. Start with [current progress](progress/STATUS.md), the charter, this guide and the relevant requirements and decisions. Check Git status and existing files. Identify the starting point, objective and expected outputs.
2. Update technical records and evidence, refresh the status page and append a [session entry](progress/SESSION-TEMPLATE.md) with the exact changes, tests run or outstanding and next action.
3. Preserve existing edits, keep secrets and unpublished material out of commits and follow the owner's publication instructions.

</details>
