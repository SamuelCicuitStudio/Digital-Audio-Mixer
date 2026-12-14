# Sample clocks and synchronization

[System](FPGA-ARCHITECTURE.md) · [Path budget](../../docs/architecture/LATENCY-BUDGET.md) · [Link](BETTY-LINK-PROTOCOL.md)

The [Phase 5 timing experiment](PHASE-5-RESULTS.md) tests digital acquisition, holdover, timestamp arithmetic and loss. Independent clock hardware still needs qualification.

## Proposed timebase

Select a local low-jitter audio reference in standalone mode. In a chain one elected master originates an epoch and a monotonically increasing sample counter. Compare a recovered reference against a disciplined local oscillator on each follower. Timestamp synchronization frames at ingress and egress in hardware. Estimate propagation and clock offset with periodic exchanges, bound asymmetry, filter frequency error and apply slow corrections. A FIFO absorbs phase uncertainty only. A persistent rate mismatch will exhaust it.

```mermaid
stateDiagram-v2
  [*] --> Muted
  Muted --> Acquire: good reference and valid master
  Acquire --> Armed: frequency and phase within bounds
  Armed --> Running: common future epoch and sample
  Running --> Holdover: reference missing
  Holdover --> Running: same epoch and bounded error
  Holdover --> Muted: timeout or epoch change
  Running --> Muted: invalid clock or master change
```

| Boundary | Proposed mechanism | Test |
| --- | --- | --- |
| Converter clock ↔ processing | Dual-clock sample FIFO, sample counter tags, Gray pointer synchronizers, per-domain synchronous reset release | Sweep relative phase and ppm offset. Prove no duplication or reordering. |
| LINK A/B ↔ core | Independent receive clocks, arrival timestamps and alignment buffers indexed by epoch and sample | Vary branch delays and verify simultaneous playback at every position. |
| NETWORK / USB ↔ core | Separate queues with high/low thresholds, timestamp history and explicit rate feedback | Drift in both directions, unplug and saturate the host path while local recording continues. |
| Linux ↔ core | Handshake for stable multi-bit commands, synchronized single-bit flags and snapshot mailboxes | Interrupt writes and reboot clients during commit. |

Constrain synchronizer placement, Gray bus skew and clock relationships. Review every CDC exception in implementation. Digital simulation cannot prove metastability margins or converter jitter. Verify oscillator and distribution phase noise at ADC and DAC pins across power and temperature before selecting hardware. FPGA PLLs and MMCMs are candidates for internal clocks only pending those measurements.

On clock failure, freeze affected imports for a bounded holdover with a local reference. Invalidate remote audio beyond the alignment bound, ramp affected paths down, re-elect if needed and flush stale samples. Refill and restart on a common future tick. Keep independent local routes alive wherever their clock remains valid. Measure safe holdover, residual skew, ppm correction, acquisition and restart times before freezing thresholds.
