# Betty · Digital Audio Mixer — Project Charter

**Samuel Circuit Studio · BTY-12** · [Panel labels and unit identification](mechanical/labels/README.md)

**Repository:** [SamuelCicuitStudio/Digital-Audio-Mixer](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer)  
**Owner:** Samuel Tshibangu  
**Baseline** · 2026-12-14 / revision 0.9<br>
**Project phase:** 00 — Concept and requirements  
**Status:** Architecture exploration. See [current progress](docs/progress/STATUS.md) for the latest evidence.

## 1. What we are building

The goal is a compact mixer with twelve individually assignable analog sockets that a sound engineer can use alone or link to identical modules for a larger show. The engineer can carry the lightweight box between venues, set it up freestanding or install it in a rack. The [product concept](docs/architecture/PRODUCT-CONCEPT.md) shows how the same mixer could serve both installations. The Behringer X AIR XR18 is a reference for the use case.

The project covers original industrial design, mechanical assemblies, analog and digital electronics, audio processing, embedded firmware, computer audio integration, control software, manufacturing and final testing.

The mixer must work for live sound reinforcement (front of house, FOH / façade), wired auxiliary outputs for the band’s stage monitors and in-ear monitoring (IEM) amplifiers, multitrack computer recording and playback, and remote operation from a phone or computer. The mixer headphone jack and phone or PC monitor always play Main L/R. The standard mixer works with its motherboard expansion slot empty. The future [FLEX Monitor kit](docs/architecture/WIRELESS-MONITORING.md) adds one private stereo cue for the sound engineer. The app or a compatible control surface selects it.

## 2. Confirmed direction

The following requirements originate from the project discussions. Their numeric performance limits and implementation details remain to be specified. See [requirements](docs/REQUIREMENTS.md) for the canonical numbered requirements.

- Two rows of six Neutrik NCJ6FA-H combo sockets. Choose input or output independently in software for I/O 01–12. Each role accepts either an XLR or a 6.35 mm jack. Use a labelled custom XLR output lead on the numbered sockets. Start with six inputs and six sends. Every position must support mic gain, independent 48 V on microphone inputs and software metering.
- Two additional dedicated male XLR outputs for MAIN L and MAIN R. A socket set as an input cannot simultaneously drive a send. Keep local timing deterministic.
- Lightweight enclosure for freestanding and rack use. The [compact mechanical study](docs/decisions/ADR-008.md) uses a tray. Weight, mounting and thermal limits remain open.
- One USB-C SuperSpeed **device** port per module for multichannel computer audio, with Windows ASIO support. Verify the proposed 96 × 96 mode separately. The PC or compatible phone takes the host role. Add PD charging output on this same connector while the mixer runs on AC. Direct USB control surfaces are deferred.
- One Gigabit Ethernet control jack and one external antenna for the dual-band hotspot. Reserve space for the removable TX card and antenna. The standard mixer ships without dedicated monitor RF hardware.
- Dedicated LINK A and LINK B ports connect up to six identical modules including the master. Distributed processors share one control view and one PC audio interface through the master. See the [six-module example](docs/architecture/LINKED-MIXERS.md). Ethernet audio to the PC remains a separate design goal.
- App status and metering, with a physical volume knob for the mixer’s 6.35 mm stereo TRS Main headphone jack.
- The standard mixer uses an FPGA for real-time audio processing and routing. Device selection and the division of work with the CPU, MCU and USB controller remain open.
- KiCad is the hardware design environment.

### From design to a finished unit

| Area | Design work | How the pieces fit together |
| --- | --- | --- |
| Industrial design | Exterior form, proportions, panel layout, markings and finish | A musician or engineer can identify each connection and reach it with neighboring cables fitted. |
| Mechanical design | Enclosure CAD, panel openings, mounting points, fasteners, tolerances and cooling | The boards, connectors and wiring fit the assembled enclosure and remain accessible for service. |
| Electronics | Schematics, PCB layouts, power, clocks, converters and interconnects | Board outlines and connector locations agree with the mechanical drawings and the logical channel map. |
| FPGA and firmware | Audio processing, board control, startup, updates and recovery | The correct programmable logic and firmware run on the intended board revision. The processing partition remains open. |
| Software | Computer audio integration, remote control and monitoring | A channel selected in the application corresponds to the labeled physical input and the correct audio stream. |
| Production and verification | Parts list, fabrication files, assembly and programming instructions, and test records | Each tested unit can be traced to the exact mechanical, electrical and software revisions used to build it. |

The [pressed Betty mark](mechanical/README.md#pressed-lid) faces the operator on the upper cover. The front carries the twelve assignable sockets, Main L/R, PHONES, LEVEL, Ethernet, USB-C device port and both antenna positions. Cover FLEX until the optional transmitter is installed. The [rear panel](docs/architecture/PRODUCT-CONCEPT.md#rear-panel) holds LINK A/B and AC entry with a plastic rocker. Two removable metal handles bring overall width to 278 mm. The [enclosure study](docs/architecture/PRODUCT-CONCEPT.md#freestanding-and-rack-use) uses a 238 × 80 × 140 mm Takachi UCS concept with one module per 2U tray. Verify loaded depth, cooling, panel stiffness and cable access on a physical sample. The [verification plan](docs/validation/TEST-PLAN.md) includes checks for carry weight, mechanical fit and the assembled mixer.

## 3. Architectural concept

Start with the [external connections](docs/architecture/PRODUCT-CONCEPT.md#at-the-event) and [power distribution](docs/architecture/PRODUCT-CONCEPT.md#where-the-power-goes). The block diagram below shows the possible paths for each [assignable socket](docs/architecture/PRODUCT-CONCEPT.md#assign-a-socket). Only the selected path is active. The two fixed Main outputs stay available for every assignment.

```mermaid
flowchart LR
    X[12 NCJ6FA-H sockets / XLR or TRS] -->|Input mode| A[Protection / mic phantom / analog gain]
    A --> ADC[Low-delay ADCs]
    ADC -->|Parallel TDM or I2S| F[FPGA real-time audio engine]
    F -->|Synchronous audio| DAC[Low-delay DACs / line drivers]
    DAC --> OUT[Dedicated Main L and Main R]
    DAC -->|Output mode only| X
    X -->|Wired AUX sends| BAND[Band stage monitors or wired IEM amplifiers]
    N -.->|Requested direction| R[Local direction and mute control]
    R -.-> X
    F <-->|Independent capture / playback FIFOs| U[USB 3 device subsystem]
    U <-->|USB audio| PORT[Front USB-C]
    PORT <-->|Audio streams| PC[PC or phone host]
    DC[Internal DC supply] --> REG[5 V converter]
    REG --> PD[USB PD controller and source switch]
    PD <-->|CC negotiation| PORT
    PD -->|VBUS when authorised| PORT
    F <-->|Control and Main playback| N[Network / application subsystem]
    N <-->|Ethernet control| LAN[Wired control client]
    F <-->|Audio and timing| L[Wired audio and mixer link]
    N <-->|Group control| L
    L <-->|LINK B to LINK A| B[Additional mixer]
    N -.->|PC network audio under study| PC
    N <-->|Wi-Fi hotspot antenna| MOB[Phone / tablet / PC]
    F -->|Selected stereo PCM| SLOT[Motherboard slot / empty as standard]
    SLOT -.->|Optional I2S feed| TX[FLEX Monitor TX]
    TX -.->|One stereo cue| RX[FLEX Monitor RX / engineer]
    N -.->|Optional| S[Recording storage]
    CLK[Common audio clock] --> ADC
    CLK --> F
    CLK --> DAC
```

This is a proposed functional partition, not a finalized schematic. The physical AUX and FOH paths should remain autonomous: USB transfer stalls, network congestion, remote client disconnection and an application CPU reboot must not stall local audio. Any reset, power, clock or mute dependency that would defeat that isolation must be identified and designed out.

### Analog acquisition

A microphone input requires balanced RF/ESD protection, controlled 48 V phantom injection where applicable, DC blocking and phantom-fault protection, a low-noise digitally adjustable preamplifier, appropriate ADC drive/filtering and an audio ADC. Analog gain is distinct from digital gain. The input circuit must accommodate microphone levels and investigate line-level attenuation/headroom. Balanced line drivers and low-delay DACs form the output path. Apply mutually exclusive input and output control to both plug types. See the [connector layout](docs/architecture/visuals/06-connectors.svg) and [custom cable guide](docs/architecture/PRODUCT-CONCEPT.md#cables-for-the-ncj6fa-h). Board partitioning remains open.

### Real-time audio engine

Investigate synchronous parallel TDM/I2S and a sample-streaming FPGA design for routing, mixing, faders, pan, mute, IIR EQ, causal gate/compression/limiting, meters and independent monitor taps. Keep algorithmic delay (long FIR, look-ahead, FFT effects) explicit and avoid forcing it into the fast path. Use appropriately wide arithmetic, saturation, coefficient smoothing and sample-aligned parameter commits. Resource estimates, RTL synthesis and measured performance will determine the FPGA.

### USB audio and ASIO

[ADR-004](docs/decisions/ADR-004.md) proposes USB 3.0 audio with a separate USB PD controller. A compatible phone can stay in charge of the audio session and draw power from Betty. Start with class-compliant stereo for ordinary recording and playback. Validate the high-channel-count Windows path separately. The [charging study](docs/research/POWER.md#usb-charging-budget) starts at 5 V and 1.5 A pending measurements.

USB 3.0 means a SuperSpeed **peripheral** connection to the PC, not just a USB-C connector or USB host controller. ASIO is a Windows host-driver API; SuperSpeed alone does not guarantee ASIO support or a low round-trip latency. Evaluate USB Audio Class compatibility, commercial driver licensing or a validated alternative, asynchronous audio clock feedback, bidirectional endpoints, FIFO/DMA behavior, and channel mapping. Compare a dedicated USB bridge against a Linux USB gadget implementation. Keep USB failures isolated from local mixing.

### Ethernet, hotspot and remote listen

Provide a local wired/wireless control plane with live metering, parameter editing and reconnect/state synchronization. A browser UI is a candidate. The built-in access point must support offline use and authentication. Evaluate Linux and WebRTC/Opus for the ordinary network feature. The optional FLEX Monitor audio path runs directly from the FPGA to the TX card, independently of Linux and phone playback. Keep Main and wired AUX feeds running with an empty slot, during cue changes and through RF dropouts. One fitted module can serve the whole group.

Dedicated expansion links carry group audio, timing and control. The master presents one channel map over USB. A PC Ethernet audio option would require separate driver validation. The transport protocol, shared output routing and linked-path latency remain open. Compatibility with specific third-party networks such as AES67 is optional.

## 4. Performance philosophy

The first priority is local analog-input-to-analog-output latency under full processing load. Account separately for analog filtering, ADC group delay, serial framing, FPGA scheduling/algorithms, DAC group delay and output filtering. Network and USB buffers must not be included in the direct path. Select converter filter modes with measured audio quality and delay, rather than selecting by resolution alone.

| Parameter | Preliminary planning target (not approved or measured) |
|---|---|
| Standard local analog-to-analog latency | Below 250 µs at 96 kHz |
| Stretch local latency | ≤ 150 µs, subject to converter and DSP validation |
| FPGA + serial transport budget | ≤ 50 µs candidate |
| Primary internal sample rate | 96 kHz primary target, optional 192 kHz under study |
| USB channels | Up to 96 recording and 96 playback channels proposed |
| USB physical link | 5 Gbit/s SuperSpeed required direction |
| Ethernet | Gigabit control LAN, separate from LINK A and LINK B |
| Analog converter resolution | 24-bit or higher nominal; actual noise performance is critical |
| Internal DSP precision | To be derived from numeric analysis (32–48-bit candidate plus wide accumulators) |
| Physical I/O per module | 12 shared positions. Inputs + assignable line outputs = 12, plus dedicated Main L/R and a Main-only listening jack. Mix bus counts remain open. |

Latency measurements must state sampling rate, active filters, signal level/frequency, measurement method, active processing and channel load. A low latency target must not be presented as a measured result. A remote headphone stream may have much higher and variable delay; quantify it separately.

## 5. What is not yet decided

- Active capacity within the six-module limit, internal processing channels, cross-unit routing and mono/stereo bus counts.
- FPGA family, size, arithmetic architecture and development toolchain.
- ADC/DAC models, filter modes, gain circuit, analog power rails, clock topology.
- Dedicated USB device IC versus processor-based USB gadget; driver supplier/licensing and operating-system compatibility.
- CPU/MCU choice, CPU–FPGA transport, network chipset and remote audio protocol.
- Supported sample-rate/channel-count combinations, rate-switch behavior and USB descriptors.
- Audio performance limits, cost, enclosure, PCB stackup, thermal design, certifications and production volume.
- Optional storage, third-party network interoperability, dedicated expansion hardware, and advanced DSP effects.

The [research index](docs/research/README.md) lists candidate components. Component selection remains open.

## 6. Development sequence

1. Establish requirements and an evidence-backed competitor/reference-design baseline.
2. Resolve architecture risks in parallel: low-latency conversion and DSP; SuperSpeed USB audio/ASIO; network control/monitoring; clocking and fault isolation.
3. Select candidate hardware only after comparing data sheets, performance, resource budgets, availability, cost and licensing.
4. Prototype analog input/output, FPGA processing, USB audio and network services independently.
5. Integrate prototypes and stress-test concurrency, latency and failures.
6. Develop the enclosure and KiCad boards together. Check panel access, connector placement, assembly and thermal behavior on a physical prototype.
7. Validate the complete mixer with the matching logic, firmware and software. Record the build revisions, production tests and service procedures.

Detailed gates are in [ROADMAP](docs/ROADMAP.md). The order is deliberate: do not lock the main FPGA or PCB before the USB, converter and clocking feasibility questions are understood.

## 7. Where documentation belongs

The [engineering handbook](docs/README.md) connects each part of the mixer to its requirements, research, design decisions and tests. The [decision register](docs/decisions/README.md) tracks the choices that still need evidence and review.

## 8. Following development

See [current progress](docs/progress/STATUS.md) for the next engineering question, the [roadmap](docs/ROADMAP.md) for phase completion criteria and the [development log](docs/progress/SESSION-LOG.md) for the history of changes.
