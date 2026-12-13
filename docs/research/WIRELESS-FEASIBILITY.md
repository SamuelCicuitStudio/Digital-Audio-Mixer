# FLEX Monitor feasibility review

[Product and interface](../architecture/WIRELESS-MONITORING.md) · [Signal path](../architecture/visuals/28-linked-cue.svg) · [Tests](../validation/TEST-PLAN.md#flex-monitor-validation)

**14 December 2026 · research only.** The first question is whether two development kits can carry a continuous stereo cue with adequate time for protection and recovery. All four parts are candidates. The figures below describe individual parts or calculations. No end-to-end measurement exists. Manufacturer links point to the relevant online tables as reviewed on 14 December 2026. TI references are to SLASFC1A, revised January 2025. Confirm the applicable Nordic datasheet and silicon revisions before freezing any limits.

## Design targets

| Item | Objective to investigate |
| --- | --- |
| Radio | Scheduled proprietary 2.4 GHz link, nominal 4 Mbps PHY |
| Audio | One uncompressed 48 kHz stereo stream. Prefer packed 24-bit PCM. Compare dithered 16-bit PCM for robustness. |
| Analog input to receiver headphone output | 3–5 ms normal, 2–3 ms stretch, 8–15 ms high reliability |
| Coverage | Test 50 m indoors and 100 m outdoors with line of sight. No range guarantee. |
| Receiver | At least 10 h of use, about 40 × 50 × 18 mm with clip, 500–800 mAh cell study |
| Card | About 35 × 25 mm before retention and antenna provisions |

## Manufacturer evidence and open decisions

| Candidate | Published evidence | Still to establish |
| --- | --- | --- |
| Nordic nRF54L15 on TX and RX | [Product brief](https://www.nordicsemi.com/Products/nRF54L15) and [RADIO specification](https://docs.nordicsemi.com/r/bundle/ps_nrf54l15/page/radio.html) list proprietary 4 Mbps operation and EasyDMA. Package maxima are +7 dBm for QFN and +8 dBm for CSP. | Actual performance under simultaneous I²S, DMA, encryption and radio load |
| Nordic nRF21540 front end | [Nordic specifications](https://www.nordicsemi.com/Products/nRF21540) describe adjustable output, GPIO/SPI control and a 13 dB receive gain with 2.7 dB noise figure. [Nordic support](https://devzone.nordicsemi.com/f/nordic-q-a/120301/nrf21540-is-not-compatible-with-nrf54l15/530657) confirms device compatibility with nRF54L15. | Check software support, drive level, RF quality and timing specifically at 4 Mbps. Assess the RX low-noise amplifier separately. |
| TI TAD5212 | TI lists a [stereo DAC and headphone driver](https://www.ti.com/product/TAD5212) with selectable filters. [Datasheet Rev A, section 6.3.7.1.5.3.3](https://www.ti.com/lit/ds/symlink/tad5212.pdf#page=53) gives the 48 kHz ultra-low-latency interpolation data. | Output topology, distortion and power into intended headphone loads, complete conversion delay, limiter location and mute transients |
| Nordic nPM1300 | [PMIC specifications](https://www.nordicsemi.com/Products/nPM1300) cover Li-poly charging, regulated supplies, fuel gauging and USB-C input current limits. | Cell profile, protection, usable energy, thermal behaviour, quiet audio rails, runtime and charging performance |

**Availability snapshot.** Nordic reported [volume production of the nRF54L15](https://devzone.nordicsemi.com/nordic/nordic-blog/b/blog/posts/nrf54l-series-fourth-package-now-in-production-with-more-coming). TI marks [TAD5212 active](https://www.ti.com/product/TAD5212). Distributor listings showed active, stocked [NRF21540-QDAA-R](https://www.digikey.com/en/products/detail/nordic-semiconductor-asa/NRF21540-QDAA-R/13279719) and [NPM1300-QEAA-R](https://www.digikey.com/en/products/detail/nordic-semiconductor-asa/NPM1300-QEAA-R/19722479). Recheck manufacturer lifecycle notices, exact package, lead time and availability before selection. Listings cannot establish long-term supply.

## Can the audio fit?

**Calculation assumptions.** One stereo pair at 48,000 frames/s, tightly packed PCM, 500 µs per packet interval and a 4,000,000 bit/s raw PHY. Each interval has 24 stereo sample pairs. The gross interval holds 250 bytes before any overhead.

| Mode | PCM rate | Audio per interval | Payload airtime | Raw interval left |
| --- | --- | --- | --- | --- |
| 24-bit preferred | 48,000 × 24 × 2 = 2.304 Mbps | 24 × 2 × 3 = 144 B | 144 × 8 / 4 = 288 µs | 212 µs, 106 B equivalent |
| 16-bit dithered | 48,000 × 16 × 2 = 1.536 Mbps | 24 × 2 × 2 = 96 B | 96 × 8 / 4 = 192 µs | 308 µs, 154 B equivalent |

The [MAXLEN field](https://docs.nordicsemi.com/r/bundle/ps_nrf54l15/page/radio.html-register.pcnf1) permits up to 255 payload bytes. The [packet configuration](https://docs.nordicsemi.com/r/bundle/ps_nrf54l15/page/radio.html-concept_hz4_cjl_4r) caps S0, LENGTH, S1 and payload together at 258 bytes. The usable application payload also depends on framing and security. A 255-byte payload alone would already exceed this interval.

A full duplicate of the 24-bit audio would take 576 µs before headers. Measure preamble and address, framing, sequence and timing data, authentication, CRC, startup, turnaround, guard time, synchronization, control traffic and interference recovery. Check the real cost of packing 24-bit samples from padded DMA words. Test sustained throughput before choosing a format.

**Timing still open.** The [Nordic radio timing table](https://docs.nordicsemi.com/r/bundle/ps_nrf54l15/page/_tmp/nrf54l15/autodita/radio/parameters.radio_timing.html) does not establish a complete proprietary 4 Mbps turnaround for this system. Measure both switching directions and channel changes on the chosen revision. Nordic’s [FEM state timings](https://docs.nordicsemi.com/r/bundle/ps_nrf21540/page/chapters/device_control/doc/state_transition_timing.html) give maxima of 17.5 µs from power-down to program state, 10.5 µs from program to TX or RX and 3 µs back to program. Determine which transitions overlap the radio or occur only at startup.

## Latency and clock budget

Measure analog input to the RX headphone jack, including the longest linked route. Keep [local wired latency](../architecture/LATENCY-BUDGET.md) and network playback as separate measurements.

| Segment | Evidence or calculation | Measurement needed |
| --- | --- | --- |
| ADC, 96 kHz FPGA tap, optional LINK hops, conversion to 48 kHz | Proposed path | Group delay per tap, hop count and conversion filter |
| I²S, sample collection and DMA | [I²S specification](https://docs.nordicsemi.com/r/bundle/ps_nrf54l15/page/i2s.html) covers two channels, 16/24/32-bit widths, master and slave modes, clock generation and EasyDMA. Collection takes up to one 0.5 ms interval in this model. | FPGA clock ownership, slot width, exact rate error, buffer boundaries and service jitter |
| Packet processing and radio | 0.288 ms of audio airtime in the preferred case | Queue time, full frame, scheduling variation and recovery before playback deadline |
| RX clock and playout | Independent oscillators can drift. | Check adaptive clock synchronization, occupancy extremes, underflows and minimum stable jitter buffer over hours. |
| DAC to headphones | [TI table 6-36](https://www.ti.com/lit/ds/symlink/tad5212.pdf#page=53) lists 3.2 sample periods over 0–0.325 × sample rate for the ultra-low-latency filter, about 66.7 µs at 48 kHz. | Measure complete DAC, gain, limiter and driver delay and audio quality across the listening band. |

An illustrative first-sample allowance of 0.500 + 0.288 + 0.067 = **0.855 ms** leaves about **2.145 ms** of a 3 ms target for all other stages, including recovery. This is partial arithmetic with no guaranteed timing margin. Compare small packets, deterministic scheduling, hardware DMA, low-delay conversion and interpolation filters. Compare deadline-aware retry, forward error correction, loss concealment and adaptive frequency hopping. Prefer fewer interruptions over a smaller minimum delay.

## RF link and coexistence

[Receiver operation](https://docs.nordicsemi.com/r/bundle/ps_nrf54l15/page/_tmp/nrf54l15/autodita/radio/parameters.receiver_operation.html) gives **−90 dBm typical** for proprietary 4 Mbps with an ideal transmitter using RXADDRESS.ADDR0. Other addresses can degrade sensitivity by 3 dB. Check [revision-specific sensitivity errata](https://docs.nordicsemi.com/r/bundle/errata_nrf54l15_rev1/page/err/nrf54l15/rev1/latest/anomaly_l15_41.html). Use measured packet error rates at the intended packet length to set a usable threshold.

- **Conducted output** in dBm is RF power at the antenna feed. +20 dBm corresponds to 100 mW RF. Treat this as an adjustable test candidate only. Check applicable EIRP limits, duty cycle, antenna gain and certification for each region before use.
- **EIRP** in dBm equals conducted power minus feed loss in dB plus transmit antenna gain in dBi. Estimated received power adds RX antenna gain and subtracts propagation, body, cable, enclosure and polarization losses. Subtract the measured sensitivity threshold and required fade margin to estimate spare margin.
- **Sensitivity** is the input level in dBm at a stated error criterion. **Amplifier gain** is a ratio in dB. A 13 dB LNA gain does not promise 13 dB improvement in system sensitivity. Check noise, overload and blocking.

Illustrative arithmetic assumes unity antennas and free space. At 2.4 GHz, path loss from 20 log₁₀(4πd/λ) with λ ≈ 0.125 m is about 74 dB at 50 m and 80 dB at 100 m. Against −90 dBm, +7 dBm gives 23 and 17 dB of nominal margin. +20 dBm gives 36 and 30 dB. Neither case models an occupied venue. Check belt orientation, body shadow, rack metal, indoor reflections, competing 2.4 GHz devices and USB 3.0 emissions. Compare 5 GHz hotspot control, 2.4 GHz hotspot control and wired Ethernet. Check for RF leakage into microphone preamps at high gain.

## Electrical power and runtime

Use rail voltage × measured current to estimate electrical input in mW, then include regulator losses and duty cycles. Keep peak supply demand separate from the average.

| Reference point | Interpretation |
| --- | --- |
| [nRF54L15](https://www.nordicsemi.com/Products/nRF54L15) lists 3.4 mA RX and 4.8 mA TX at 0 dBm, 3 V supply | Reference radio figures only. Measure the 4 Mbps profile including CPU, clocks and DMA. |
| [nRF21540](https://www.nordicsemi.com/Products/nRF21540) lists 110 mA at +20 dBm, 38 mA at +10 dBm and 2.9 mA in RX | At an assumed 3.0 V, 110 mA would draw 330 mW electrically for this stage alone. Verify supply and operating conditions. |
| [TAD5212 Rev A, page 11](https://www.ti.com/lit/ds/symlink/tad5212.pdf#page=11) lists 16 mA on AVDD for stereo headphone operation at 48 kHz, PLL and MICBIAS off, BCLK 512 × sample rate | Verify current at actual volume, load, clock configuration and supply. Include other rails. |

Ten hours on 500–800 mAh gives an ideal average battery current ceiling of 50–80 mA. With an illustrative 80% usable capacity it drops to 40–64 mA. Measure at the battery, including regulator losses, PMIC, display or LEDs, RF reception, audio, controls and reconnects. Verify actual capacity, thermal margin and fit with the clip. Budget the TX separately in the [mixer power study](POWER.md).
