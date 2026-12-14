# System architecture — proposed v0.4

**Proposed architecture.** Start at the [panel and equipment drawings](PRODUCT-CONCEPT.md), then follow the [internal signal diagram](../../PROJECT.md#3-architectural-concept) and [power distribution](PRODUCT-CONCEPT.md#where-the-power-goes). The [requirements](../REQUIREMENTS.md) track acceptance criteria.

| Block | Responsibility | Candidate interface | Critical constraint |
|---|---|---|---|
| [Socket direction](PRODUCT-CONCEPT.md#assign-a-socket) | Twelve NCJ6FA-H sockets. Apply IN or OUT to either XLR or TRS. One active path per position. Mute and isolate before changing role. | App request with local confirmation of state | No simultaneous input and drive. Inhibit phantom on output. Preserve unrelated channels. |
| Analog inputs | Balanced protection, phantom, low-noise programmable gain, ADC | Audio TDM/I2S, SPI/I2C control | Noise, headroom, group delay, fault protection |
| Audio engine | Sample-stream processing, routing, mixing, meters, independent monitor and USB taps | Parallel serial audio, register bus, FIFOs | Fixed frame deadlines; local path never waits for external services |
| Analog outputs | Assigned line sends for wired band monitors and other destinations, separate Main L/R, DAC, reconstruction, balanced drivers and startup/shutdown mute | TDM/I2S | Low group delay, output levels, pop suppression |
| [USB audio](../decisions/ADR-004.md) | One USB-C peripheral for PC or phone audio, USB 3.0 duplex streams, stereo fallback and clock feedback | GPIF/parallel, PCIe or other validated link | ASIO support, sustained throughput, independent buffering |
| [USB power delivery](../decisions/ADR-004.md#role-changes) | Charge a compatible host or load from a dedicated 5 V converter | TPS25751D candidate, CC1/CC2, I²C supervisor, orientation control for the HD3SS3212 switch | Block reverse power. Keep audio independent of charge approval and isolate VBUS faults from the live engine. |
| Network/application | Wired Ethernet or Wi-Fi hotspot for control, metering, Main L/R playback and optional cue control, optional storage | SPI or MMIO for control; TDM or DMA for audio | Offline operation, permissions, reconnect, no live-path backpressure |
| [Empty slot on every motherboard](WIRELESS-MONITORING.md#motherboard-reservation) | Reserve space and power for one removable TX card | Stereo I²S from the FPGA plus clock, configuration and supervision | With no card, boot and operate the full standard mixer. Power off for card changes. |
| [Optional FLEX Monitor](visuals/22-radio.svg) | Route one selected stereo feed to an engineer’s RX across up to six linked modules | FPGA matrix to the fitted card and dedicated antenna | Audio bypasses Linux, Bluetooth and phone playback. Preserve the wired paths through RF faults. |
| [Linked mixers](LINKED-MIXERS.md) | Synchronized audio from multiple boxes, shared controls and one channel map for PC audio | Dedicated LINK A and LINK B, timing and audio forwarding, group USB endpoint on master | Isolate local mixing from stalled clients, bound inter-box delay and preserve channel identity on failure |
| Supervisor | Optional separate watchdog, rail sequencing, phantom and fault handling | GPIO, SPI, I2C | Safe failure and recovery without resetting live core unnecessarily |
| Clock/power | Common local audio reference, independent external clock crossings and power/reset domains | MCLK, BCLK, FS, reset, rails | No avoidable ASRC in local path, safe clock/reset ordering |

The [previous exploded view](archive/06-input-exploded.svg) documents the retired six-input enclosure. See the [current external interfaces](PRODUCT-CONCEPT.md#front-panel) and [listening destinations](PRODUCT-CONCEPT.md#monitoring). The mixer jack and phone or PC monitor play Main L/R only. The front LEVEL control is local to the headphone amplifier. Only the optional kit supplies a private cue for the sound engineer. The app or a compatible surface selects it. Band mixes use wired AUX outputs and keep playing if the RF link fails. The [compact chassis plan](../decisions/ADR-008.md#depth-allocation) reserves 35 mm at the front, 50 mm in the centre and 45 mm at the rear. Detailed mounting and internal board layout remain open.

## Direction control

For each module and socket number, store the requested direction separately from the actual active path. The starting patch uses six inputs and six sends. Both rows must support either role on either plug format. The cable inventory describes the intended patch. It cannot prove which device is connected. Protect the line driver against external phantom and conflicting sources. The two Main drivers and the PHONES mirror stay outside this assignment table.

A proposed local controller applies muted changes, checks phantom discharge and isolation, then acknowledges the new role to the app. An interrupted or conflicting request keeps the affected position muted until reconciled. An ordinary loss of remote control must leave the established live patch running. Verify the [changeover sequence](../validation/TEST-PLAN.md#v18-socket-direction) before permitting live changes. Simultaneous converter counts, routing resources, switching implementation and tolerances remain open.

## USB architecture alternatives

All candidates must present one device port to a host computer. The current panel has no downstream USB connection. Test the mixer with the PC disconnected and the internal AC supply operating independently.

A: FPGA + dedicated SuperSpeed bridge + network CPU. Independent USB service and potential predictable transfers; substantial custom firmware/driver validation and additional PCB complexity.

B: FPGA + Linux SoC with SuperSpeed device controller. Fewer chips, reuse Linux gadget stack; verify actual peripheral mode, endpoints, channel limits, driver behavior and scheduling under combined USB/network load.

C: Integrated SoC FPGA or another proven USB audio platform. Assess programmable logic capacity, USB controller capabilities and IP/driver ecosystem; no assumption of compatibility.

Keep the USB 3.0 peripheral path for the linked multichannel workload. Use USB 2.0 for compatible stereo hosts and cables. Test the [two audio profiles](../decisions/ADR-004.md#audio-profiles-and-drivers) independently.

## Interface design rules (proposed)

Use one authoritative audio sample counter/frame ID for local processing. Stage configuration and commit coherently at sample boundaries; smooth gain and filter changes where required. Define signed PCM representation, slot widths, channel mapping, clock ownership, timing, flow control, error flags and recovery for every interface. Capture FIFOs must discard or report overflow rather than block the live core; playback starvation must have a defined safe mute/ramp policy. Network audio and recording are separate from direct local processing. Never allow an external command to silently alter unrelated monitor buses.

## Interface contracts to create later

`AUDIO-TDM.md`, `FPGA-REGISTER-MAP.md`, `USB-AUDIO.md`, `NETWORK-CONTROL.md`, [FLEX Monitor interface](WIRELESS-MONITORING.md#motherboard-reservation), `CLOCK-RESET-POWER.md`, `BOARD-INTERCONNECT.md`. Each should include version, owner, electrical/timing/protocol requirements, error behavior and associated tests. Create them when research is sufficient; do not fabricate register definitions now.
