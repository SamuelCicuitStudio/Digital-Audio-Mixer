# Unified audio engine

[Project index](../README.md) · [Decision](../../docs/decisions/ADR-003.md) · [Evidence](FPGA-VALIDATION-REPORT.md)

**Confirmed partition.** Each BTY-12 uses one AMD/Xilinx XC7A200T-2FBG484I. It owns the real-time sample path, DSP, routing, clock coordination, intermodule timing, network audio and fault containment. Keep it running on the last validated configuration during a Linux or host outage. The [current input path](MONO-INPUTS.md) uses twelve independent mono strips. Earlier [Phase 2 measurements](PHASE-2-RESULTS.md) cover a separate linked-pair prototype. See the [validation history](FPGA-VALIDATION-REPORT.md) for current integration coverage. The following blocks define the system to be developed.

```mermaid
flowchart LR
  A["ADC lanes"] --> RX["Input framing"]
  RX --> F["Tagged sample banks"]
  L["LINK A and B"] <--> B["BETTY-Link forwarding"]
  B <--> F
  N["NETWORK PHY"] <--> E["MAC and classification"]
  E <-->|Timestamped audio| F
  E <-->|Management queue| CPU["Linux and Wi-Fi"]
  CPU -->|Validated shadow tables| C["Commit on sample boundary"]
  C --> D["Scheduled DSP and mixer"]
  F <--> D
  D --> M["Meters and faults"]
  M --> CPU
  D --> TX["DAC framing"]
  TX --> O["FLEX sends and fixed Main L/R"]
  O --> H["Main to PHONES with LEVEL"]
  U["USB-C"] <--> MCU["External HS UAC2 controller"]
  MCU <-->|Local serial PCM| F
  T["Clock recovery and sample epoch"] --> B
  T --> D
  T --> F
```

## Functional contracts

| ID | Domain | Required behaviour and proof |
| --- | --- | --- |
| F01 | Acquisition and output | Frame 24-bit signed samples into 32-bit slots. Check every channel ID, sign, boundary and inactive slot across all 4,096 FLEX masks. Two fixed Main outputs remain separate. |
| F02 | [DSP](DSP-ENGINE.md) | Process every admitted job by deadline. Compare each precision boundary against an integer oracle and measure residual error against float. |
| F03 | [Routing](AUDIO-FABRIC.md) | Commit a complete acyclic configuration at one sample ID. Reconcile mute, bypass and validity. Detect overbooking before acceptance. |
| F04 | [Timing](CLOCK-ARCHITECTURE.md) | Maintain one epoch and sample timeline per group, handle missing references and realign safely. No stalled client may block the sample tick. |
| F05 | [BETTY-Link](BETTY-LINK-PROTOCOL.md) | Receive, validate, insert and forward in both directions. Keep remote track identity after a break. Qualify two to six boxes including an interior master. |
| F06 | [Network](FPGA-INTERFACES.md) | Schedule Ethernet PCM independently from Linux. Bound management latency and queue occupancy under simultaneous traffic. |
| F07 | USB and supervision | Exchange local PCM and clock feedback with an external controller. Permit local USB audio on a standalone unit or the [PC gateway](INTEGRATION-INTERFACE.md#pc-connection-handoff). Isolate service, charge and supervisor faults. |
| F08 | Diagnostics and control | Count deadline misses, clips, invalid samples, CRC faults, FIFO extremes, link transitions and last applied generation. Timestamp coherent meter snapshots. Retain audio during management reset. |
| F09 | [Memory](MEMORY-ARCHITECTURE.md) | Keep critical state on chip. A stalled effects memory must never delay a fast route. Test each fault policy and report high-water marks. |

Linux owns browser sessions, authentication, Wi-Fi, ordinary network configuration, device inventory, presets, scenes, profiles, update management and FPGA image/parameter management. Loading a new image is a muted maintenance operation. A validated state must be able to run independently after startup. USB protocol and the PHY stay outside the FPGA. A supervisory MCU may also manage analog gain, switches, phantom power, rail and thermal faults. Whether it can safely share USB service is open. Status belongs in the app. The baseline has no panel display or LED bank.

## Proposed execution contract

At tick N, latch synchronized ingress with epoch, stream ID and validity. Use an immutable schedule and coefficients for that frame. Process independent lanes concurrently, then run dependent stages after their producer has committed. Transfer completed results to an egress bank at a declared offset from N. The fast path currently budgets two sample periods of FPGA processing. Never change the offset to absorb a late operation. Mute affected destinations, latch the missed deadline and continue unrelated jobs.

A per-profile admission test must cover arithmetic cycles, read/write ports, routing, delay storage, timestamps, pipeline flush, arbitration, CDC phase and simultaneous old/new state during transitions. Start with a compiled static schedule. A future microprogram must have bounded duration, no data-dependent loops and an independently checked maximum resource demand. See [budget](FPGA-RESOURCE-BUDGET.md) and [phase gates](FPGA-DEVELOPMENT-ROADMAP.md).
