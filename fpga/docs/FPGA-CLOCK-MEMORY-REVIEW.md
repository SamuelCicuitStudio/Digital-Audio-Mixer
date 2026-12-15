# Clock and memory budgets for a six-box show

[Decision under review](FPGA-ARCHITECTURE-REVIEW.md) · [Interface contracts](FPGA-BOUNDARY-REVIEW.md) · [Clock evidence](CLOCK-ARCHITECTURE.md) · [Memory inventory](MEMORY-ARCHITECTURE.md)

**Engineering study · 15 December 2026** · The most demanding case combines a routing transition, 72-slot full-duplex computer traffic and both rear links. The mixer, Ethernet transmitter and LINK each work in parallel. Each has its own deadline. Spare cycles in one block cannot cover a delay in another.

## Three timing questions

1. Can a register receive valid data by the next edge and keep it stable long enough? The [routed T result](../reports/audit/timing-T.json) fails both checks on the core.
2. How many edges fit between consecutive audio samples? The [system traces](../reports/audit/regression-Y.json) measure the work in cycles with ideal clocks.
3. Do all hops deliver the right sample before publication? The [transport sweep](../reports/audit/transport-U.json) tests a synchronous byte interface. Actual cable, PHY, reference and crossing delays are open.

### Clock ownership today

**Current RTL** · The arrows show transfers between clock domains. RX and TX share a bit clock on each serial bridge. A sample tick is an enable inside the core.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Converter TDM<br/>adc_clk"] <--> B["Two frame FIFOs"]
    C["USB controller TDM<br/>usb_clk"] <--> D["Two frame FIFOs"]
    B <--> E["Core clk<br/>125 MHz target"]
    D <--> E
    E --> F["Mixer and timing"]
    E --> G["NETWORK and LINK<br/>byte interfaces"]
```

The [ISE constraints](../constraints/ise/system.ucf) request 8 ns on the core and 20 ns on each serial group. The 20 ns checks allow a 50 MHz timing target. Actual TDM8 bit clocks for 32-bit slots are 12.288, 24.576 and 49.152 MHz. A controller's USB bus clock is a different interface. None of these constraints chooses a physical oscillator.

### Cycles available to the audio engine

Take the floor of clock frequency divided by sample rate. The figures after the slash are cycles left after the observed 616-cycle peak. They exclude crossing overhead, jitter, oscillator tolerance and any additional processing.

| Candidate processing clock | 48 kHz | 96 kHz | 192 kHz |
| --- | ---: | ---: | ---: |
| 125 MHz | 2,604 / +1,988 | 1,302 / +686 | 651 / +35 |
| 122.88 MHz | 2,560 / +1,944 | 1,280 / +664 | 640 / +24 |
| 100 MHz | 2,083 / +1,467 | 1,041 / +425 | 520 / −96 |
| 62.5 MHz | 1,302 / +686 | 651 / +35 | 325 / −291 |

At 192 kHz the arithmetic floor is 616 × 192,000 = 118.272 MHz. A 122.88 MHz processing domain makes sense to investigate if it follows the audio reference. Its period is about 8.138 ns, gaining only 0.138 ns against the 5.741 ns miss on T. It would need a separate transport clock. The current grant interval occupies phases 464–639 of the 125 MHz schedule.

The twelve input strips run concurrently. Their 199 clocks are already included. The [earlier-capture experiment](EQ-SCHEDULE-STUDY.md) reached 592 clocks with eight bands. It would leave 59 clocks at 125 MHz or 48 at 122.88 MHz. Keep this experiment separate until late edits, interrupted frames and meter publication are rechecked. At six bands the existing capture schedule still peaked at 616.

## Sources and crossings

| Candidate | Benefit | Main risk and test |
| --- | --- | --- |
| One 125 MHz internal domain with local enables | Keeps the existing packet and mixer phase relationships. Best first comparison. | Control distribution remains critical. Inspect routed endpoints and hold on identical inputs. |
| 125 MHz transport and audio-derived 122.88 MHz DSP | Integer audio spacing if both follow the same reference. | Crossings consume part of 24 cycles. Measure complete-frame transfer, latency, overflow, reset and phase tolerance. |
| 125 MHz transport with slower management | Can isolate noncritical UI, discovery and configuration work. | First evaluate an enable or MCU work queue. Never move the withdrawal, heartbeat or packet admission deadline behind a slow poll. |
| Lower DSP clock for a restricted profile | 62.5 MHz can fit the current 96 kHz workload on paper. | Leaves 35 cycles before added overhead and misses 192 kHz. Would need explicit profile negotiation. |

A common reference can supply several related clocks when the clock generator and timing model support the ratios. Separate oscillators or recovered receive clocks can drift independently. Equal nominal rates alone give no phase guarantee. A faster core source would shorten the allowed propagation interval.

- **Standalone.** Qualify a low-jitter converter reference and derive the sample timing from it. Establish clock validity, allow each domain to leave reset synchronously, prefill the paths and release audio at a named sample.
- **Chain.** One timing leader supplies epoch and sample identity. Measure path delay, discipline the followers and re-arm together after loss of lock. Freeze or mute invalid imports. Preserve local paths while their reference remains qualified. Changing the PC attachment must leave timing leadership independent.
- **Serial bridges.** Each direction has eight 384-bit frames, giving 4 × 8 × 384 / 8 = 1,536 raw bytes across both bridges. Verify Gray-pointer placement, skew, data settling and asynchronous clear with clocks stopped and restarted. A cleared FIFO loses history. Reject pre-grant data until fresh input is available.
- **Physical networking.** Treat each PHY RX clock as an independent source until demonstrated otherwise. Capture bytes at that interface. Cross complete validated NETWORK packets or use bounded streaming with a final validity decision for LINK. Timestamp before elastic buffering and account for residence time. Constrain both data and forwarded clocks.
- **Control.** Hold a complete configuration word or block until acknowledged. Cross commands and snapshot replies as transactions. A stopped controller must leave the last valid local mix serviceable.

At a relative offset of 100 ppm, an uncompensated producer gains one frame per 10,000 samples. Even four full frames of usable margin would last only 208 ms at 192 kHz. The [drift study](../reports/audit/clocks.json) retained lock in 16 of 24 current-controller cases with continuous observations and zero of 24 with observations every 64 samples. A separate ideal actuator model succeeded in 24 of 24. Clock recovery remains an independent design risk.

## Front NETWORK memory schedule

### Staged computer capture

**Proposal** · Keep a captured sample set immutable until its last transmitted byte. Build the next bank while the previous bank is being consumed.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Freeze 72 slots and tag"] --> B["Write bank and sum words"]
    B --> C["Complete checksums"]
    C --> D["Check grant and select bank"]
    D --> E["Emit header and payload<br/>one byte per clock"]
    E --> F["Finish CRC and gap, release bank"]
```

Today [pcm_packet](../rtl/ethernet/pcm_packet.v) keeps both a 2,496-bit payload and a shifting checksum copy. [mac_tx](../rtl/ethernet/mac_tx.v) loads a 2,832-bit frame. [mac_rx](../rtl/ethernet/mac_rx.v) shifts another frame. These are logical widths. The mapper can remove constant bits or change storage.

| Proposed TX activity | Cycle allowance at 125 MHz |
| --- | --- |
| Acquire a frozen tag and bank | Tick 0. Keep the original association between the tag and the preceding capture. |
| Stage 24 metadata bytes and 72 padded samples | 78 issues at 32 bits per cycle, cycles 1–78. Sum two 16-bit halves per issue. |
| Fold sums and prepare a 42-byte Ethernet/IP/UDP header | Cycles 79–159 available for pipeline drain, checks, prefetch and arbitration if the present launch is preserved. |
| Audio transmission | Start at 160. Charge 8 preamble bytes, 354 body bytes, 4 FCS bytes and 12 gap clocks. Next nominal slot at 538. |
| Management | An 80-byte body plus 24 clocks of overhead takes 104. At 192 kHz, 651 − 538 − 104 = **9 nominal clocks** before extra arbitration and guard. |

This is a scheduling proposal. The [priority fixture](../simulation/unit/tb_priority.v) exercises a 256-byte request and short 60-byte requests. Its successful launch at 160 does not prove every 80-byte boundary phase. Check the actual top-level countdown, queue grant, first byte and last gap with 79, 80 and 81 bytes, late requests and simultaneous RX. At 48 and 96 kHz a 256-byte body plus overhead leaves 1,786 and 484 nominal clocks respectively.

A streaming build needs a stable source. In [betty_system](../rtl/top/betty_system.v) capture changes shortly after the tick at `delay[5]`. Reading that bus for 78 cycles risks mixing two samples. Keep a snapshot or prepare an inactive bank during the preceding frame and publish it atomically. Charge the source selection and any extra copy in measured timing.

### Storage and port conflicts

| Function | Logical data capacity | Access rule to evaluate |
| --- | ---: | --- |
| Two TX payload banks | 2 × 78 × 4 = 624 bytes | One writer, one reader. Prefetch a word before the first payload byte, then one every four clocks. Hold header, tag, checksums and grant separately. |
| Two RX staging banks | 2 × 72 × 4 = 576 bytes | Pack bytes as they arrive. Publish after length, FCS, BP1, padding, IP, UDP and permission checks. Discard invalid work. |
| Existing playout sample ring | 256 × 72 × 3 = 55,296 bytes | Separate 2,048 bytes of tags and 32 bytes of presence. Reserve simultaneous read and write. Clear validity on withdrawal. |
| Alternative padded sample ring | 256 × 72 × 4 = 73,728 bytes | Adds 18,432 bytes before banking. Reading 72 words sequentially requires prefetch or parallel banks before consumers run. |

At 192 kHz each front direction uses 378 × 8 × 192,000 = 580.608 Mbit/s for audio. Sending 72 words to the ring after validation costs 72 cycles with a one-word port. A packet admitted just before its tick could miss playout. Preserve the [current queue rule](../rtl/ethernet/playout.v) by writing into uncommitted storage during reception and publishing a pointer on validation, or explicitly budget an earlier cutoff. Never overwrite a valid slot with an unverified duplicate. Keep a spare destination, track wraparound and exercise collisions. Staging and pointer exchange are alternative designs. Their memory costs must be evaluated separately.

## Rear LINK and local mixer

Two directions each hold eight entries of 300-bit local delay, 1,800-bit return queue and 1,800-bit history. That is 7,800 logical bytes across both [LINK paths](../rtl/betty_link/forwarding/link_path.v), before their working registers. A bank per group of twelve channels is worth comparing with the current packed form. Preserve rank-zero use of the current sample, simultaneous A/B dispatch, delayed history reads and same-sample bypass. A 72-cycle serial fetch starting on the dispatch edge would miss the current launch.

The synchronous [two-box test](../reports/audit/transport-U.json) allows 134 extra byte clocks, or 1,072 ns, per hop with shared delay. A separately delayed grant reached 147 clocks only with on-time audio. Waiting for another 325 bytes adds 2,600 ns. It exceeds the shared allowance by 1,528 ns before the PHY or cable. Stream into provisional storage and release only after the final integrity check. Include late outer FCS rejection, clock crossing, skew, cable, jitter, grant overlap and link retraining in the [physical budget](FPGA-INTERCONNECT.md#can-the-rear-phys-meet-the-link-deadline).

The [mixer](../rtl/mixer/system_mixer.v) also captures 180 × 24 bits plus presence at phase 8, loads sources during phases 9–188, takes processed data at 230 and starts the matrix at 244. A future banked source reader must provide the first word on time, maintain one word per cycle, and preserve the separate processed writes at 231–242. Budget BRAM ports and first-read delay before replacing the snapshot. Compare mapped memory, occupied slices, control sets and routed delay together. Raw bytes alone cannot decide memory fit.
