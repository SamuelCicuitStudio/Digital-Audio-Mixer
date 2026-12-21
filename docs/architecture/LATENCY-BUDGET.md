# BETTY audio latency budget

[FPGA architecture](../../fpga/docs/FPGA-ARCHITECTURE.md) · [Clock domains](../../fpga/docs/CLOCK-ARCHITECTURE.md) · [Resource model](../../fpga/docs/FPGA-RESOURCE-BUDGET.md)

**Target** · ≤250 µs at 96 kHz from a local analog input to a local analog output. Measure the external wired monitor amplifier, intermodule LINK routes, USB round trips and network soundcard separately. Browser control is outside the audio path.

For a fixed operating profile, RX and TX denote converter framing on the input and output sides of the FPGA.

`L_total(f) = L_analog_in(f) + L_ADC(f) + L_RX + L_DSP(f) + L_TX + L_DAC(f) + L_analog_out(f)`

Frequency-dependent group delay, fixed sample delays and scheduling phase must be accounted for without double-counting converter/serial timing. Determine worst-case latency over supported modes and measure phase response. Converter datasheet reference points matter.

## Live C1 frame schedule

The [live console](../../fpga/docs/LIVE-C1.md#clock-and-frame-contract) spends one more sample interval than the original mixer on output processing. In the system simulation, matrix completion takes at most 617 clocks including the registered output stage and the preceding output takes 471 clocks in parallel. Count two frame intervals from matrix launch to converter enqueue, 20.83 µs at 96 kHz. FIFO occupancy and converter group delay still require measurement. Avoid counting the parallel jobs again in the sum.

## Illustrative budget at 96 kHz

| Stage | Planning allocation | Evidence |
|---|---:|---|
| Analog input/output circuits and timing margin | 20 µs | Assumption; not a bound |
| ADC | 75 µs | Proposed allocation; select verified mode |
| Input serialization/frame alignment | 10.42 µs | One sample period, assumed |
| FPGA DSP and bus accumulation | 20.83 µs | Two sample periods, assumed |
| Output framing | 10.42 µs | One sample period, assumed |
| DAC | 75 µs | Proposed allocation; select verified mode |
| **Total** | **211.67 µs** | Planning sum, not measured |
| Remaining against 250 µs target | 38.33 µs | Planning headroom only |

Confirm CS5308P and CS4308P group delay in the selected filter modes and identify where each converter measurement starts and ends. The ADC and DAC numbers above are allowances.

## Serial audio and DSP scaling

`T_sample = 1 / Fs`; `BCLK = Fs × slots_per_line × slot_bits`.

| Fs | Sample period | TDM256 theoretical BCLK |
|---|---:|---:|
| 48 kHz | 20.833 µs | 12.288 MHz |
| 96 kHz | 10.417 µs | 24.576 MHz |
| 192 kHz | 5.208 µs | 49.152 MHz |

These are arithmetic results, not proof a specific converter supports every mode. Multiple parallel data lanes may be required. I2S and TDM can both operate sample by sample; serialization and frame alignment still contribute delay.

Illustrative FPGA workload (independent of the connector and USB counts): 64 inputs × 6 biquads × 5 multiplications plus 64 × 32 dense mixing MACs = 3,968 multiplications/MACs per frame, or 380.928 million/s at 96 kHz, excluding dynamics, output EQ, FX, data movement and scheduling. The current [larger stress case](../../fpga/docs/FPGA-RESOURCE-BUDGET.md) compares 100, 125 and 150 MHz using the shortest nominal sample interval at each rate. These are throughput estimates, not an FPGA DSP block count or timing guarantee.

## Local and remote sensitivity

The [calculation script](../../fpga/scripts/budget.py) holds the converter allocations and 20 µs analog/margin fixed and varies four assumed serial and processing frame periods. Actual filter delays depend on converter mode.

| Fs | Illustrative local path | Margin against 250 µs | Average extra time per hop if five hops must fit 300 µs |
| --- | ---: | ---: | ---: |
| 48 kHz | 253.333 µs | −3.333 µs | 9.333 µs |
| 96 kHz | 211.667 µs | 38.333 µs | 17.667 µs |
| 192 kHz | 190.833 µs | 59.167 µs | 21.833 µs |

**Remote target ≤300 µs.** Start with source analog, ADC and receive timing. Add the actual source processing, per-hop serialization, PHY transmit and receive, cable propagation, forwarding, clock crossing and destination alignment. Finish with destination processing, TX, DAC and analog output. Charge any additional processing stages or common alignment buffer against the remaining total before dividing by hop count. Avoid double-counting work already in the local example. Measure direct, intermediate and five-hop paths in both directions. A 96 kHz five-hop route has only 88.333 µs of additional allowance in this model.

The 150 µs local stretch goal cannot fit the present converter allocations plus overhead. Review filter modes and frame scheduling first. Bypass optional insertions on the fast path. Document FIR group delay, lookahead, block processing, intentional delays and wet/dry alignment per profile. [Routed arithmetic timing](../../fpga/docs/FPGA-VALIDATION-REPORT.md) covers internal logic only.

## Phase 1 digital measurement

The [combined DSP lane](../../fpga/docs/PHASE-1-RESULTS.md) took 25 clocks from input acceptance to valid PCM output in simulation. That is 0.200 µs at the routed 125 MHz constraint. It can accept a new sample after 26 clocks. The meter runs independently. Account separately for filter group delay, parallel channels, scheduling and clock crossings. The single-lane experiment does not replace the full FPGA allowance above.

## USB payload (separate path)

At 96 kHz with 32-bit slots, twelve active local channels use 36.864 Mbit/s in total. A fixed 12 + 12 USB profile uses 73.728 Mbit/s. See the [USB endpoint budget](../decisions/ADR-004.md#payload-and-endpoint-budget) and [network calculations](LINKED-MIXERS.md#first-bandwidth-check). Buffering, scheduling and conversion contribute to host round trips.

## Native PCIe target

Use the [same local audio profile](HOST-TRANSPORT.md#fpga-and-clock-work) for an A/B test with UAC2. At 96 kHz a 32-frame period is 0.333 ms and 64 frames take 0.667 ms. Separate conversion, FIFO, DMA, OS, DAW and safety buffering from FPGA DSP. Measure total round trip and dropout rates on identical hardware at matched periods. No measured Thunderbolt latency is available.

## Measurement approach

Measure impulse/step or correlation-based delay with synchronized input/output capture and verify group delay across relevant frequencies. Measure bypass then full agreed DSP load, each output class and sample rate; repeat under USB capture/playback, network activity, CPU reboot and client reconnect. Record actual configuration, instrument uncertainty, latency distribution, worst case, dropouts, clipping, phase differences and intentional-delay exclusions. Link evidence in validation. Long linear-phase FIR and look-ahead algorithms have their own algorithmic delay; do not include them silently in the fast profile.

## Serial impulse and mixer scheduling

The [two simulator reports](../../fpga/reports/audit/latency.json) distinguish internal completion from the sample actually transmitted. [Icarus](../../fpga/audit/impulse.v) marked the same nonzero bit of an impulse at slot 0 of the first input lane and first USB playback lane. With 256 bit clocks per frame it arrived 896 bit clocks later at Main L, 928 at Main R, 960 at FLEX 7 and 992 at FLEX 8. USB capture took 768. These include offsets of 128, 160, 192, 224 and zero bit times respectively. Subtracting the slot offsets gives three complete sample periods in every case. Both bypass settings agree at each rate.

| Rate | Raw Main L | Unity strip Main R | FLEX 7 processed | USB TDM capture | USB TDM to FLEX 8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 48 kHz | 72.92 µs | 75.52 µs | 78.13 µs | 62.50 µs | 80.73 µs |
| 96 kHz | 36.46 µs | 37.76 µs | 39.06 µs | 31.25 µs | 40.36 µs |
| 192 kHz | 18.23 µs | 18.88 µs | 19.53 µs | 15.63 µs | 20.18 µs |

The [parallel test](../../fpga/audit/lanes.v) completes a full 86-term pass at clock 432. The small impulse scene completes at 360. [Six units during a route fade](../../fpga/reports/audit/full-line.json) reach 616. At the assumed 125 MHz these take 3.456, 2.880 and 4.928 µs. A 199-clock strip calculation runs inside that window. The next tick takes the previous completed bank. Do not add computation time to the three-frame observation.

| Rate | Local, slot-normalized | Additional six-unit alignment | Remote estimate | Remaining local / remote budgets |
| --- | ---: | ---: | ---: | ---: |
| 48 kHz | 62.50 µs | 104.17 µs | 166.67 µs | 187.50 / 133.33 µs |
| 96 kHz | 31.25 µs | 52.08 µs | 83.33 µs | 218.75 / 216.67 µs |
| 192 kHz | 15.63 µs | 26.04 µs | 41.67 µs | 234.38 / 258.33 µs |

The last two columns derive from [the aligned line test](../../fpga/docs/PHASE-5-RESULTS.md#alignment-on-a-line) and targets of 250 µs local and 300 µs remote. The 150 µs local stretch leaves 118.75 µs at 96 kHz before analog circuitry, actual converter filters and any additional phase uncertainty. Wire timing across a physical LINK is unmeasured. A hop must fit its reserved receive window to avoid another sample of buffering.

Use the aligned LINK copy for local inputs mixed coherently with remote copies. Keep direct paths for a low-latency local mix. Avoid summing both copies of the same source without aligning them. Equal scheduling does not remove [filter group delay](../../fpga/reports/audio_quality/README.md). Delay only the dry leg of an optional parallel effect by the plugin’s measured latency.

NETWORK capture uses a previous sample bank, with the line delay when grouped. The 366-byte BP1 record takes 2.928 µs on a 1 Gb/s byte interface before the gap. Playout latency depends on the chosen timestamp lead. The [host model](../../fpga/docs/FPGA-INTERFACES.md#queue-sizing-and-pacing) is separate. USB figures above stop at the controller’s PCM boundary. Add the external controller, USB microframe scheduling, OS capture and playback queues, driver block sizes and any DAW or plugin lookahead when measuring a round trip. PC and DAW round trips, external converter delay and the end-to-end analog targets are **not tested**.

The [timing revision replay](../../fpga/reports/audit/latency-T.json) repeated all six impulse cases and 25,344 parallel output checks. The three-frame slot-normalized latency remains unchanged. See [Phase 7](../../fpga/docs/PHASE-7-RESULTS.md) for the distinction between modeled clock frequency and routed timing.

## Playing live through DAW effects

There are two paths to the stage monitor. A local AUX can play the input through BETTY's EQ and dynamics while the DAW records [separate dry tracks](../../fpga/docs/FPGA-INTERFACES.md#recording-dry-tracks-during-a-live-mix). A plug-in insert adds the entire trip through the computer to the sound that reaches the performer. The local 250 µs target does not describe this trip.

### Direct monitor path

**Monitor choice** · The musician hears BETTY’s local AUX while the computer records.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["Mic and ADC"] --> B["BETTY channel"]
    B --> C["Wired AUX output"]
```

### Round trip through a plug-in

**Monitor choice** · Both host buffers and the plug-in contribute to delay. Admit the return only to the mixes that need it.

```mermaid
---
config:
  flowchart:
    curve: step
---
flowchart TB
    A["ADC capture<br/>USB or NETWORK"] --> B["Host input buffer"]
    B --> C["DAW and plug-in"]
    C --> D["Host output buffer"]
    D --> E["Scheduled BETTY playback"]
    E --> F["Assigned AUX output"]
```

### Choosing a monitor path

| What the performer needs | Mix on BETTY | Return from the computer |
| --- | --- | --- |
| Voice with reverb or delay | Keep the voice in the local AUX. Set a separate return level for each AUX and Main. | Send only the effect at 100% wet. Transport latency adds to the onset delay. |
| Amp simulation, tuning or a fully processed insert | Remove the direct copy from the destination that needs the insert. A separate monitor can keep the direct sound. | Route the processed sound once. Check delay with the actual plug-in and project. |
| Parallel processing that must stay aligned | Measure the path difference and compensate the earlier leg where feasible. | Blending a delayed copy with its original can cause comb filtering. |

A proposed return patch uses USB playback 11 and 12 for stereo reverb on one unit. These are digital playback slots. They do not consume two extra FLEX sockets. Select NETWORK returns instead for a group. Do not feed the return back into its own DAW send. Reserve a local fallback mix for loss of the computer. Automatic, level-matched recovery still needs implementation and testing.

### Budget before the first bench test

One input block and one output block of N samples each take `2000 × N / Fs` milliseconds in a simple two-buffer model. Actual driver buffering can differ. [Ableton's latency guide](https://help.ableton.com/hc/en-us/articles/360010545559-How-Latency-Works) covers driver, buffer and device delays. [Steinberg's monitoring guide](https://www.steinberg.help/r/cubase-artist/15.0/en/cubase_nuendo/topics/recording/recording_monitoring_via_cubase_t.html) describes how plug-in compensation can increase monitoring delay.

| Samples per block | Both blocks at 48 kHz | Both blocks at 96 kHz | At 96 kHz with 5 ms of plug-in lookahead |
| ---: | ---: | ---: | ---: |
| 32 | 1.33 ms | 0.67 ms | 5.67 ms |
| 64 | 2.67 ms | 1.33 ms | 6.33 ms |
| 128 | 5.33 ms | 2.67 ms | 7.67 ms |
| 256 | 10.67 ms | 5.33 ms | 10.33 ms |

The table excludes converters, FPGA paths, transport scheduling and any additional driver, safety or compensation buffers. Do not add the table to a driver's complete round-trip figure. Identify overlapping queues first. A faster link cannot remove a plug-in's own lookahead.

- **USB local.** Start with 96 kHz and 64 samples, then test 32 and 128 at both rates. The simulated 31.25 µs capture and 40.36 µs return to FLEX 8 at 96 kHz only describe the two serial paths on the FPGA. The external controller and host are absent. Size the controller for missed service intervals without keeping every available buffer full during normal operation.
- **NETWORK group.** The [72-channel sender model](../../fpga/reports/audit/host-model.json) at 96 kHz gave 162 late packets in 32,768 with 64 samples of playout lead and zero in the same length trial with 128 samples of lead. The leads are 0.67 and 1.33 ms. The second case uses a 256-frame ring. Lead is distinct from ring capacity and from a DAW block. The injected 0.8 ms stalls and ±40 µs variation are [model inputs](../../fpga/docs/FPGA-INTERFACES.md#queue-sizing-and-pacing). A physical network, OS and DAW can behave differently.

### Measure the delay a performer hears

1. Split a known test signal between a reference recorder and a BETTY input. Record the reference and the line-level AUX output together on the same independent clock. Calibrate the channel skew first. Keep latency compensation in the recording software from moving the two waveforms.
2. Measure the local route, then the DAW route with the local send off and no plug-ins loaded. Repeat with the intended live processing. For reverb, measure effect onset separately from a dry pass-through. Compare elapsed samples on the reference recorder and convert using its rate.
3. Repeat under full simultaneous multitrack recording, playback and control traffic. Compare USB and direct Ethernet on one unit first. Repeat NETWORK across six units with the PC near and far from the monitored input and output. Keep sample rates, block sizes and plug-in settings comparable.
4. Record the interface, host, driver, session load, channel count, block size, timestamps, queue levels, median, 99th percentile, maximum delay, late packets and audible gaps. Interrupt and restore service to verify the local mix survives. A stable block size under show load matters more than the smallest setting that starts.

No physical DAW round-trip figures are available yet.
