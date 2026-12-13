# Digital Audio Mixer — Project Charter

**Repository:** [SamuelCicuitStudio/Digital-Audio-Mixer](https://github.com/SamuelCicuitStudio/Digital-Audio-Mixer)  
**Owner:** Samuel Tshibangu  
**Baseline:** 2026-12-13 / revision 0.1  
**Project phase:** 00 — Concept and requirements  
**Status:** Architecture exploration; no hardware implementation or validation established in this handoff.

## 1. What we are building

Design an original professional digital audio mixer, inspired by the Behringer X AIR XR18, with expanded capabilities. This is an electronics engineering project: custom analog and digital circuitry, KiCad schematics and PCBs, FPGA logic, embedded firmware, computer audio drivers/integration and remote-control software. It is not merely a software mixer or a reproduction of a commercial schematic.

The mixer must work for live sound reinforcement (front of house, FOH / façade), physical auxiliary outputs for musicians' in-ear monitoring (IEM), multitrack computer recording and playback, and remote operation from a phone or computer. A distinctive feature is the ability for an engineer to select a microphone, channel processing stage or bus and hear that signal through the phone/PC headphones while adjusting the mixer, independently of the PA and musicians' mixes.

## 2. Confirmed direction

The following requirements originate from the project discussions. Their numeric performance limits and implementation details remain to be specified. See [requirements](docs/REQUIREMENTS.md) for the canonical numbered requirements.

- Custom electronics with balanced analog XLR microphone acquisition, amplification, conversion and digital audio processing.
- Physical FOH/main and AUX/IEM outputs, with minimum practical, deterministic local signal latency.
- A true USB 3.0 SuperSpeed **device** interface for multichannel computer audio, with Windows ASIO support; recording and playback capability to be specified.
- Ethernet remote control and an integrated Wi-Fi hotspot for local operation without an external router or internet.
- Live channel monitoring through phone/PC headphones, and access to channel status and processing controls.
- FPGA-based real-time audio architecture is the leading approach to investigate. The exact division between FPGA, CPU, MCU and any dedicated USB controller is not locked.
- KiCad is the hardware design environment.

## 3. Architectural concept

```mermaid
flowchart LR
    X[XLR / TRS inputs] --> A[Protection / phantom / analog gain]
    A --> ADC[Low-delay ADCs]
    ADC -->|Parallel TDM or I2S| F[FPGA real-time audio engine]
    F -->|Synchronous audio| DAC[Low-delay DACs / line drivers]
    DAC --> OUT[Main LR / physical AUX / IEM]
    F <-->|Independent capture / playback FIFOs| U[USB 3 device subsystem]
    U <-->|USB audio + host driver| PC[PC / DAW / ASIO]
    F <-->|Control and monitor audio| N[Network / application subsystem]
    N <-->|Ethernet| LAN[Wired controller]
    N <-->|Wi-Fi AP| MOB[Phone / tablet / PC]
    N -.->|Optional| S[Recording storage]
    CLK[Common audio clock] --> ADC
    CLK --> F
    CLK --> DAC
```

This is a proposed functional partition, not a finalized schematic. The physical AUX and FOH paths should remain autonomous: USB transfer stalls, network congestion, remote client disconnection and an application CPU reboot must not stall local audio. Any reset, power, clock or mute dependency that would defeat that isolation must be identified and designed out.

### Analog acquisition

A microphone input requires balanced RF/ESD protection, controlled 48 V phantom injection where applicable, DC blocking and phantom-fault protection, a low-noise digitally adjustable preamplifier, appropriate ADC drive/filtering and an audio ADC. Analog gain is distinct from digital gain. The input circuit must accommodate microphone levels and investigate line-level attenuation/headroom. Balanced line drivers and low-delay DACs form the output path. Modular eight-channel input/output boards are a candidate, not a committed mechanical design.

### Real-time audio engine

Investigate synchronous parallel TDM/I2S and a sample-streaming FPGA design for routing, mixing, faders, pan, mute, IIR EQ, causal gate/compression/limiting, meters and independent monitor taps. Keep algorithmic delay (long FIR, look-ahead, FFT effects) explicit and avoid forcing it into the fast path. Use appropriately wide arithmetic, saturation, coefficient smoothing and sample-aligned parameter commits. Resource estimates, RTL synthesis and measured performance will determine the FPGA.

### USB audio and ASIO

USB 3.0 means a SuperSpeed **peripheral** connection to the PC, not just a USB-C connector or USB host controller. ASIO is a Windows host-driver API; SuperSpeed alone does not guarantee ASIO support or a low round-trip latency. Evaluate USB Audio Class compatibility, commercial driver licensing or a validated alternative, asynchronous audio clock feedback, bidirectional endpoints, FIFO/DMA behavior, and channel mapping. Compare a dedicated USB bridge against a Linux USB gadget implementation. Keep USB failures isolated from local mixing.

### Ethernet, hotspot and remote listen

Provide a local wired/wireless control plane with live metering, parameter editing and reconnect/state synchronization. A browser UI is a candidate. The built-in access point must support offline use and authentication. Each remote listening session should select a separate FPGA monitor tap or mix without altering main/AUX routing. A Linux application processor and WebRTC/Opus are candidate solutions; native low-latency PCM monitoring can be investigated separately. Network monitoring is for engineering and is not a substitute for physical musician IEM. Professional network audio (e.g., AES67) is a possible extension, not a confirmed requirement.

## 4. Performance philosophy

The first priority is local analog-input-to-analog-output latency under full processing load. Account separately for analog filtering, ADC group delay, serial framing, FPGA scheduling/algorithms, DAC group delay and output filtering. Network and USB buffers must not be included in the direct path. Select converter filter modes with measured audio quality and delay, rather than selecting by resolution alone.

| Parameter | Preliminary planning target (not approved or measured) |
|---|---|
| Standard local analog-to-analog latency | ≤ 250 µs at a defined operating mode |
| Stretch local latency | ≤ 150 µs, subject to converter and DSP validation |
| FPGA + serial transport budget | ≤ 50 µs candidate |
| Primary internal sample rate | 96 kHz candidate; evaluate 48 and 192 kHz |
| USB channels | 32 in / 32 out candidate; evaluate higher counts |
| USB physical link | 5 Gbit/s SuperSpeed required direction |
| Ethernet | 1 GbE candidate |
| Analog converter resolution | 24-bit or higher nominal; actual noise performance is critical |
| Internal DSP precision | To be derived from numeric analysis (32–48-bit candidate plus wide accumulators) |
| Physical I/O and bus count | TBD; no 16/32/64-channel configuration approved |

Latency measurements must state sampling rate, active filters, signal level/frequency, measurement method, active processing and channel load. A low latency target must not be presented as a measured result. A remote headphone stream may have much higher and variable delay; quantify it separately.

## 5. What is not yet decided

- Exact physical input/output count, internal processing channels and mono/stereo bus counts.
- FPGA family, size, arithmetic architecture and development toolchain.
- ADC/DAC models, filter modes, gain circuit, analog power rails, clock topology.
- Dedicated USB device IC versus processor-based USB gadget; driver supplier/licensing and operating-system compatibility.
- CPU/MCU choice, CPU–FPGA transport, network chipset and remote audio protocol.
- Supported sample-rate/channel-count combinations, rate-switch behavior and USB descriptors.
- Audio performance limits, cost, enclosure, PCB stackup, thermal design, certifications and production volume.
- Optional storage, AES67, stage-box expansion, touchscreen and advanced DSP effects.

No part number mentioned in the earlier conversation is a selected BOM item. Candidate research is tracked in [research](docs/research/README.md).

## 6. Development sequence

1. Establish requirements and an evidence-backed competitor/reference-design baseline.
2. Resolve architecture risks in parallel: low-latency conversion and DSP; SuperSpeed USB audio/ASIO; network control/monitoring; clocking and fault isolation.
3. Select candidate hardware only after comparing data sheets, performance, resource budgets, availability, cost and licensing.
4. Prototype analog input/output, FPGA processing, USB audio and network services independently.
5. Integrate prototypes and stress-test concurrency, latency and failures.
6. Design custom KiCad modules, build prototypes, measure performance and iterate.
7. Validate complete system, manufacturing, enclosure and release readiness.

Detailed gates are in [ROADMAP](docs/ROADMAP.md). The order is deliberate: do not lock the main FPGA or PCB before the USB, converter and clocking feasibility questions are understood.

## 7. Where documentation belongs

This charter explains **why and what**. It must not become a dumping ground for every data sheet, test or session transcript. [Documentation guide](docs/README.md) defines each document's purpose, ownership, status vocabulary and update rules. [Current status](docs/progress/STATUS.md) is the entry point for every work session. [Session log](docs/progress/SESSION-LOG.md) records historical starting and stopping points. [Decision register](docs/decisions/README.md) records architecture choices and their reasons. The current repository has not been inspected; merge this starter pack with existing files instead of blindly replacing them.

## 8. Current stopping point

We have established the product concept and identified the main technical risks. We have not verified the repository contents, finalized the requirements, completed source research, selected parts, written RTL, designed PCBs or performed measurements as part of this handoff. Earlier conversation calculations and candidate parts are research leads, not evidence of implementation.

**Next action:** begin the requirements and feasibility phase from [STATUS.md](docs/progress/STATUS.md), audit existing repo files, then establish traceable research records and the latency and USB architecture budgets.
