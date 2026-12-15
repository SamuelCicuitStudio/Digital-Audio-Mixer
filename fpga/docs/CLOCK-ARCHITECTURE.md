# Sample clocks and synchronization

[System](FPGA-ARCHITECTURE.md) · [Path budget](../../docs/architecture/LATENCY-BUDGET.md) · [Link](BETTY-LINK-PROTOCOL.md)

The [Phase 5 timing experiment](PHASE-5-RESULTS.md) tests digital acquisition, holdover, timestamp arithmetic and loss. Independent clock hardware still needs qualification.

## How fast can BETTY run?

**125 MHz is the design target.** One cycle lasts 8 ns. A signal launched from a register must reach its next timed register before the capture edge, allowing for setup, skew and uncertainty. The slowest of these paths determines the minimum usable period for that domain. A different placement or schedule can change the result.

- **Clock distribution.** [AMD DS181, table 32](https://docs.amd.com/api/khub/documents/iAkxxTOk96ANLJqYf2hgrQ/content#page=36) specifies a 628 MHz global BUFG clock tree limit for the 1.0 V −2 grade. Each memory, multiplier, wire and logic path has its own constraints.
- **First full mixer route.** [ISE reported](../reports/audit/baseline-timing.json) an 11.517 ns minimum core period, equivalent to 86.828 MHz. The 125 MHz target missed by 3.517 ns. [Routing delay](FPGA-RESOURCE-BUDGET.md#where-the-original-route-missed-setup) dominated. This estimate does not establish operation at a lower clock. External delays and asynchronous crossings remain open.
- **Revised design.** Use the [dashboard](FPGA-VALIDATION-REPORT.md#engineering-dashboard) for implementation status. The 6.470 ns [synthesis estimate](../reports/audit/synthesis-T.json) precedes actual routing. The older isolated strip also has a different timing path.

The [paired simulation](../reports/implementation/S028T-regression.json) observed a 616-cycle peak for the full scene transition. The input strips execute in parallel. The count already includes all twelve.

| Audio rate | Core floor for this workload alone | Shortest interval at 125 MHz | Spare core cycles | TDM8 bit clock |
| --- | ---: | ---: | ---: | ---: |
| 48 kHz | 29.568 MHz | 2,604 | 1,988 | 12.288 MHz |
| 96 kHz | 59.136 MHz | 1,302 | 686 | 24.576 MHz |
| 192 kHz | 118.272 MHz | 651 | 35 | 49.152 MHz |

Multiply the peak cycle count by the sample rate to find the processing floor with zero reserve. For the margin use the shortest integer interval, `floor(125,000,000 / rate) − 616`. The core also serves synchronous network byte traffic. The [LINK receive deadlines](BETTY-LINK-PROTOCOL.md#record-deadlines-and-cable-direction) and [NETWORK arbitration](FPGA-INTERFACES.md#computer-audio-contract) assume 125 MHz. Even a slower audio profile cannot simply reduce this clock. Separate the domains and recheck crossings, window positions and queue service if the clock plan changes.

## Proposed timebase

Select a local low-jitter audio reference in standalone mode. In a chain one elected master originates an epoch and a monotonically increasing sample counter. Compare a recovered reference against a disciplined local oscillator on each follower. Timestamp synchronization frames at ingress and egress in hardware. Estimate propagation and clock offset with periodic exchanges, bound asymmetry, filter frequency error and apply slow corrections. A FIFO absorbs phase uncertainty only. A persistent rate mismatch will exhaust it.

### Acquiring a common clock

**Timing proposal** · The line stays muted until the reference is valid and every unit can start at the agreed sample.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Muted"] -->|Valid master and reference| B["Acquire"]
    B -->|Frequency and phase in bounds| C["Armed"]
    C -->|Common epoch and future sample| D["Running"]
```

### When the reference disappears

**Timing proposal** · An invalid clock or a change of master forces mute immediately. Only a bounded error within the same epoch permits resumption.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Running"] --> B["Reference missing"]
    B --> C["Holdover"]
    C --> D["Same epoch<br/>and bounded error"]
    C --> E["Timeout or<br/>epoch change"]
    D --> F["Resume running"]
    E --> G["Return to mute"]
```

### Clock boundaries and tests

| Boundary | Proposed mechanism | Test |
| --- | --- | --- |
| Converter clock ↔ processing | Dual-clock sample FIFO, sample counter tags, Gray pointer synchronizers, per-domain synchronous reset release | Sweep relative phase and ppm offset. Prove no duplication or reordering. |
| LINK A/B ↔ core | Independent receive clocks, arrival timestamps and alignment buffers indexed by epoch and sample | Vary branch delays and verify simultaneous playback at every position. |
| NETWORK / USB ↔ core | Separate queues with high/low thresholds, timestamp history and explicit rate feedback | Drift in both directions, unplug and saturate the host path while local recording continues. |
| Controller ↔ core | Handshake for stable multi-bit commands, synchronized single-bit flags and snapshot mailboxes | Interrupt writes and reboot clients during commit. |

Constrain synchronizer placement, Gray bus skew and clock relationships. Review every CDC exception in implementation. Digital simulation cannot prove metastability margins or converter jitter. Verify oscillator and distribution phase noise at ADC and DAC pins across power and temperature before selecting hardware. FPGA PLLs and MMCMs are candidates for internal clocks only pending those measurements.

On clock failure, freeze affected imports for a bounded holdover with a local reference. Invalidate remote audio beyond the alignment bound, ramp affected paths down, re-elect if needed and flush stale samples. Refill and restart on a common future tick. Keep independent local routes alive wherever their clock remains valid. Measure safe holdover, residual skew, ppm correction, acquisition and restart times before freezing thresholds.

## Clock crossing inventory

The [structural check](../audit/clocks.py) follows the integrated hierarchy before technology mapping. It verifies both bridge clock connections, the common clear on all four FIFOs, 32 Gray pointer bits, six sticky status bits and twelve local reset releases. It checks attributes, direct data connections, target clock, reset, and single use of the first stage. See [results and source hashes](../reports/audit/clocks.json). The serial interfaces use the same bit clock for transmission and reception on each bridge.

| Source and destination | Current behavior | Gate still open |
| --- | --- | --- |
| `clk` and sample tick | Tick is a synchronous enable. No fabric-generated sample clock | Prove the external reference, synchronizer and epoch alignment |
| `adc_clk` and `usb_clk` to/from `clk` | Two 8 × 384-bit queues per bridge. A producer commits a complete frame before the Gray write pointer propagates. The reader sees a combinational head, consumes only on valid and returns its Gray read pointer | Bound data settling to the first possible read and pointer skew to less than the fastest source increment period including uncertainty. Verify no retiming, merging or shift-register substitution after MAP |
| Serial event flags to `clk` | Hardware sets sticky levels, then two stages sample the levels. Multiplicity is lost | Count faults at the source for event rates. A flush can erase a pending flag |
| Reset and detach | Core reset is synchronous at the boundary. The common FIFO clear asserts asynchronously and deasserts through two local edges per domain. A stalled serial side may remain in reset | Check minimum clear pulse, glitch-free role changes, synchronizer placement, recovery and removal with clocks stopped and restarting. Review XST 638 on reset-chain property merging |
| Ethernet RX/TX, LINK A/B | Byte traffic and valids arrive on `clk` in these tests | Each real PHY needs captured clocks, elastic buffering, timestamp compensation and source/destination timing. No asynchronous pad may drive a synchronous byte port |
| Control, heartbeat and attachment | Every control word, strobe and status read uses `clk` | Transfer complete held command blocks with request and acknowledgement. Synchronize external status. Reserve consistent snapshot reads for split counters |
| Memory | No external memory clock in this top | Add a command and response crossing if the controller has a separate UI clock |

The [period constraints](../constraints/ise/system.ucf) contain no timing exceptions. They do not constrain the crossings, board delays, or recovery at a future device pin. Final analysis needs a placed synchronizer report, skew and delay bounds against the selected clocks and a reset-domain review. A simulator cannot quantify metastability risk.

## Frequency offset experiment

Each of two simulators ran [72 cases](../reports/audit/clocks.json) of 65,536 sample ticks. A positive local frequency error advances the measured phase. One timestamp tick represents 8 ns. Both signs of 10, 50, 100 and 200 ppm were tried at each rate. There were two missing heartbeats in succession. The phase input is assumed to have already been corrected for path delay.

| Controller model | Cases remaining in lock out of 24 |
| --- | ---: |
| Current RTL, one trim code per ppm, new phase every sample | 16 |
| Same control with a new reading every 64 samples | 0 |
| External reference model with frequency pre-lock and 64-sample phase updates | 24 |

At +100 ppm and 48 kHz the first model lost lock at sample 41. A stale error keeps driving the integral correction until the next measurement. For the third case, two whole-tick timestamps spaced 4,096 samples apart estimate the initial rate. The model rebases phase while muted and corrects residual phase by 2 ppm per tick every 64 samples. The worst sampled phase was one tick and rounded accumulated displacement stayed at zero samples. Continuous open-loop drift at 100 ppm would move one frame every 10,000 samples. These are event simulations with an ideal actuator. The third model bypasses the trim output while retaining the RTL lock detector. It sets a test target for an external servo. The present hardware has no such actuator. Validate range, slew, jitter, path asymmetry, timestamp quantization and actual FIFO occupancy before accepting linked operation.

## Restart across sample rates

Treat a rate change as a muted restart of one epoch. First drain and isolate the converters, then reset the digital configuration, FIFOs, BP1 generation and grant. Wait for the new clock reference to lock. Regenerate all filter coefficients and time-based controls, translate delays from seconds, resize the scheduling lead, reconfigure the USB stream and reject any unsupported link budget. Load the approved scene, prime the queues, grant new membership and arm one common future sample. Permit a fade only after all members confirm. Terminate the transition muted on an incomplete or contradictory response. Returning to the old rate also requires a fresh epoch.

The [supervisor example](../audit/restart.py) tests all six directed changes. It calculates 12.288 / 24.576 / 49.152 MHz TDM8 clocks, 24 / 48 / 96 samples for a 0.5 ms lead and 1,200 / 2,400 / 4,800 samples for a 25 ms effect. The [event report](../reports/audit/restart.json) has 24 successful sequences, 192 aborted sequences and 5,088 rejected out-of-order, stale or duplicate confirmations. It uses one representative filter profile. Real acknowledgement contents must bind the complete scene, route map, clock generation and membership. The supervisor, clock programming, fade and host restart are still to be integrated.

## Queue behavior with independent clocks

An [inductive check](../reports/audit/fifo-proof.json) evaluates one [frame FIFO](../rtl/synchronization/frame_fifo.v) at its integrated depth of eight frames and width of 384 bits. The same RTL serves both directions on each serial bridge. Each step allows a write clock edge, a read clock edge, both or neither. Push, pop, data and common clear can change independently. A stopped clock can therefore remain stopped for any number of steps. The proof makes no promise of eventual delivery when a clock stops.

The [checker](../audit/fifo_proof.v) starts with common clear and proves that the following conditions survive each step.

- The binary write pointer minus the read pointer, modulo 16, stays between zero and eight. Each local occupancy estimate stays on the safe side of the actual count. A stale estimate can delay an operation.
- A successful push changes only the selected word. A pop advances only from a nonempty queue. With no data available the visible word is zero. Otherwise it is the word at the current read pointer. An attempted write to a full queue or read from an empty queue sets the corresponding flag outside reset.
- Clear discards pending data by resetting both pointers. Each side releases after two local edges. The solver holds reset for an edge coincident with deassertion. Storage can contain arbitrary values before the first accepted write.

Two [reachability checks](../audit/README.md#clock-behavior-and-rate-changes) use one-bit payloads and the same pointer logic. They independently reach a refused ninth write and a simultaneous push and pop while the write pointer wraps from 15 to 0. These supplement the [drifting-clock simulation](../reports/implementation/S025-fifo.json).

This is a binary model with ideal sampling of the previous state on simultaneous edges. Physical skew, reset recovery, metastability and frame settling remain open under [B05](FPGA-ENGINEERING-AUDIT.md#b05).

## Cumulative event crossing

The [counter revision](../reports/audit/diagnostic-clocks.json) adds a local reset release to each bridge and six independent event toggles, for fourteen reset releases overall. A toggle changes on a serial event and remains until the next event. A pair of attributed core registers and an edge detector update a saturating counter. At 125 MHz with a serial clock no faster than 50 MHz, consecutive toggles have at least 2.5 nominal core clock periods between them. Requalify this assumption for any other clock or architecture. Counts across sources are asynchronous. They must never be interpreted as a simultaneous coherent multibit command. Lost core clock, metastability, reset release margins and placement remain physical concerns.
