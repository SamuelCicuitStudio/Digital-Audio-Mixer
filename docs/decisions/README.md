# Architecture decision register

[ADR-008](ADR-008.md) sets the working chassis and panel coordinates for the first fit model. Production approval remains open. [ADR-004](ADR-004.md) proposes the shared USB audio and charging port. Other identifiers reserve topics for review.

| ADR | Topic | Status | Evidence dependency |
|---|---|---|---|
| ADR-001 | Local real-time audio partition and failure isolation | PROPOSED | R04, R07, latency budget |
| ADR-002 | Assignable socket isolation, sample rates, converters, filters and TDM/I2S topology | OPEN | R02, R03, R07 |
| ADR-003 | FPGA family, numeric precision and resource scheduling | OPEN | R04, full workload |
| [ADR-004](ADR-004.md) | USB 3.0 audio, PD charging and Windows ASIO | PROPOSED | R05, R08, V05, V06, V22. Verify endpoints, driver rights, power roles and load margin. |
| ADR-005 | Application CPU, network control, Wi-Fi AP, optional antenna reservation and radio coexistence | OPEN | R06, R10, coverage and mechanical clearance in both installations |
| ADR-006 | Isolation between the optional engineer cue, wired band AUX mixes and Main L/R. Direct USB control surfaces deferred | OPEN | R09 |
| ADR-007 | Supply arrangement and rating, power distribution, clock/reset topology and module interconnect | OPEN | R07, [R08 load budget](../research/POWER.md), input loss and recovery criteria |
| ADR-008 | [Compact Takachi UCS layout with twelve assignable sockets and separate mains](ADR-008.md) | PROPOSED | R02, R08, R10, R13, V11 and V18. Physical fit and owner review pending. |
| ADR-009 | Compatible product revisions, assembly and reproducible release process | OPEN | R10, R11, integrated prototype results |
| ADR-010 | Dedicated expansion links, distributed processing, synchronization, combined USB and Ethernet PC audio paths, failure behavior | OPEN | R05, R06, R07, [R12](../architecture/LINKED-MIXERS.md), two-unit prototype |
| ADR-011 | Optional FLEX Monitor RX face, clip, pairing, range controls and cue feedback | OPEN | [R13](../research/README.md), both mock-ups and [V16](../validation/TEST-PLAN.md) |
| ADR-012 | [Empty motherboard slot](../architecture/WIRELESS-MONITORING.md#motherboard-reservation), connector choice, power allowance, RF isolation and future kit feasibility | OPEN | [R14](../research/WIRELESS-FEASIBILITY.md), [V19–V21](../validation/TEST-PLAN.md#v19-standard-mixer-with-empty-slot) |

When a decision is proposed, create a file from ADR-TEMPLATE.md. When approved, record approver/date and rationale; if replaced, point to the superseding ADR. Never retroactively claim that a candidate was approved.
