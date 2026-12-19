# SPDX-License-Identifier: MIT
"""Chapter order, curated reading paths and interactive entry points."""

# Each section is an ordered list of project-relative paths. A glob picks up
# new files in an existing family. The generator rejects overlapping sections.
APPS = {
    "hardware/studio/index.html": (
        "BETTY schematics",
        "Follow a signal through six C1 boards and their physical cable contacts.",
        "chip",
    ),
    "control-ui/index.html": (
        "Mixer console",
        "Set up channels, EQ and monitor sends.",
        "sliders",
    ),
    "mechanical/board-fit.html": (
        "Board fit in 3D",
        "Explore the six-board C1 layout, cable paths and fixing points.",
        "cube",
    ),
    "fpga/board-ui/html/index.html": (
        "FPGA explorer",
        "Follow logical ports and signal groups.",
        "chip",
    ),
    "mechanical/mixer-3d.html": (
        "S020 enclosure and artwork",
        "Compare the earlier panels and shell finish with the C1 layout.",
        "cube",
    ),
    "docs/architecture/patch-planner.html": (
        "Patch planner",
        "Allocate FLEX sockets and outputs.",
        "patch",
    ),
    "docs/architecture/channel-eq.html": (
        "Channel EQ",
        "Explore the response of a filter bank.",
        "wave",
    ),
    "docs/architecture/bandwidth.html": (
        "Bandwidth calculator",
        "Compare channel counts and sample rates.",
        "chart",
    ),
}

TITLES = {
    "README.md": "Project overview",
    "PROJECT.md": "Project charter",
    "docs/README.md": "Reading guide",
    "docs/architecture/PRODUCT-CONCEPT.md": "The mixer and its connections",
    "docs/architecture/SYSTEM.md": "System architecture",
    "docs/progress/FPGA-NEXT.md": "FPGA build status and next steps",
    "docs/architecture/BOARD-HANDOFF.md": "Start the BETTY board schematics",
    "fpga/contracts/physical-pins.csv": "Physical FPGA pin proposal A",
    "fpga/contracts/controller-pins.csv": "Controller and peripheral pins",
    "electronics/boards.csv": "Ten board envelopes and axes",
    "electronics/interfaces.csv": "Carrier signal positions",
    "docs/architecture/CONTROL-PLAN.md": "Mixer controls and hardware responsibilities",
    "fpga/constraints/vivado/prototype.csv": "Prototype pin assignments",
    "fpga/constraints/vivado/reservations.csv": "Reserved pins and expansion",
    "docs/architecture/LINKED-MIXERS.md": "Linking multiple mixers",
    "docs/architecture/visuals/README.md": "Drawing index",
    "docs/architecture/visuals/mockup-a4.pdf": "Chassis mockup · A4",
    "docs/architecture/visuals/panel-centres.csv": "Panel centres",
    "docs/decisions/ADR-TEMPLATE.md": "Decision template",
    "docs/progress/SESSION-TEMPLATE.md": "Session template",
    "control-ui/README.md": "Operating the mixer",
    "control-ui/FEATURES.md": "Console feature review",
    "mechanical/BOARD-FIT.md": "Six-board layout and assembly order",
    "mechanical/board-fit.step": "C1 mechanical assembly",
    "mechanical/board-sizes.csv": "Board dimensions and local frames",
    "mechanical/board-connectors.csv": "Connector positions and orientation",
    "mechanical/board-cables.csv": "Cable paths and guide lengths",
    "mechanical/board-mounts.csv": "Fixing positions and trial diameters",
    "mechanical/board-gaps.csv": "Nominal gaps in the portable model",
    "mechanical/board-seats.csv": "Panel contacts in the portable model",
    "mechanical/README.md": "Enclosure and connector fit",
    "mechanical/PACKAGING.md": "PCB limits, parts and cooling",
    "mechanical/labels/README.md": "Artwork and panel labels",
    "mechanical/labels/Betty-labels-A4.pdf": "Front and rear labels · A4",
    "mechanical/part-bounds.csv": "Component dimensions",
    "mechanical/mixer-fit.step": "S020 reference assembly",
    "mechanical/ucs-case-study.step": "Enclosure study",
    "mechanical/panel-study.dxf": "Panel study",
    "fpga/docs/FPGA-ARCHITECTURE-REVIEW.md": "Review before changing RTL",
    "fpga/docs/FPGA-CLOCK-MEMORY-REVIEW.md": "Clock and memory budgets",
    "fpga/docs/FPGA-BOUNDARY-REVIEW.md": "Audio and control contracts",
    "fpga/docs/FPGA-INTERCONNECT.md": "System wiring and signals",
    "fpga/docs/FPGA-INTERFACES.md": "Audio and computer interfaces",
    "fpga/docs/INTEGRATION-INTERFACE.md": "Control and register map",
    "fpga/contracts/board-signals.csv": "Board signal inventory",
    "fpga/contracts/betty-system-v0.1.json": "System interface contract",
    "fpga/board-ui/README.md": "Board explorer guide",
    "fpga/docs/FEATURES.md": "Input controls",
    "fpga/docs/MONO-INPUTS.md": "Mono strips and eight-band EQ",
    "fpga/docs/FPGA-VALIDATION-REPORT.md": "FPGA validation report",
    "fpga/docs/FPGA-ENGINEERING-AUDIT.md": "Engineering audit",
    "fpga/docs/FPGA-CONCERNS-TRACKER.md": "Concerns tracker",
    "fpga/docs/FPGA-DEVELOPMENT-ROADMAP.md": "FPGA roadmap and exit tests",
    "fpga/projects/vivado/README.md": "Vivado build and checkpoints",
    "fpga/reports/audio_quality/BETTY-routing.wav": "Routing demonstration",
    "fpga/reports/audio_quality/digital-ab.wav": "Digital A/B comparison",
    "tools/handbook/README.md": "Maintaining this handbook",
    "LICENSE": "Project licensing",
}

# Each view is anchored to a heading in the original engineering guide.
SIGNAL_PATHS = {
    "System overview": [
        "One BETTY on stage",
        "Three ways to connect",
        "Who controls the mixer",
        "The real-time audio path",
        "How hosts reach the sample banks",
        "Controllers and audio interfaces",
    ],
    "Stage audio": [
        "The analog signal chain",
        "FLEX in input mode",
        "FLEX in output mode",
        "Main and headphones",
        "Six independent stage mixes",
        "Live processing and AUX taps",
    ],
    "FPGA & DSP": [
        "Clock ownership today",
        "Local mix and dry capture",
        "Eight EQ bands on one input",
        "Dynamics and channel sends",
        "Source loading at each tick",
        "Publishing an output frame",
        "Admitting a routing job",
        "From sums to destinations",
        "Channel filters and dynamics",
        "Faders and output processing",
        "Arithmetic test pipeline",
    ],
    "PC audio": [
        "Recording before EQ",
        "Recording a six-piece band",
        "Direct monitor path",
        "Round trip through a plug-in",
        "USB audio from connector to FPGA",
        "Front NETWORK to FPGA",
        "From Ethernet bytes to copper",
        "RGMII transmit and receive",
        "Receiving NETWORK traffic",
        "NETWORK playback during a handoff",
        "Transmitting NETWORK traffic",
        "Staged computer capture",
    ],
    "Linked mixers": [
        "The PC on BETTY 02",
        "Rear LINK A and LINK B",
        "LINK and the sample clock",
        "Acquiring a common clock",
        "When the reference disappears",
        "Selecting the NETWORK capture",
        "Group and host sources",
        "Routing computer playback",
        "One Main pair with a fixed PA owner",
        "Checking a live preset change",
        "Two mixers feeding each other",
        "Confirming a group change",
        "From a LINK change to the Ethernet transmitter",
        "Separating routing decisions from audio transfers",
    ],
    "Control & power": [
        "Wi-Fi to FPGA controls",
        "Applying a control change",
        "Supervisor commands and status",
        "Restoring the operator's patch",
        "Supervision and inhibit",
        "FLEX switching and phantom power",
        "Headphone level control",
        "USB data and service",
        "USB clock distribution",
        "Charging and policy",
        "USB-C power negotiation",
    ],
}


# Group successive measurements of a subsystem together across revisions.
def audit_files(*stems):
    return [f"fpga/reports/audit/{stem}*" for stem in stems]


CHAPTERS = [
    (
        "project",
        "Product & planning",
        "book",
        "Start with the mixer, its design goals and the current roadmap.",
        {
            "Start here": [
                "README.md",
                "docs/architecture/BOARD-HANDOFF.md",
                "docs/progress/FPGA-NEXT.md",
                "PROJECT.md",
                "docs/README.md",
                "docs/architecture/PRODUCT-CONCEPT.md",
            ],
            "Scope and progress": [
                "docs/REQUIREMENTS.md",
                "docs/progress/STATUS.md",
                "docs/ROADMAP.md",
                "docs/validation/TEST-PLAN.md",
            ],
        },
    ),
    (
        "operate",
        "Mixer & monitoring",
        "sliders",
        "Plan a show, assign sockets, set monitor levels and record the inputs.",
        {
            "Hands-on tools": [
                "control-ui/index.html",
                "docs/architecture/patch-planner.html",
                "docs/architecture/channel-eq.html",
            ],
            "Controls and scenes": [
                "control-ui/README.md",
                "control-ui/FEATURES.md",
                "fpga/docs/FEATURES.md",
            ],
            "Live sound and recording": [
                "docs/architecture/LATENCY-BUDGET.md",
                "fpga/docs/HEAR-THE-MIXER.md",
                "fpga/reports/audio_quality/*.wav",
            ],
            "Console development": [
                "control-ui/tools/README.md",
                "control-ui/html/README.md",
            ],
        },
    ),
    (
        "mechanical",
        "Mechanical design",
        "cube",
        "Inspect enclosure fit, connector placement, panel drawings and print files.",
        {
            "C1 layout and retention": [
                "mechanical/board-fit.html",
                "mechanical/BOARD-FIT.md",
                "mechanical/board-sizes.csv",
                "mechanical/board-connectors.csv",
                "mechanical/board-mounts.csv",
                "mechanical/board-cables.csv",
                "mechanical/board-gaps.csv",
                "mechanical/board-seats.csv",
            ],
            "S020 enclosure reference": [
                "mechanical/mixer-3d.html",
                "mechanical/README.md",
                "mechanical/PACKAGING.md",
                "mechanical/part-bounds.csv",
                "electronics/boards.csv",
                "electronics/interfaces.csv",
                "mechanical/board-plan.svg",
            ],
            "Drawing and label guides": [
                "docs/architecture/visuals/README.md",
                "mechanical/labels/README.md",
                "docs/architecture/visuals/panel-centres.csv",
            ],
            "Fabrication studies": [
                "mechanical/*.step",
                "mechanical/*.dxf",
                "mechanical/labels/*.pdf",
                "docs/architecture/visuals/*.pdf",
            ],
            "Views": [
                "mechanical/*-view.png",
                "mechanical/labels/front.svg",
                "mechanical/labels/rear.svg",
                "docs/architecture/visuals/*.svg",
            ],
        },
    ),
    (
        "hardware",
        "Hardware & wiring",
        "plug",
        "Trace a cable to a functional block, then inspect signals and ownership.",
        {
            "C1 board schematics": [
                "hardware/README.md",
                "hardware/studio/index.html",
                "hardware/studio/harness.csv",
                "hardware/REVIEW.md",
            ],
            "System map": [
                "docs/architecture/SYSTEM.md",
                "docs/architecture/CONTROL-PLAN.md",
                "fpga/docs/FPGA-INTERCONNECT.md",
                "fpga/docs/HARDWARE-REQUIREMENTS.md",
                "docs/research/POWER.md",
            ],
            "Audio and network": [
                "fpga/docs/FPGA-INTERFACES.md",
                "docs/architecture/LINKED-MIXERS.md",
                "docs/architecture/bandwidth.html",
                "fpga/docs/BETTY-LINK-PROTOCOL.md",
            ],
            "Board interfaces": [
                "fpga/board-ui/html/index.html",
                "fpga/board-ui/README.md",
                "fpga/docs/INTEGRATION-INTERFACE.md",
                "fpga/contracts/README.md",
                "fpga/contracts/*.csv",
                "fpga/contracts/*.json",
            ],
        },
    ),
    (
        "engine",
        "FPGA & audio DSP",
        "chip",
        "Follow samples through the programmable logic, from clocks to the mix bus.",
        {
            "Architecture": [
                "fpga/README.md",
                "fpga/docs/FPGA-ARCHITECTURE.md",
                "fpga/docs/CLOCK-ARCHITECTURE.md",
                "fpga/docs/MEMORY-ARCHITECTURE.md",
                "fpga/docs/FPGA-RESOURCE-BUDGET.md",
            ],
            "Signal processing": [
                "fpga/docs/MONO-INPUTS.md",
                "fpga/docs/DSP-ENGINE.md",
                "fpga/docs/AUDIO-FABRIC.md",
                "fpga/docs/FIXED-POINT-STRATEGY.md",
                "fpga/docs/EQ-SCHEDULE-STUDY.md",
            ],
            "Separate experiments": [
                "fpga/experiments/*/README.md",
                "fpga/docs/ASIC-MIGRATION-STRATEGY.md",
            ],
            "RTL reference": ["fpga/rtl/**/README.md"],
            "Build and simulation": [
                "fpga/simulation/*/README.md",
                "fpga/projects/vivado/README.md",
                "fpga/constraints/vivado/README.md",
                "fpga/constraints/vivado/*.csv",
            ],
        },
    ),
    (
        "validation",
        "Verification & audit",
        "check",
        "Separate measured results, open concerns and the evidence needed for hardware.",
        {
            "Architecture review": [
                "fpga/docs/FPGA-ARCHITECTURE-REVIEW.md",
                "fpga/docs/FPGA-CLOCK-MEMORY-REVIEW.md",
                "fpga/docs/FPGA-BOUNDARY-REVIEW.md",
            ],
            "Current review": [
                "fpga/docs/FPGA-VALIDATION-REPORT.md",
                "fpga/docs/FPGA-CONCERNS-TRACKER.md",
                "fpga/docs/FPGA-ENGINEERING-AUDIT.md",
                "fpga/docs/FPGA-DEVELOPMENT-ROADMAP.md",
            ],
            "Methods": [
                "fpga/docs/FPGA-TEST-PLAN.md",
                "fpga/audit/README.md",
                "fpga/reports/*/README.md",
            ],
            "Phase results": ["fpga/docs/PHASE-*-RESULTS.md"],
        },
    ),
    (
        "records",
        "Decisions & history",
        "history",
        "Read the rationale behind the design and trace changes by session.",
        {
            "Design decisions": [
                "docs/decisions/README.md",
                "docs/decisions/ADR-0*.md",
            ],
            "Research and project history": [
                "docs/research/README.md",
                "docs/progress/SESSION-LOG.md",
                "docs/progress/S007-REPORT.md",
            ],
            "Authoring": [
                "tools/handbook/README.md",
                "docs/decisions/ADR-TEMPLATE.md",
                "docs/progress/SESSION-TEMPLATE.md",
            ],
            "Licensing and dependencies": [
                "LICENSE",
                "LICENSES/*.txt",
                "third_party/README.md",
            ],
        },
    ),
    (
        "data",
        "Evidence library",
        "database",
        "Inspect individual reports and compare revisions with their recorded inputs.",
        {
            "Implementation": ["fpga/reports/implementation/*.json"],
            "Audio quality": ["fpga/reports/audio_quality/*.json"],
            "Baseline and timing": audit_files(
                "baseline-", "legacy-timing", "latency", "route-endpoints", "timing-T", "vivado-"
            ),
            "Board and clocks": audit_files(
                "board", "port-map", "clocks", "fifo-proof", "mig-catalog", "restart"
            ),
            "Channels and mix buses": audit_files(
                "eq-",
                "flex-",
                "line-dsp",
                "main-",
                "pa-system-",
                "meters",
                "round-sat",
                "spectrum-tap",
            ),
            "PC and transport": audit_files(
                "capture-",
                "daw-sends",
                "host-model",
                "live-recording",
                "local-duplex",
                "network",
                "receiver",
                "transport",
                "usb",
            ),
            "Linked mixers and scenes": audit_files(
                "full-line", "group-main", "map-limit-", "roster", "scene-", "standalone"
            ),
            "Monitoring and fault tests": audit_files(
                "diagnostic", "flight", "idle-scan", "soak"
            ),
            "Synthesis and resource use": audit_files(
                "guarded-structure", "map-T", "structure-", "synthesis-", "xst-"
            ),
            "Regression and review": audit_files(
                "changes-",
                "dashboard",
                "history",
                "portability",
                "quality",
                "regression-",
                "repairs",
            ),
        },
    ),
]
