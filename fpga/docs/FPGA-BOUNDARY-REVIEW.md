# Who can publish audio on BETTY?

[Architecture review](FPGA-ARCHITECTURE-REVIEW.md) · [Clock and memory budgets](FPGA-CLOCK-MEMORY-REVIEW.md) · [Register map](INTEGRATION-INTERFACE.md) · [Concern tracker](FPGA-CONCERNS-TRACKER.md)

**Contract proposal · 15 December 2026** · Consider a six-box show where the clock leader is on stage, the PC is plugged into box 3 and the PA is wired to box 1. Moving the PC should leave the musicians' local monitor mixes running. The timing leader, the computer gateway and the box driving Main are three distinct jobs.

## What each role owns

| Role | Authority and identity | Current evidence and remaining gate |
| --- | --- | --- |
| Timing leader | Provides a common epoch and monotonically increasing sample identity. A stable block ID determines channel numbers independently of cable position. | [Line management](../rtl/betty_link/management/system_group.v) consumes a trusted roster. Discovery, independent clock recovery and topology changes need supervision. |
| PC gateway | One eligible unit supplies full-chain NETWORK. Its USB port simultaneously serves only its own twelve slots. | [Gateway](../rtl/betty_link/management/gateway.v) decides which unit may serve. [The six-box replay](../reports/audit/full-line-Y.json) holds leadership fixed and moves the simulated PC between runs. No physical host participated. |
| Main L/R owner | Publishes the single processed stereo pair to the designated PA outputs. Monitor feeds and recording taps remain independent. | [Main pair study](../experiments/main_pair/README.md) demonstrates a fixed owner in a separate top. The normal top still sums per unit. Live PA transfer remains [B31](FPGA-ENGINEERING-AUDIT.md#b31). |
| Supervisor | Stores the show, validates board identities and capabilities, controls the analog front end and coordinates arming. | The [internal control port](INTEGRATION-INTERFACE.md#commands) operates on the core clock. Firmware, storage, readback and physical interlocks require a board test. |

### Separating routing decisions from audio transfers

**Proposal** · Stage a complete change once. Each consumer authorizes its own work using a small local state register. Test loss of permission at the same edge as every action.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Supervisor<br/>verified roster and scene"] --> B["Stage an epoch and map"]
    B --> C["Arm a future sample"]
    C --> D["NETWORK<br/>local grant"]
    C --> E["LINK A/B<br/>local map"]
    C --> F["Mixer<br/>route bank"]
```

Data may be prepared speculatively. Hold authorization in a small decision close to the consumer. Keep reset, loss of validity and withdrawal higher priority than publication. Define the local action that becomes irreversible. An Ethernet frame already on the wire, a word already shifting to a DAC and a freshly queued sample need different treatment.

## Six interfaces to preserve

| Producer → consumer | Unit of transfer | Acceptance and failure rule |
| --- | --- | --- |
| Controller → core | Existing 16-bit address, 32-bit data, one write pulse and a two-edge status read. Proposed bridge holds a request stable until acknowledged. | Validate a complete block, identities, generation and target sample. A partial or repeated transaction cannot activate an unrelated scene. Capture multiword counters coherently. Never block audio waiting for a UI client. |
| Converters → strips and recorders | Two serial lanes with eight 32-bit slots each. Twelve mono PCM24 signals with a direction mask and freshness. | Gate invalid FLEX slots. Record raw eligible samples before EQ, dynamics, fader and mute. Keep the controlled FLEX ramp and physical protection in force. A stale converter word cannot start a fresh USB recording. |
| DSP → buses → converters | 180 source IDs, fourteen rows and up to 86 weighted terms per pass. Twelve FLEX destinations plus fixed Main L/R. | Use one completed output frame at a tick. Reject incomplete updates. Keep one channel's dynamics independent of its neighbor. Verify previous and next graphs together during a fade. |
| LINK A/B ↔ core | Two simultaneous directions, each with 325 audio bytes and a separate 20-byte grant per tick. Check epoch, generation, sample and presence. | Alignment uses complementary ranks. Late, damaged or stale words cannot become valid. Each adapter must deliver validated data or an erasure within its own deadline. Keep discovery and recovery bounded. |
| NETWORK ↔ PC | Fixed BP1 packet each way per sample with 72 positions, including silent positions. Each carries 24 significant bits in a 32-bit word. | Validate addressing, CRC, lengths, checksums, stream generation, timestamp and current permission. A playback miss produces silence for the affected return. Keep management available on an idle box. |
| USB controller ↔ core | Local TDM bridge with twelve useful positions per direction. The USB device stack and PC buffers live outside this FPGA boundary. | Enable only the eligible local bridge. Withdrawal clears old work. Require fresh samples after a new grant. USB detach must leave autonomous local mixing operational. Test service loss and actual controller feedback separately. |

Use the [sample map](INTEGRATION-INTERFACE.md#sample-map) and [computer interface contract](FPGA-INTERFACES.md) when implementing a future adapter. The 72 positions describe the wire format. A socket assigned as an output cannot simultaneously contribute a microphone recording. A chain slot may carry a return. The PC must honor the direction and source masks.

## Startup and transitions

### Restoring the operator's patch

**Proposed supervisor sequence** · A reset alone leaves six input bits set. Load the operator's eight-input default or a compatible saved mask while the first sample tick is held off.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Inhibit external outputs<br/>phantom off"] --> B["Verify devices and saved scene"]
    B --> C["Load profile before first tick"]
    C --> D["Check mask and readback"]
    D --> E["Acquire clocks and prime audio"]
    E --> F["Arm at a shared sample"]
```

The [boot test](../audit/boot_profile.v) exercises 4,096 masks at three rates in two membership modes. The default request uses `0x0FF` in the mask field. Reset supplies `0x03F`. A request on the first tick can enter the runtime path instead. The controller must verify the accepted summary before enabling external paths. A saved channel label confers no permission to reapply 48 V.

- **Runtime FLEX edit.** Ramp affected sockets to zero, drain, isolate, verify the transaction token, change the physical path, confirm readiness and ramp back up. If confirmation fails, maintain isolation. A partial serial word can outlive the digital inhibit. See [physical containment limits](INTEGRATION-INTERFACE.md#if-a-flex-controller-state-is-corrupted).
- **PC moves from box 3 to box 5.** Withdraw the old grant and invalidate buffered playback. The [gateway logic](../rtl/betty_link/management/gateway.v) inserts seven quiet rounds after withdrawal. It waits for complete empty reports before permitting idle-leader USB fallback. A missing report carries no positive evidence of an empty line. Re-prime before admitting new returns. Confirm one active gateway, continuous local AUX and zero leaked old samples.
- **A packet spans a handoff.** The [X receiver protection](../reports/audit/network-grant-X.json) observes sampled permission. A delayed packet arriving entirely after reconnection can still carry the old identity if the generation is reused. Withdraw, drain and start a fresh generation under the [startup rules](INTEGRATION-INTERFACE.md#commands). Reject stale descriptors at dequeue as well as admission in any new queue design.
- **A map reaches 65,535.** Retain the current legal map. A coordinated restart with a fresh nonzero epoch must precede map 1. Zero represents an inactive map. Keep the 16-bit LINK map, 32-bit NETWORK generation and 8-bit routing generation distinct. [Rollover proof and replay](../reports/audit/map-limit-Y.json).
- **Scene recall during a performance.** Validate every board, strip and route, including the union of active and fading graphs. Release only after authoritative readback. Exclude feedback paths and keep a missing PA owner inhibited. See [scene readiness](FPGA-ENGINEERING-AUDIT.md#b37) and [feedback identity](FPGA-ENGINEERING-AUDIT.md#b36).

## Operator acceptance cases

| Situation | Audible and recorded outcome to check on a future system |
| --- | --- |
| One unit, 8 inputs and 4 monitor outputs | Restore names, trims and routes while muted. Verify four independent AUX mixes, dry recordings and fixed Main. |
| Six inputs and six outputs | Route a DAW return to two monitor mixes at different levels. Moving one send leaves the other send, Main and dry recordings unchanged. Compare [the existing stage tests](FPGA-INTERFACES.md#six-inputs-and-six-aux-outputs). |
| Six boxes, USB and NETWORK together | One logical mixer, one shared Main, local USB and full NETWORK on the serving unit. Explicitly authorize destinations so the same backing track cannot double unintentionally. |
| No host or failed host | Suppress expired returns. Preserve local input processing and monitors wherever the clock and routing remain valid. Report discontinuities to the operator. |
| Cable loss, duplicate leader or PA owner loss | Reject conflicting grants and unsafe imported paths. Re-arm at a future shared sample after the group agrees. Test every leader, gateway and PA position independently. |

These cases define review gates. The [ordinary six-box test](../reports/audit/full-line-Y.json) cannot certify the experimental Main path, seamless handover, converter sound quality, USB enumeration or a DAW driver.
