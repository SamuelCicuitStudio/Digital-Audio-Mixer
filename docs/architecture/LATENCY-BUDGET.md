# Local audio latency budget — working model

**Target** · ≤250 µs at 96 kHz from a local analog input to a local analog output. Measure the external wired monitor amplifier, intermodule LINK routes, USB round trips and network soundcard separately. Browser control is outside the audio path.

For a fixed operating profile, RX and TX denote converter framing on the input and output sides of the FPGA.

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

At 96 kHz with 32-bit slots, twelve active local channels use 36.864 Mbit/s in total. A fixed 12 + 12 USB profile uses 73.728 Mbit/s. See the [USB endpoint budget](../decisions/ADR-004.md#payload-and-endpoint-budget) and [network calculations](LINKED-MIXERS.md#first-bandwidth-check). Buffering, scheduling and conversion contribute to host round trips.

## Measurement approach

Measure impulse/step or correlation-based delay with synchronized input/output capture and verify group delay across relevant frequencies. Measure bypass then full agreed DSP load, each output class and sample rate; repeat under USB capture/playback, network activity, CPU reboot and client reconnect. Record actual configuration, instrument uncertainty, latency distribution, worst case, dropouts, clipping, phase differences and intentional-delay exclusions. Link evidence in validation. Long linear-phase FIR and look-ahead algorithms have their own algorithmic delay; do not include them silently in the fast profile.
