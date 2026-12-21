# Unified audio engine

[Project index](../README.md) / [Review before changing RTL](FPGA-ARCHITECTURE-REVIEW.md) · [Decision](../../docs/decisions/ADR-003.md) · [Evidence](FPGA-VALIDATION-REPORT.md)

**Confirmed partition.** Each BTY-12 uses one AMD/Xilinx XC7A200T-2FBG484I. It owns the real-time sample path, DSP, routing, clock coordination, intermodule timing, network audio and fault containment. Keep it running on the last validated configuration during a controller or host outage. The [current input path](MONO-INPUTS.md) uses twelve independent mono strips. Earlier [Phase 2 measurements](PHASE-2-RESULTS.md) cover a separate linked-pair prototype. See the [validation history](FPGA-VALIDATION-REPORT.md) for current integration coverage. The diagrams show the intended partition. See [the current FPGA connections](FPGA-INTERCONNECT.md) for the missing physical adapters. [The integrated hierarchy](../reports/audit/structure-T.json) and [capability index](FPGA-VALIDATION-REPORT.md#engineering-dashboard) identify the tested subset.

## The real-time audio path

**FPGA partition** · The converter lanes and serial interface carry the samples. Only Main L/R feeds the local headphone amplifier.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["ADC lanes<br/>Input framing"] --> B["Tagged sample banks"]
    B <--> C["Scheduled DSP and mixer"]
    C --> D["DAC framing"]
    D --> E["FLEX sends"]
    D --> F["Fixed Main L/R<br/>PHONES with LEVEL"]
```

## LINK and the sample clock

**FPGA partition** · Clock recovery and sample numbering coordinate the forwarding engine, the sample banks and the mixer.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["LINK A and B"] <--> B["BETTY-Link forwarding"]
    B <--> C["Tagged sample banks"]
    C <--> D["Scheduled DSP and mixer"]
```

## How hosts reach the sample banks

**FPGA partition** · The Ethernet adapter still needs implementation. The USB controller is external and carries local PCM only.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["NETWORK PHY"] <--> B["PHY adapter pending"]
    B <--> C["MAC and classification<br/>Timestamped audio"]
    D["USB-C"] <--> E["External HS<br/>UAC2 controller"]
    E <--> F["Local PCM"]
    C <--> G["Tagged sample banks"]
    F <--> G
```

### Native transport design target

Add an endpoint and bounded DMA FIFOs in a new PCIe clock domain. Synchronise control and preserve the audio sample clock. A local selector switches both directions between SAI and PCIe on an acknowledged frame boundary. Keep Ethernet banks independent. STM32 checks tunnel, endpoint, driver and power before granting a session. FPGA independently revokes invalid transfers and never waits for host traffic in the sample loop. See [bank 216, DMA and driver plan](../../docs/architecture/HOST-TRANSPORT.md#fpga-and-clock-work). The live build includes XDMA and the stream selector. The generated endpoint passed standalone synthesis. Real tunnel negotiation and host drivers remain open.

## Applying a control change

**FPGA partition** · The proposed controller handles network management and Wi-Fi. Meter and fault reports travel back independently.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Management queue<br/>and Wi-Fi"] --> B["Controller<br/>Validate shadow tables"]
    B --> C["Sample-boundary commit"]
    C --> D["DSP and mixer"]
    D --> E["Meters and faults<br/>to controller"]
```

## Functional contracts

| ID | Domain | Required behaviour and proof |
| --- | --- | --- |
| F01 | Acquisition and output | Frame 24-bit signed samples into 32-bit slots. Check every channel ID, sign, boundary and inactive slot across all 4,096 FLEX masks. Two fixed Main outputs remain separate. |
| F02 | [DSP](DSP-ENGINE.md) | Process every admitted job by deadline. Compare each precision boundary against an integer oracle and measure residual error against float. |
| F03 | [Routing](AUDIO-FABRIC.md) | Commit a complete acyclic configuration at one sample ID. Reconcile mute, bypass and validity. Detect overbooking before acceptance. |
| F04 | [Timing](CLOCK-ARCHITECTURE.md) | Maintain one epoch and sample timeline per group, handle missing references and realign safely. No stalled client may block the sample tick. |
| F05 | [BETTY-Link](BETTY-LINK-PROTOCOL.md) | Receive, validate, insert and forward in both directions. Keep remote track identity after a break. Qualify two to six boxes including an interior master. |
| F06 | [Network](FPGA-INTERFACES.md) | Schedule Ethernet PCM independently from the controller. Bound management latency and queue occupancy under simultaneous traffic. |
| F07 | USB and supervision | Exchange local PCM and clock feedback with an external controller. Permit local USB audio on a standalone unit or the [PC gateway](INTEGRATION-INTERFACE.md#pc-connection-handoff). Isolate service, charge and supervisor faults. |
| F08 | Diagnostics and control | Count deadline misses, clips, invalid samples, CRC faults, FIFO extremes, link transitions and last applied generation. Timestamp coherent meter snapshots. Retain audio during management reset. |
| F09 | [Memory](MEMORY-ARCHITECTURE.md) | Keep critical state on chip. A stalled effects memory must never delay a fast route. Test each fault policy and report high-water marks. |

The controller owns browser sessions, authentication, Wi-Fi, ordinary network configuration, device inventory, presets, scenes, profiles, update management and FPGA image/parameter management. Loading a new image is a muted maintenance operation. A validated state must be able to run independently after startup. USB protocol and the PHY stay outside the FPGA. A supervisory MCU may also manage analog gain, switches, phantom power, rail and thermal faults. Whether it can safely share USB service is open. The app shows detailed status. STM32 drives the proposed single front RGB indicator.

## Proposed execution contract

At tick N, latch synchronized ingress with epoch, stream ID and validity. Use an immutable schedule and coefficients for that frame. Process independent lanes concurrently, then run dependent stages after their producer has committed. Transfer completed results to an egress bank at a declared offset from N. The scheduling target allows two sample periods for processing. The [integrated serial test](../../docs/architecture/LATENCY-BUDGET.md) observed three complete periods including the serial bridges after correcting slot offsets. Never change the offset to absorb a late operation. Mute affected destinations, latch the missed deadline and continue unrelated jobs.

A per-profile admission test must cover arithmetic cycles, read/write ports, routing, delay storage, timestamps, pipeline flush, arbitration, CDC phase and simultaneous old/new state during transitions. Start with a compiled static schedule. A future microprogram must have bounded duration, no data-dependent loops and an independently checked maximum resource demand. See [budget](FPGA-RESOURCE-BUDGET.md) and [phase gates](FPGA-DEVELOPMENT-ROADMAP.md).

## What one box runs today

[The wired top](../rtl/top/betty_system.v) combines two serial bridges, the FLEX transaction guard, local processing, line management and the PC network. Only the serial bridges currently cross real simulated clock domains. Tick, register access, LINK and NETWORK bytes, carrier and PC session are inputs from synchronous models. The design cannot provide these adapters merely by assigning FPGA pins.

1. Capture local ADCs in two TDM8 lanes. Accept only inputs permitted by the active FLEX mask. Raw local samples can feed USB capture, group insertion and a local raw route. Only the current PC gateway can enable local USB when the line has a PC session. An idle, synchronized line can fall back to the leader.
2. Launch twelve independent mono strips. Each has its own gain, filter coefficients, histories, detector state and envelope. Software grouping can coordinate edits. No pair shares a detector in the shipping proposal. [The old linked strip](PHASE-2-RESULTS.md) is historical.
3. The [mixer](../rtl/mixer/system_mixer.v) stages 12 raw, 12 processed, 12 local USB, 72 group and 72 NETWORK source positions. Inactive entries remain invalid. Launch the matrix only after the processed results are available. Fourteen fixed rows feed Main L/R and the twelve FLEX positions. A direction gate prevents digital DAC send on a socket assigned to input.
4. NETWORK capture currently uses raw group slots. Playback may reach the local graph and approved group returns. Standalone and remote copies require deliberate alignment. Processed recording, a separate engineer cue bus, effects returns and a chain-wide USB soundcard are absent. The last is intentionally excluded. [Routing and recording boundaries](FEATURES.md) list current restrictions.
5. Publish a finished frame for the next serial enqueue. The observer takes a copy for 50 digital meters. [Diagnostic counters](INTEGRATION-INTERFACE.md) and snapshots are read from local registers. The FPGA does not host a web server, run a class driver or operate analog switches.

F01–F08 have exercised digital functions in the [inventory](../reports/audit/dashboard.json). F09 has an isolated guard and [external memory model](MEMORY-ARCHITECTURE.md). Mandatory local mixing never waits for its completion. Keep the [technology boundaries](ASIC-MIGRATION-STRATEGY.md) explicit when adding interface wrappers.
