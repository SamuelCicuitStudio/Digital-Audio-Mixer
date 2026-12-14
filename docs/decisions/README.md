# Architecture decision register

[ADR-008](ADR-008.md) sets the working chassis and panel coordinates for the first fit model. Production approval remains open. [ADR-004](ADR-004.md) proposes the shared USB audio and charging port. [ADR-010](ADR-010.md) specifies the network and link boundaries.

| ADR | Topic | Status | Evidence dependency |
|---|---|---|---|
| ADR-001 | Local real-time audio partition and failure isolation | PROPOSED | R04, R07, latency budget |
| ADR-002 | Assignable socket isolation, sample rates, converters, filters and TDM/I2S topology | OPEN | R02, R03, R07 |
| ADR-003 | FPGA family, numeric precision and resource scheduling | OPEN | R04, full workload |
| [ADR-004](ADR-004.md) | Local USB 2.0 HS audio, service and proposed PD charging | REVISED | R05, R08, V05/V06 and V22 |
| ADR-005 | Linux, offline browser and control-only Wi-Fi | OPEN | R06, R09, V07 |
| ADR-006 | Fixed Main L/R, wired PHONES and band AUX | CONFIRMED SCOPE | R09 and V08. Direct USB control surfaces remain deferred. |
| ADR-007 | Power distribution, clock and reset topology | OPEN | R07, [R08](../research/POWER.md), V09 |
| [ADR-008](ADR-008.md) | Compact chassis, fixed Main pair, single antenna and panel coordinates | PROPOSED FIT | R02, R08, R10, V11 and V18 |
| ADR-009 | Reproducible complete product release | OPEN | R10, R11 and V10 |
| [ADR-010](ADR-010.md) | Shared Gigabit NETWORK, BETTY Virtual Soundcard and deterministic LINK A/B | CONFIRMED SCOPE | R06, R07, R12 and V23. Internal transport choices remain open. |

Use the [template](ADR-TEMPLATE.md) for new decisions. Keep the rationale, dated approval and evidence together. Retired identifiers remain unused.
