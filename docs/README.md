# Documentation guide

The documentation is organized by purpose rather than by conversation. There is one canonical location for each type of information. New work should update the relevant technical document, then append a short session record.

```text
Digital-Audio-Mixer/
├── PROJECT.md                         # Product vision and scope
├── docs/
│   ├── README.md                      # This guide
│   ├── REQUIREMENTS.md                # Product requirements and measurable targets
│   ├── ROADMAP.md                     # Phases, gates and dependencies
│   ├── research/
│   │   ├── README.md                  # Research backlog and evidence rules
│   │   └── [topic folders]/           # Research reports, source indexes, comparisons
│   ├── architecture/
│   │   ├── SYSTEM.md                  # Current proposed block architecture
│   │   └── LATENCY-BUDGET.md          # Quantitative latency design and measurement model
│   ├── decisions/
│   │   ├── README.md                  # Decision register
│   │   └── ADR-TEMPLATE.md            # Architecture decision template
│   ├── validation/
│   │   └── TEST-PLAN.md               # Requirement-linked verification plan
│   └── progress/
│       ├── STATUS.md                  # Current state and next action
│       ├── SESSION-LOG.md             # Chronological start/stop history
│       └── SESSION-TEMPLATE.md        # New session template
├── hardware/                         # Future KiCad modules and BOMs
├── fpga/                             # Future RTL, simulation and constraints
├── firmware/                         # Future USB/MCU firmware
├── software/                         # Future Linux services and control interface
├── mechanical/                       # Future enclosure / CAD
└── manufacturing/                   # Future fabrication/release packages
```

The starter pack creates only the documents shown with filenames. Future implementation folders should be created when needed. Do not overwrite an existing README or reorganize existing files without reviewing them.

## Document lifecycle

- **Requirements:** define externally observable behavior and acceptance conditions. Assign stable `REQ-*` IDs. Do not turn an unapproved idea into a requirement.
- **Research:** keep evidence, alternatives, calculations, assumptions, datasheet revision/page/table references and unresolved questions. Use one report per topic with a source index. Only download material where permitted; avoid committing large copyrighted data sheets or restricted materials.
- **Architecture:** describe how the current solution fits together, linking to requirements, research and decision records. Record versions and interface contracts. Do not silently change approved architecture.
- **Decisions:** record each consequential choice in a numbered ADR, including rejected alternatives, rationale and consequences. Supersede rather than erase past decisions.
- **Implementation:** keep design artifacts and module-specific README files next to the source. Do not store source code in status notes.
- **Validation:** define tests before claiming success. Record test setup, firmware/RTL/PCB revision, conditions, raw results, pass/fail and limitations.
- **Progress:** STATUS is the current snapshot; SESSION-LOG is append-only history. Git commits record exact file changes. Use links and commit hashes when available; never invent hashes.

## Status terms

`CONFIRMED` = explicitly requested or approved product direction; `PROPOSED` = not yet approved; `OPEN` = question unresolved; `IN PROGRESS` = work actually underway; `BLOCKED` = named dependency prevents further progress; `VERIFIED` = supported by cited evidence or completed test as appropriate; `DONE` = acceptance criteria met with linked evidence; `SUPERSEDED` = replaced by a named decision. A part being discussed is not a selected part. A plan being written is not a completed implementation.

## Work session protocol

At the start: read PROJECT, this guide, STATUS and relevant requirements/ADRs. Inspect git status and existing files. State the session objective, starting point and expected outputs. At the end: update the technical records and evidence, update STATUS, append a SESSION-LOG entry with exact changes and next step, and record tests (including unrun tests). Preserve user edits and avoid committing secrets or unpublished documents. Commit only according to the owner's workflow and permissions.

A new conversation should begin with STATUS.md rather than replaying the entire history. The session log is the audit trail; the technical documents are the durable knowledge base.
