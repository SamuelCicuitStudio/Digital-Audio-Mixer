# System architecture · BETTY

[Product concept](PRODUCT-CONCEPT.md) · [Block diagram](../../PROJECT.md#3-architectural-concept) · [Requirements](../REQUIREMENTS.md) · [Timing budget](LATENCY-BUDGET.md)

Each unit uses [one XC7A200T-2FBG484I](../decisions/ADR-003.md) for the real-time path including DSP, clock coordination, BETTY-Link and network audio. The [FPGA specification](../../fpga/docs/FPGA-ARCHITECTURE.md) defines the processing and fault boundaries. The control service provides discovery, configuration, scene management and the browser interface. The audio reference must remain stable when the web interface is busy or a computer disappears.

[Trace the wiring from each block to its signals](../../fpga/docs/FPGA-INTERCONNECT.md). The guide separates existing Verilog from proposed board interfaces and lists the candidate PHY, USB and SDIO connections.

## Subsystem boundaries

| Block | Inputs and outputs | Behaviour to prove |
| --- | --- | --- |
| FLEX analog front end | Twelve NCJ6FA-H sockets, digitally controlled gain, phantom, ADC and line output stages | One active direction and one plug per position. Mute and verify each change. Verify safe isolation with [custom cables](PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h). |
| FPGA mixer | 24-bit samples, primary rate 96 kHz, 32-bit transport slots | Fixed frame deadlines under the maximum agreed routing, processing, metering and I/O load. Target ≤250 µs local analog-to-analog. |
| Output stages | FLEX line sends, fixed MAIN L/R XLRs and 6.35 mm stereo PHONES | Wired AUX for the band. PHONES follows Main. LEVEL changes only local headphone gain. |
| USB device | External USB 2.0 HS controller, synchronous PCM, endpoint FIFOs, USB-C data and service | Direct and fixed-slot UAC2 modes for one unit. In a chain, only the PC-facing unit offers local audio. Keep service traffic outside the live path. |
| USB power | Proposed TPS25751D, 5 V source path, CC and supervisor | Isolate charge failure and prevent reverse powering. Validate separately under [V22](../validation/TEST-PLAN.md#v22-usb-audio-and-charging). |
| NETWORK | External Ethernet PHY, shared Gigabit link, FPGA audio queues and timing | Deliver audio and clock packets to the FPGA. Deliver management traffic to the controller. Verify priority and starvation limits. |
| LINK A/B | Dedicated [BETTY-Link](../../fpga/docs/BETTY-LINK-PROTOCOL.md) bidirectional audio and timing | Align samples from both sides of an interior master. Bound topology and control traffic. Preserve channel identity on failure. |
| Management and Wi-Fi | Browser control, persistent settings, authorised service, meter snapshots | Wi-Fi serves management only. Preserve validated state through reconnect. Do not send audio to wireless clients. |
| Supervisor and power | Independent per-unit switched AC, conversion, reset and mute domains | Keep local audio independent of CPU, USB and PC resets. Log rail and clock faults. Fail muted on an invalid audio state. |

## Computer integration

![FPGA and control traffic separation](visuals/28-network.svg)

The local [USB class device](../decisions/ADR-004.md) and [BETTY Virtual Soundcard](../decisions/ADR-010.md) have distinct drivers, channel profiles and buffering. A host can control a session with the same Ethernet cable used for the soundcard. It can also control a local USB session over Wi-Fi. [Offer both paths on the serving box](LINKED-MIXERS.md#when-both-cables-are-connected). Select a single return per destination by default.

## Clock and failure boundaries

1. Preserve one authoritative audio sample counter per synchronised group. Specify oscillator, clock recovery and phase alignment before choosing a transport.
2. Use bounded FIFOs at asynchronous boundaries. Define underrun, overrun, stale-sample and reconnect behaviour for each path. Never stall the FPGA waiting for a client.
3. Apply validated commands at a known boundary. Report actual state to all clients. Leave an interrupted socket change muted. Reject commands that target an absent or inconsistent module.
4. Measure each stage against the [latency budget](LATENCY-BUDGET.md) under simultaneous control, audio, service and charge activity.

## Interfaces to define

Document converter framing and TDM timing, FPGA registers and fixed-point formats, clock and reset domains, board interconnects, USB descriptors and feedback, network packet and time formats, LINK slots, discovery, scene migration and driver compatibility. Each specification needs version, owner, timing and failure rules, plus linked verification evidence.
