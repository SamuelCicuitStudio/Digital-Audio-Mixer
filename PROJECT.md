# BETTY · Project charter

[Handbook](docs/README.md) · [Requirements](docs/REQUIREMENTS.md) · [Roadmap](docs/ROADMAP.md) · [Engineering decisions](docs/decisions/README.md)

## 1. What we are building

A live sound engineer should be able to carry one compact box, patch an event, configure the mix from a browser and continue the show if the computer disconnects. Larger events use up to six identical boxes. One coordinator exposes their combined channels to a computer over Gigabit Ethernet.

## 2. Confirmed direction

- Twelve FLEX sockets per box. Each position accepts one XLR or 6.35 mm TRS connection and has a software-selected direction. The starting split is 6 in and 6 out. Support 12/0 through 0/12.
- Main L/R remains a stereo bus. PHONES and LEVEL monitor that bus locally. Band monitors use wired AUX sends. Two dedicated male XLRs always carry Main L/R.
- One [XC7A200T-2FBG484I](docs/decisions/ADR-003.md) per module owns real-time DSP, routing, metering, sample timing, BETTY-Link and Ethernet audio. There is no external DSP. The controller handles configuration, discovery and shared control for the browser and installed apps on iPad, Android tablets, phones and computers. The local mixer must tolerate a host, browser or management failure.
- The rear WIFI SETUP button on MAIN restores hotspot access independently of a computer. Only an active wired administrator can turn the radio off.
- USB-C provides local High-Speed USB audio with USB network control and service. NETWORK combines system audio and management. Two rear LINK sockets carry deterministic intermodule traffic. One ESP32-C5-MINI-1U-N4 handles [Standalone, Join network, Hybrid or Wired only](docs/decisions/ADR-005.md#wireless-operating-contract) for control, meters and maintenance. Wired audio timing remains independent.
- Design for 24-bit audio at 96 kHz. Target ≤250 µs analog input to local analog output. Measure USB, network and remote routes separately.

### From design to a finished unit

| Deliverable | Evidence before release |
| --- | --- |
| Industrial design and mechanical CAD | [Annotated drawings](docs/architecture/visuals/README.md), STEP, verified openings, tolerances, handle strength, cooling and rack fit |
| Electronics | KiCad sources, BOM, rail budget, converter and clock measurements, protection, EMC and safety reviews |
| FPGA and firmware | Versioned interfaces, repeatable builds, timing closure, routing and recovery tests |
| Controller, browser and apps | Offline discovery, permissions, safe configuration changes, meters, stored scenes and recovery |
| Computer integration | USB descriptors, supported host matrix, BETTY Virtual Soundcard installers, driver licences and measured performance |
| Product documentation | Patch guide, manufacturing and test records, revision labels, service instructions and licence notices |

## 3. Architectural concept

### One BETTY on stage

**Product concept** · A FLEX socket has one role at a time. The house mix always has a separate pair of outputs.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["FLEX inputs<br/>Mic or line"] --> B["Input protection<br/>Preamp and ADC"]
    B --> C["FPGA<br/>Mix and route"]
    C --> D["DAC and line drivers"]
    D --> E["FLEX outputs<br/>Wired AUX"]
    D --> F["Main L/R<br/>PA and PHONES"]
```

### Three ways to connect

**Product concept** · USB carries local audio on the serving unit. NETWORK carries group audio. Rear LINK ports join adjacent mixers.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Local USB host"] <--> B["USB 2.0 HS<br/>UAC2 controller"]
    C["PC soundcard"] <--> D["Gigabit NETWORK<br/>Audio and timing"]
    B <--> E["FPGA audio engine"]
    D <--> E
    E <--> F["LINK A and B<br/>Adjacent mixers"]
```

### Who controls the mixer

**Product concept** · The controller checks changes before sending them to the FPGA. The return path carries meter readings and status.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["PC browser<br/>Management"] <--> C["Control service<br/>Validate settings"]
    B["Phone browser<br/>Wi-Fi hotspot"] <--> C
    C <--> D["FPGA<br/>Settings and meters"]
```

### Analog acquisition

Provide input protection, controlled phantom power for compatible XLR microphones, low-noise gain, conversion and line drive. Isolate inactive circuits. Mute, discharge and verify before changing direction. See [socket changeover](docs/architecture/PRODUCT-CONCEPT.md#changing-direction).

### Real-time audio engine

Budget converters, clock distribution, sample transport, DSP, mixing, buffering and output stages end to end. Isolate PC transports with bounded FIFOs. The audio engine should retain its last validated state through loss of management. See the [timing budget](docs/architecture/LATENCY-BUDGET.md).

### USB audio and ASIO

[ADR-004](docs/decisions/ADR-004.md) limits USB to one unit. Select a High-Speed peripheral with proven isochronous endpoints and clock feedback. Try class drivers first. The proposed PD function is independent of data speed and remains conditional on the internal power budget.

### Ethernet and control

[ADR-010](docs/decisions/ADR-010.md) describes the shared network path. The master may sit at either end or in the middle of a chain. Keep real-time packets independent of controller scheduling. The computer needs a network audio endpoint and stable channel profile. Wi-Fi serves authorized mixer sessions and [updates](docs/architecture/OFFLINE-UPDATES.md). A station can check online. Keep local file and USB drive installation available offline.

## 4. Performance philosophy

Publish measured limits by rate, channel profile, DSP load, cable configuration and host. Rate and payload calculations establish feasibility questions. Acceptance requires recorded tests under simultaneous load and faults.

## 5. What is not yet decided

Select the USB 2.0 controller, Ethernet classification scheme, clock and transport protocols. Confirm simultaneous mixes, channel profiles, driver support, supply capacity, production chassis and thermal limits.

## 6. Development sequence

The [FPGA programme](fpga/docs/FPGA-DEVELOPMENT-ROADMAP.md) comes first. Prove the arithmetic, channel strip, scheduled fabric, interfaces, linked modules and Ethernet path in simulation and implementation. Use the measured requirements to select the other components and resume the [product milestones](docs/ROADMAP.md).

## 7. Where documentation belongs

The [handbook](docs/README.md) connects product needs to research, decisions, source files and evidence.

## 8. Following development

[Current status](docs/progress/STATUS.md) and [development log](docs/progress/SESSION-LOG.md) are public reading material. See the [licence guide](LICENSE) for reuse.
