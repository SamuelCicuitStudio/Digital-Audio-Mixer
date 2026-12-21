# System architecture · BETTY

[Block controls, ownership and pin reservations](CONTROL-PLAN.md)

[Product concept](PRODUCT-CONCEPT.md) · [Block diagram](../../PROJECT.md#3-architectural-concept) · [Requirements](../REQUIREMENTS.md) · [Timing budget](LATENCY-BUDGET.md)

Each unit uses [one XC7A200T-2FBG484I](../decisions/ADR-003.md) for the real-time path including DSP, clock coordination, BETTY-Link and network audio. The [FPGA specification](../../fpga/docs/FPGA-ARCHITECTURE.md) defines the processing and fault boundaries. The control service provides discovery, configuration, scene management and the browser interface. The audio reference must remain stable when the web interface is busy or a computer disappears.

[Trace the wiring from each block to its signals](../../fpga/docs/FPGA-INTERCONNECT.md). The guide separates existing Verilog from proposed board interfaces and lists the candidate PHY, USB and SDIO connections.

## Follow a signal

Open **Architecture** in the [offline handbook](../../DOCUMENTATION.html#/architecture) to step through one drawing at a time. **Read section** opens the engineering notes for that drawing. On GitHub, start in the first column and follow a row to the right.

| Start with the system | Follow the path | Check the detail |
| --- | --- | --- |
| [One BETTY on stage](../../PROJECT.md#one-betty-on-stage) | [Controllers and audio interfaces](../../fpga/docs/FPGA-INTERCONNECT.md#controllers-and-audio-interfaces) | [What each interface implements](../../fpga/docs/FPGA-INTERFACES.md#where-each-interface-ends) |
| [FLEX and the analog chain](../../fpga/docs/FPGA-INTERCONNECT.md#the-analog-signal-chain) | [Mic input](../../fpga/docs/FPGA-INTERCONNECT.md#flex-in-input-mode) or [AUX output](../../fpga/docs/FPGA-INTERCONNECT.md#flex-in-output-mode) | [Switching lines](../../fpga/docs/FPGA-INTERCONNECT.md#front-end-control-signals) and [direction changes](../../fpga/docs/INTEGRATION-INTERFACE.md#changing-flex-direction-while-powered) |
| [FPGA audio engine](../../fpga/docs/FPGA-ARCHITECTURE.md#the-real-time-audio-path) | [Eight-band EQ](../../fpga/docs/MONO-INPUTS.md#eight-eq-bands-on-one-input) and [dynamics](../../fpga/docs/MONO-INPUTS.md#dynamics-and-channel-sends) | [Strip programming](../../fpga/docs/MONO-INPUTS.md#programming-one-strip) and [sample map](../../fpga/docs/INTEGRATION-INTERFACE.md#sample-map) |
| [Recording a band](../../fpga/docs/FPGA-INTERCONNECT.md#recording-a-six-piece-band) | [Dry capture](../../fpga/docs/FPGA-INTERFACES.md#recording-before-eq) and [direct monitoring](LATENCY-BUDGET.md#direct-monitor-path) | [Local USB lines](../../fpga/docs/FPGA-INTERCONNECT.md#the-six-fpga-connections-for-usb-audio) and [NETWORK signals](../../fpga/docs/FPGA-INTERCONNECT.md#the-16-fpga-connections-to-the-front-phy) |
| [PC on the middle unit](../../fpga/docs/FPGA-INTERCONNECT.md#the-pc-on-betty-02) | [Rear LINK ports](../../fpga/docs/FPGA-INTERCONNECT.md#rear-link-a-and-link-b) and [shared timing](../../fpga/docs/CLOCK-ARCHITECTURE.md#acquiring-a-common-clock) | [Connection handoff](../../fpga/docs/INTEGRATION-INTERFACE.md#pc-connection-handoff) and [clock crossings](../../fpga/docs/CLOCK-ARCHITECTURE.md#clock-crossing-inventory) |
| [Mixer controls](../../PROJECT.md#who-controls-the-mixer) | [Wi-Fi commands](../../fpga/docs/FPGA-INTERCONNECT.md#wi-fi-to-fpga-controls) and [hardware supervision](../../fpga/docs/FPGA-INTERCONNECT.md#supervision-and-inhibit) | [SDIO signals](../../fpga/docs/FPGA-INTERCONNECT.md#six-sdio-signals-and-one-reset-control) and [power and recovery](../../fpga/docs/FPGA-INTERCONNECT.md#power-cooling-and-recovery) |

**How to read the drawings** · Arrows show which way data or control travels. A double arrow represents traffic in both directions. Use the signal tables for wire counts. Each caption identifies whether the drawing describes the product, a proposal, an example, or an implementation. Check the [validation report](../../fpga/docs/FPGA-VALIDATION-REPORT.md) for the tests behind each claim.

## Subsystem boundaries

| Block | Inputs and outputs | Behaviour to prove |
| --- | --- | --- |
| FLEX analog front end | Twelve NCJ6FA-H sockets, digitally controlled gain, phantom, ADC and line output stages | One active direction and one plug per position. Mute and verify each change. Verify safe isolation with [custom cables](PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h). |
| FPGA mixer | 24-bit samples, primary rate 96 kHz, 32-bit transport slots | Fixed frame deadlines under the maximum agreed routing, processing, metering and I/O load. Target ≤250 µs local analog-to-analog. |
| Output stages | FLEX line sends, fixed MAIN L/R XLRs and 6.35 mm stereo PHONES | Wired AUX for the band. PHONES selects Main, private PFL or AFL in the [live target](../../fpga/docs/LIVE-C1.md). LEVEL changes only local headphone gain. |
| USB device | External USB 2.0 HS controller, synchronous PCM, endpoint FIFOs, USB-C data and service | Direct and fixed-slot UAC2 modes for one unit. In a chain, only the PC-facing unit offers local audio. Keep service traffic outside the live path. |
| USB power | [Standalone PC sink or AC-only charge export](../research/POWER.md) | Separate protected paths required. AC has priority and is mandatory on each linked unit. |
| NETWORK | External Ethernet PHY, shared Gigabit link, FPGA audio queues and timing | Deliver audio and clock packets to the FPGA. Deliver management traffic to the controller. Verify priority and starvation limits. |
| LINK A/B | Dedicated [BETTY-Link](../../fpga/docs/BETTY-LINK-PROTOCOL.md) bidirectional audio and timing | Align samples from both sides of an interior master. Bound topology and control traffic. Preserve channel identity on failure. |
| Management and Wi-Fi | [One ESP32-C5-MINI-1U-N4](../decisions/ADR-005.md#wireless-operating-contract), four-bit SDIO and STM32H7S3L8H6 | Standalone, Join network, same-channel Hybrid or Wired only. Carry authorized controls, meters and maintenance. Reconnect without changing the mix. No audio over Wi-Fi. |
| Supervisor and power | Single switched IEC and per-unit isolated conversion, reset and mute domains | Keep local audio independent of CPU, USB and PC resets. Log rail and clock faults. Fail muted on an invalid audio state. |

## Wireless and update paths

**Design requirement** · One C5 serves both wireless interfaces. Wired management stays independent. All releases pass through the STM32 before activation.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Local clients<br/>AP"] <--> C["ESP32-C5 MINI<br/>One channel"]
    B["Venue clients<br/>STA and online checks"] <--> C
    C <-->|SDIO| D["STM32H7S3<br/>Authorization"]
    E["USB drive<br/>Local AC"] --> D
    D --> F["U88 flash<br/>Verify and stage"]
    D <--> G["Artix-7 mixer<br/>Independent clocks"]
```

A tablet can use the [installed app or browser](../decisions/ADR-005.md#tablet-and-computer-control). Both load the [same console](BETTY-CONTROL.md) from the Flutter package or the local firmware. With the radio stopped, the STM32 must serve the same controls through wired NETWORK or USB networking alongside UAC2. Rear SW1 restores wireless access.

![Tablet discovery and monitor mix](../../control-ui/assets/previews/tablet-guide.png)

All clients use the [same control state](../../firmware/README.md#wireless-management). BETTY does not route traffic between networks. The radio can check releases over an internet-connected station. [Local files and USB storage](OFFLINE-UPDATES.md) remain independent of that service. Keep maintenance isolated from live processing.

## Computer integration

![FPGA and control traffic separation](visuals/28-network.svg)

The local [USB class device](../decisions/ADR-004.md) and [BETTY Virtual Soundcard](../decisions/ADR-010.md) have distinct drivers, channel profiles and buffering. A host can control a session with the same Ethernet cable used for the soundcard. It can also control a local USB session over Wi-Fi. [Offer both paths on the serving box](LINKED-MIXERS.md#when-both-cables-are-connected). Select a single return per destination by default.

For the [native Thunderbolt target](HOST-TRANSPORT.md), the same socket exposes a PCIe path to the FPGA. STM32 keeps USB 2.0, selects one local audio owner after verifying the tunnel, endpoint and driver, and drives the single STATUS lamp. Require a qualified USB-powered mode as well as AC. NETWORK stays independent. The C1 partition above predates the router.

## Clock and failure boundaries

1. Preserve one authoritative audio sample counter per synchronised group. Specify oscillator, clock recovery and phase alignment before choosing a transport.
2. Use bounded FIFOs at asynchronous boundaries. Define underrun, overrun, stale-sample and reconnect behaviour for each path. Never stall the FPGA waiting for a client.
3. Apply validated commands at a known boundary. Report actual state to all clients. Leave an interrupted socket change muted. Reject commands that target an absent or inconsistent module.
4. Measure each stage against the [latency budget](LATENCY-BUDGET.md) under simultaneous control, audio, service and charge activity.

## Interfaces to define

Document converter framing and TDM timing, FPGA registers and fixed-point formats, clock and reset domains, board interconnects, USB descriptors and feedback, network packet and time formats, LINK slots, discovery, scene migration and driver compatibility. Each specification needs version, owner, timing and failure rules, plus linked verification evidence.
