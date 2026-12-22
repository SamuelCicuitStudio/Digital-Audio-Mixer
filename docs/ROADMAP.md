# Development roadmap

[Handbook](README.md) · [Requirements](REQUIREMENTS.md) · [Status](progress/STATUS.md) · [Tests](validation/TEST-PLAN.md)

## Current priority

Close the [digital acceptance gates](../fpga/docs/FPGA-DEVELOPMENT-ROADMAP.md#hardware-selection-gate) before final part selection. Start with control of FLEX directions and feedback, integrated timing and physical interface contracts. The [review index](../fpga/docs/FPGA-ENGINEERING-AUDIT.md#review-index) links the design, evidence and limits for each topic. Use the [Phase 9 package study](../fpga/docs/PHASE-9-RESULTS.md) to screen candidates.

## First milestone

Keep the following product walkthrough as a reference for the FPGA workload.

Walk through a live event using the [example show](architecture/PRODUCT-CONCEPT.md#example-patch-list), [patch planner](architecture/patch-planner.html), [bandwidth planner](architecture/bandwidth.html) and [rack model](architecture/visuals/16-stack.svg). Check access with twelve occupied FLEX sockets, both fixed Main leads, headphones, one antenna and the computer attached. Agree on the simultaneous mix and recording workload.

## From requirements to prototypes

| Phase | Completion evidence | State |
| --- | --- | --- |
| 01 · Concept | Confirm port roles, rate, monitoring and operating modes. Resolve physical fit questions. | In progress |
| 02 · Architecture | Prove the unified FPGA engine, then extract requirements for USB, NETWORK, BETTY-Link, clocks, conversion and power. | In progress |
| 03 · Independent prototypes | One protected FLEX channel, one measured FPGA route, a local USB loop and a network audio loop under control load. | Open |
| 04 · Two units | One controller view and one network soundcard. Verify both master locations, USB isolation, timing, link failure and recovery. | Open |
| 05 · Integrated unit | Full 12-socket board, fixed Main L/R, PHONES, Wi-Fi control, NETWORK, service, mechanical fit and safe power review. | Open |
| 06 · Group validation | Test three and six boxes, end and interior masters, custom profiles, driver installation, dense rack cooling and sustained mixed traffic. | Open |
| 07 · Product release | Reproducible editable sources, measured limits, build provenance, assembly and service guidance. | Open |

## Priority feasibility tasks

| Work | Question to resolve | Evidence |
| --- | --- | --- |
| T01 | Can each socket switch roles safely with the planned cable types? | R02, V01 and V18 |
| T02 | Which converters and filters fit the 250 µs target at 96 kHz? | R03, V03 |
| T03 | Can the selected XC7A200T meet deadlines at each supported rate and load? | [R04](../fpga/docs/FPGA-RESOURCE-BUDGET.md), V02–04, V24 |
| T04 | Which HS controller sustains UAC2 in both directions and supports service? | [ADR-004](decisions/ADR-004.md), V05/V06 |
| T05 | How do clocks cross between local DSP, USB, NETWORK and LINK? | R07, V15 |
| T06 | Can NETWORK carry audio, discovery and management together under load? | [ADR-010](decisions/ADR-010.md), V23 |
| T07 | What supply and thermal margins remain with PD and phantom power? | [R08](research/POWER.md), V09 and V22 |
| T08 | Can a sound engineer patch and operate everything on a table or in a rack? | [Fit study](../mechanical/docs/PACKAGING.md), V11 |
| T09 | Does offline browser control recover cleanly with no wireless audio? | R09, V07/V08 |
| T10 | Can a master anywhere in the line present one stable BETTY Virtual Soundcard? | [Group study](architecture/LINKED-MIXERS.md), V14/V15/V23 |

Record decisions and evidence in the handbook. A calculated data rate or valid STEP file does not close a hardware milestone.
