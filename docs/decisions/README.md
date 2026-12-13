# Architecture decision register

No detailed component or architecture choice is approved at this baseline. Product requirements are recorded separately. The following ADRs are reserved research topics, not completed ADRs.

| Planned ADR | Topic | Status | Evidence dependency |
|---|---|---|---|
| ADR-001 | Local real-time audio partition and failure isolation | PROPOSED | R04, R07, latency budget |
| ADR-002 | Sample rates, converters, filter modes, TDM/I2S topology | OPEN | R02, R03, R07 |
| ADR-003 | FPGA family, numeric precision and resource scheduling | OPEN | R04, full workload |
| ADR-004 | SuperSpeed USB device architecture and ASIO driver | OPEN | R05, driver/licensing/endpoint feasibility |
| ADR-005 | Application CPU, network control, Wi-Fi AP and antenna system | OPEN | R06, R10, coverage and mechanical clearance in both installations |
| ADR-006 | Monitor routing, controller feedback and isolation | OPEN | R09 |
| ADR-007 | Supply arrangement and rating, power distribution, clock/reset topology and module interconnect | OPEN | R07, [R08 load budget](../research/POWER.md), input loss and recovery criteria |
| ADR-008 | Lightweight enclosure, rack attachment, panel layout, board mounting and fabrication method | OPEN | R08, R10, carry weight, [panel mock-up in both setups](../architecture/PRODUCT-CONCEPT.md#one-box-in-two-setups), physical I/O requirements |
| ADR-009 | Compatible product revisions, assembly and reproducible release process | OPEN | R10, R11, integrated prototype results |
| ADR-010 | Dedicated expansion links, distributed processing, synchronization, combined USB and Ethernet PC audio paths, failure behavior | OPEN | R05, R06, R07, [R12](../architecture/LINKED-MIXERS.md), two-unit prototype |
| ADR-011 | Receiver face, clip, range controls and feedback for the app-selected cue | OPEN | [R13](../research/README.md), both mock-ups and [V16](../validation/TEST-PLAN.md) |

When a decision is proposed, create a file from ADR-TEMPLATE.md. When approved, record approver/date and rationale; if replaced, point to the superseding ADR. Never retroactively claim that a candidate was approved.
