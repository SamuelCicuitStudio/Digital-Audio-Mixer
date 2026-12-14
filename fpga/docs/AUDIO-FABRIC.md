# Programmable audio fabric and mixer

[Architecture](FPGA-ARCHITECTURE.md) · [DSP](DSP-ENGINE.md) · [Group profiles](../../docs/architecture/LINKED-MIXERS.md)

A **port** is a physical connector, a **stream** is a time-indexed source or intermediate value, a **bus** is an accumulation destination and a **host channel** is one entry in a published computer profile. Six units provide 72 selectable FLEX positions and twelve fixed Main outputs. The proposed 192 internal stream IDs are a sizing exercise. Two further assignable outputs are undecided and excluded from all baseline counts.

```mermaid
flowchart LR
  I["Local ADC, LINK, USB, NETWORK, test tone"] --> S["Sample bank and validity"]
  S --> R["Scheduled reads with gain"]
  R --> M["Wide bus accumulators"]
  M --> D["Insert, bypass and return"]
  D --> T["New taps and buses"]
  T --> O["DAC, LINK, USB, NETWORK, monitor, effects"]
  C["Validated inactive route bank"] -->|Commit by epoch and sample| R
```

The [Phase 3 implementation](PHASE-3-RESULTS.md) uses a single frame store with explicit presence bits, sorted jobs, 64 working buses and double-buffered schedules. The following requirements also cover later system integration.

## Proposed data layout

Store a frame bank indexed by stream ID with sample, validity, epoch and frame generation. A compiled job contains source, destination, coefficient index, stage, first/last flags and optional tap or processor reference. Use contiguous jobs per destination and alternate frame banks. A repeated read duplicates a source. Several terms accumulate a mix. A single unity term copies a source. Allocate bandwidth for fan-out, dual reads and producer-to-consumer dependencies. Compare sparse lists with dense tables and port replication before considering a physical 192-way crossbar.

Validate stream bounds, socket direction, insert availability, deadlines and memory capacity. Topologically sort same-frame jobs. Reject a cycle unless an explicitly bounded delay element breaks it and the return has approved gain limits. Reject invalid configurations without changing the live bank. Check version, checksum and generation on a complete shadow update. Publish a new bank at a specified epoch/sample across participating devices or retain the old graph on timeout. Ramp parameters and crossfade aligned routes within a reserved transition budget. Return the applied generation and counters.

An invalid or late source contributes zero, never stale RAM. Keep the other contributors audible. Propagate partial-loss metadata and ramp returning streams after alignment. An invalid destination stays muted. No backpressure from recording, effects or a missing device reaches the local sample clock.

## Mixer behaviours to verify

- Support input and output faders, software grouping of controls, independent mono pan and stereo balance laws. Test constant-power pan and centre gain. Apply DCA coefficients without adding a bus. Combine mute groups explicitly.
- Provide Main L/R, mono and stereo AUX, subgroups and matrices. Compile mix-minus by excluding selected returns. Preserve immutable unit and source IDs when order changes.
- Allow raw and processed recording, pre/post-EQ, pre/post-fader and independent sidechain sends. Assign effects engines and returns by explicit budget.
- Provide internal PFL, AFL, solo-in-place and configurable monitor buses. Audition these on an assigned wired output or recording tap. The physical PHONES jack follows Main L/R. Guard destructive solo-in-place separately from listen-only modes.
- Prove 6/6, arbitrary mixed directions, 12/0 and 0/12 with fixed Main present. Stress 192 IDs with dense and sparse graphs, unavailable sources, maximum fan-out, feedback attempts and mid-stream commits. Freeze only profiles that meet their resource and timing limits.
