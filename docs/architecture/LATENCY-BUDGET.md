# Local audio latency budget — working model

**Preliminary objective.** Target below 0.25 ms at 96 kHz from a local microphone input to a physical AUX or main output. For a musician’s wired in-ear feed, the local measurement ends at the AUX line output. Measure the external amplifier, linked paths, USB round trips, Wi-Fi Main playback and the optional [FLEX Monitor path](../research/WIRELESS-FEASIBILITY.md#latency-and-clock-budget) separately.

For a fixed operating profile:

`L_total(f) = L_analog_in(f) + L_ADC(f) + L_RX + L_DSP(f) + L_TX + L_DAC(f) + L_analog_out(f)`

Frequency-dependent group delay, fixed sample delays and scheduling phase must be accounted for without double-counting converter/serial timing. Determine worst-case latency over supported modes and measure phase response. Converter datasheet reference points matter.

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

Previous discussions identified AK5578 and AK4458 short-delay modes as possible candidates; verify exact datasheet revision, mode/rate support and measurement reference before using any numerical device delays. A 150 µs stretch goal requires a tighter verified budget.

## Serial audio and DSP scaling

`T_sample = 1 / Fs`; `BCLK = Fs × slots_per_line × slot_bits`.

| Fs | Sample period | TDM256 theoretical BCLK |
|---|---:|---:|
| 48 kHz | 20.833 µs | 12.288 MHz |
| 96 kHz | 10.417 µs | 24.576 MHz |
| 192 kHz | 5.208 µs | 49.152 MHz |

These are arithmetic results, not proof a specific converter supports every mode. Multiple parallel data lanes may be required. I2S and TDM can both operate sample by sample; serialization and frame alignment still contribute delay.

Illustrative FPGA workload (independent of the connector and USB counts): 64 inputs × 6 biquads × 5 multiplications plus 64 × 32 dense mixing MACs = 3,968 multiplications/MACs per frame, or 380.928 million/s at 96 kHz, excluding dynamics, output EQ, FX, data movement and scheduling. At 200 MHz, about 2,083 core cycles/frame are available at 96 kHz. These are throughput estimates, not an FPGA DSP block count or timing guarantee.

## USB payload (separate path)

For N input and M output channels using W bytes/sample: `(N + M) × Fs × W` bytes/s aggregate. The candidate 96×96 mode at 96 kHz with 4-byte slots totals 73.728 MB/s (589.824 Mbit/s). At 192 kHz the same count would total 147.456 MB/s (1,179.648 Mbit/s). Optional 192 kHz operation may require fewer channels. Endpoint, packet overhead, clock feedback and driver scheduling must be verified separately. USB3 link speed does not imply low round-trip latency.

## Measurement approach

Measure impulse/step or correlation-based delay with synchronized input/output capture and verify group delay across relevant frequencies. Measure bypass then full agreed DSP load, each output class and sample rate; repeat under USB capture/playback, network activity, CPU reboot and client reconnect. Record actual configuration, instrument uncertainty, latency distribution, worst case, dropouts, clipping, phase differences and intentional-delay exclusions. Link evidence in validation. Long linear-phase FIR and look-ahead algorithms have their own algorithmic delay; do not include them silently in the fast profile.
