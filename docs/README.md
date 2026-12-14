# Engineering handbook

[Mixer overview](../README.md) · [Current progress](progress/STATUS.md) · [Roadmap](ROADMAP.md) · [Development log](progress/SESSION-LOG.md) · [License and reuse](../README.md#license)

## Read from the system down

1. Start with the [standard mixer concept](architecture/PRODUCT-CONCEPT.md). Try the [offline patch planner](architecture/patch-planner.html), compare [listening destinations](architecture/PRODUCT-CONCEPT.md#monitoring), check the [chassis choice and space allocation](decisions/ADR-008.md), [patch an event](architecture/PRODUCT-CONCEPT.md#at-the-event) and follow the [power supply](architecture/PRODUCT-CONCEPT.md#where-the-power-goes).
2. The [project charter](../PROJECT.md#from-design-to-a-finished-unit) connects the physical design, electronics, firmware and applications to the finished mixer. The [requirements](REQUIREMENTS.md) distinguish confirmed goals from proposals.
3. Follow the [internal system diagram](../PROJECT.md#3-architectural-concept) into the [subsystem and interface descriptions](architecture/SYSTEM.md).
4. The [latency budget](architecture/LATENCY-BUDGET.md) breaks down conversion, transport and processing. The [USB calculation](architecture/LATENCY-BUDGET.md#usb-payload-separate-path) covers a different signal path. The [power estimate](research/POWER.md) shows how microphone count affects the supply.
5. Use the [research index](research/README.md) to find the question under investigation, the [decision register](decisions/README.md) to see whether a choice has been made, and the [test plan](validation/TEST-PLAN.md) to see how it will be checked.

## Mechanical fit

**Betty · Samuel Circuit Studio** · [Print both panel stickers](../mechanical/labels/Betty-labels-A4.pdf) or review the [model reference, serial number and rear markings](../mechanical/labels/README.md).

Start with the [3D case and mixer study](../mechanical/README.md). Review [panel part numbers](../mechanical/PACKAGING.md#panel-selections), [board heights and spacing](../mechanical/board-plan.svg) and the [fan position](../mechanical/PACKAGING.md#fan-position-and-tests). Compare the [dimensioned views](architecture/visuals/29-envelope.svg), [socket contact check](architecture/visuals/30-panel-check.svg) and [four print sheets](architecture/visuals/mockup-a4.pdf) before the [physical fit test](validation/TEST-PLAN.md#v11-mixer-fit).

Compare the [current front](../mechanical/front-view.png), [rear](../mechanical/rear-view.png) and [pressed Betty lid](../mechanical/lid-view.png). The 238 mm body grows to 278 mm across the handles. See [AC power and clearance](research/POWER.md) before planning the main PCB.

## Standard mixer and optional kit

The [standard mixer](architecture/PRODUCT-CONCEPT.md) runs with the [motherboard slot empty](architecture/WIRELESS-MONITORING.md#motherboard-reservation). For the engineer’s future accessory, follow [FLEX Monitor](architecture/WIRELESS-MONITORING.md) → [one cue across six mixers](architecture/visuals/28-linked-cue.svg) → [component evidence and budgets](research/WIRELESS-FEASIBILITY.md) → [kit tests](validation/TEST-PLAN.md#flex-monitor-validation) → [release stages](ROADMAP.md#optional-flex-monitor).

## Find a subsystem

The links below open short registers. Follow the identifiers across a row to trace a design question. A reserved decision number identifies an open topic. Test results will appear alongside the corresponding test IDs when measurements exist.

| Subsystem | Requirements | Research | Decisions | Tests |
| --- | --- | --- | --- | --- |
| Microphone inputs and analog gain | [REQ-AUD-001, 002](REQUIREMENTS.md) | [R02](research/README.md) | [ADR-002](decisions/README.md) | [V01](validation/TEST-PLAN.md) |
| [Socket direction](architecture/PRODUCT-CONCEPT.md#assign-a-socket), routing and mixes | [REQ-AUD-003–006](REQUIREMENTS.md) | [R02, R04](research/README.md) | [ADR-001, 002, 003](decisions/README.md) | [V02, 18](validation/TEST-PLAN.md) |
| Conversion, latency and fault isolation | [REQ-LAT-001–003](REQUIREMENTS.md) | [R03, R04, R07](research/README.md) | [ADR-001, 002](decisions/README.md) | [V03, V04](validation/TEST-PLAN.md) |
| USB 3.0 audio, charging and Windows ASIO | [REQ-USB-001–006](REQUIREMENTS.md) | [R05](research/README.md) · [R08](research/POWER.md#usb-charging-budget) | [ADR-004](decisions/ADR-004.md) | [V05, V06](validation/TEST-PLAN.md) · [V22](validation/TEST-PLAN.md#v22-usb-audio-and-charging) |
| Ethernet, Wi-Fi and control | [REQ-NET-001–003](REQUIREMENTS.md) | [R06](research/README.md) | [ADR-005](decisions/README.md) | [V07](validation/TEST-PLAN.md) |
| [Chained mixers and one PC interface](architecture/LINKED-MIXERS.md) | [REQ-LINK-001–003](REQUIREMENTS.md) | [R05, R06, R07, R12](research/README.md) | [ADR-010](decisions/README.md) | [V14, V15](validation/TEST-PLAN.md) |
| [Main playback and wired band mixes](architecture/visuals/17-listening.svg) | [REQ-MON-001, 006, 008](REQUIREMENTS.md) | [R09](research/README.md) | [ADR-006](decisions/README.md) | [V08](validation/TEST-PLAN.md) |
| [Standard motherboard reservation](architecture/WIRELESS-MONITORING.md#motherboard-reservation) | [REQ-MON-007, 008](REQUIREMENTS.md) | [R10, R14](research/README.md) | [ADR-008, 012](decisions/README.md) | [V19](validation/TEST-PLAN.md) |
| [Optional FLEX Monitor TX and RX](architecture/WIRELESS-MONITORING.md) | [REQ-MON-002–005, 007](REQUIREMENTS.md) | [R13, R14](research/README.md) | [ADR-006, 011, 012](decisions/README.md) | [V16, V20, V21](validation/TEST-PLAN.md) |
| Direct USB control surfaces (deferred) | [REQ-CTRL-001](REQUIREMENTS.md) | [R09](research/README.md) | [ADR-006](decisions/README.md) | [V17](validation/TEST-PLAN.md) |
| Power, clocks and circuit boards | [REQ-HW-001–003](REQUIREMENTS.md) | [R07, R08](research/README.md) | [ADR-007](decisions/README.md) | [V09, V10](validation/TEST-PLAN.md) |
| [Compact chassis and rack tray](decisions/ADR-008.md) | [REQ-MECH-001–006](REQUIREMENTS.md) | [R08, R10](research/README.md) | [ADR-008](decisions/README.md) | [V11](validation/TEST-PLAN.md) |
| Assembled mixer and software integration | [REQ-SYS-001](REQUIREMENTS.md) | [R10, R11](research/README.md) | [ADR-008, 009](decisions/README.md) | [V12](validation/TEST-PLAN.md) |
| Editable sources and product releases | [REQ-SRC-001](REQUIREMENTS.md) | [R11](research/README.md) | [ADR-009](decisions/README.md) | [V13](validation/TEST-PLAN.md) |

### Has the mixer achieved 250 µs of latency?

No measurement is available yet. [REQ-LAT-002](REQUIREMENTS.md) targets a delay below 250 µs at 96 kHz from an analog input to a physical output. The [worked example](architecture/LATENCY-BUDGET.md#illustrative-budget-at-96-khz) adds up to 211.67 µs using assumed delays. [R03](research/README.md) calls for checking converter delays in specific operating modes. [V03](validation/TEST-PLAN.md) will measure the complete path under load. Listening on a phone has its own test, V08.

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
│   │   ├── WIRELESS-FEASIBILITY.md    # Optional kit evidence and budgets
│   │   └── [topic folders]/           # Research reports, source indexes, comparisons
│   ├── architecture/
│   │   ├── PRODUCT-CONCEPT.md         # Mixer, receiver and event setup
│   │   ├── WIRELESS-MONITORING.md     # Empty slot and future FLEX Monitor kit
│   │   ├── patch-planner.html         # Offline twelve-socket layout tool
│   │   ├── visuals/                   # Mixer, receiver, rack and print views
│   │   ├── archive/                   # Earlier image versions
│   │   ├── LINKED-MIXERS.md           # Combined control, timing and PC audio
│   │   ├── SYSTEM.md                  # Current proposed block architecture
│   │   └── LATENCY-BUDGET.md          # Quantitative latency design and measurement model
│   ├── decisions/
│   │   ├── README.md                  # Decision register
│   │   ├── ADR-008.md                 # Compact case and 2U tray study
│   │   └── ADR-TEMPLATE.md            # Architecture decision template
│   ├── validation/
│   │   └── TEST-PLAN.md               # Requirement-linked verification plan
│   └── progress/
│       ├── STATUS.md                  # Current state and next action
│       ├── S007-REPORT.md             # Earlier split-panel concept review
│       ├── SESSION-LOG.md             # Chronological start/stop history
│       └── SESSION-TEMPLATE.md        # New session template
├── hardware/                         # Future KiCad modules and BOMs
├── fpga/                             # Future RTL, simulation and constraints
├── firmware/                         # Future USB/MCU firmware
├── software/                         # Future Linux services and control interface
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
