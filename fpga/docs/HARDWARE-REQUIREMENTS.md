# BETTY hardware requirements

[Phase 9 study](PHASE-9-RESULTS.md) · [Connector and board envelope](../../mechanical/docs/PACKAGING.md) · [Product power](../../docs/research/POWER.md) · [Results](../reports/audit/board.json)

See the [prototype parts per BETTY](FPGA-INTERCONNECT.md#prototype-parts-per-betty) for exact device numbers, quantities and interface assignments.

**Hold final selection.** Retain one XC7A200T-2FBG484I per box. Recheck the provisional 142 × 90 mm PCB envelope after package escape, high-speed routes, isolation and airflow studies. Keep 48 and 96 kHz as separate design cases and 192 kHz as a conditional stress profile. No rate has passed full system timing. The [integrated top](../rtl/top/betty_system.v) still exposes internal buses. The [bank exercise](PHASE-9-RESULTS.md#bank-capacity) assumes additional board adapters.

## Converters

Design for **12 ADC and 14 DAC channels**. In a 12-input scene the two Main outputs remain fixed. In a 12-output scene all twelve FLEX feeds and both Main outputs can be active. Each FLEX has at most one direction at a time. The front 6.35 mm headphone path follows Main L/R through its own level control. This study assumes it shares the Main conversion. The optional engineer receiver needs its own source allocation before adding a DAC or digital path.

| Requirement | Screen for both ends | Verification before approval |
| --- | --- | --- |
| Converter links | Two TDM8 receive and two TDM8 transmit lanes, common frame pulse and bit clock. Signed 24-bit PCM in 32-bit slots, MSB first, one bit after marker. Inputs 0–11. DAC 0–11 FLEX, 12–13 Main, 14–15 zero. | Replay [Phase 4](PHASE-4-RESULTS.md) vectors with actual reset, format, frame offset, lane numbering and clock polarities. TDM4 or I²S requires new top-level lane counts. |
| Clock owner | Disciplined board source distributes converter MCLK and provides or derives BCLK and frame sync. The FPGA is a serial slave. USB is a second synchronous-rate serial peer with a separate crossing. | Check setup and hold in each direction at voltage and temperature corners. Confirm filter modes and exact MCLK ratio for each rate. No converter may silently change the group rate. |
| Latency | Provisional comparison limit of 50 µs each for ADC and DAC at 96 kHz. Together this leaves 118.75 µs local and 116.667 µs remote after modeled digital stages. At 48 kHz only 33.333 µs remote would remain with those same converter delays. | Record filter delay in samples and time **per mode**. Re-budget analog, synchronization and physical link delays from [the measured ledger](../../docs/architecture/LATENCY-BUDGET.md). Measure all paths and inter-channel phase. |
| Noise and distortion | Compare candidates at a provisional 110 dB unweighted dynamic range per converter over 20 Hz–20 kHz, at nominal full scale and each admitted rate. Keep A-weighted specifications separate. | Recalculate from the agreed system noise target, preamp, gain range, line drivers and references. Two independent equal noise powers already cost about 3 dB together. Measure THD+N vs level and frequency, noise, crosstalk and clipping with supplies and radios active. No analog results exist. |
| Mute and direction | Independent hardware output inhibit, defined power-off state, DAC soft mute and explicit external readiness are necessary. | With outputs initially inhibited, verify disconnect, gain/phantom sequencing, residual voltage check, readback, timeout and ramp before any role change. A digital zero cannot disconnect a line driver. See [FLEX protocol](INTEGRATION-INTERFACE.md). |

The latency and noise screens above are proposed engineering allocations. They can reject an unsuitable combination early. Only the [product latency targets](../../docs/architecture/LATENCY-BUDGET.md) govern the full path.

## Rates and audio clock

[Computed sizes](../reports/audit/board.json) are per direction. Decimal MB/s includes full 32-bit containers where applicable.

| Rate | TDM8 BCLK and example 256 Fs MCLK | Controller serial DMA | Local USB PCM | NETWORK wire | One LINK with example overhead |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 48 kHz | 12.288 MHz | 3.072 MB/s | 2.304 MB/s | 145.152 Mb/s | 171.648 Mb/s |
| 96 kHz | 24.576 MHz | 6.144 MB/s | 4.608 MB/s | 290.304 Mb/s | 343.296 Mb/s |
| 192 kHz | 49.152 MHz | 12.288 MB/s | 9.216 MB/s | 580.608 Mb/s | 686.592 Mb/s |

A 24.576 MHz source could instead give 512 / 256 / 128 Fs if all converters accept those ratios. The 44.1 kHz family is outside this profile. Check the generator, distribution, conversion aperture and any PLL noise together. As a screening example, the [sine jitter relation](https://www.analog.com/media/en/training-seminars/tutorials/MT-007.pdf#page=5) gives 7.958 ps RMS total timing error for 120 dB from jitter alone at 20 kHz. Document integration limits, deterministic spurs and measured spectra. This is neither a clock part specification nor a measured noise floor.

Use [clock and drift trials](CLOCK-ARCHITECTURE.md) to qualify a candidate. Characterize monotonic tuning around nominal through ±200 ppm including initial tolerance, drift and temperature. Test step size, slew, phase tracking, lock indication, timestamp age and the measured residual with independent boxes. Coarse and stale feedback failed trials. Preserve local operation on lost reference, expire the remote lease before drift exceeds its buffer, mute invalid returns and reacquire with a fresh epoch. A 100 ppm relative error accumulates one 96 kHz sample in about 104 ms. The holdover timeout must follow the measured residual, usable margin and outage profile. No fixed timeout has been qualified.

## USB controller and supervision

See the [selected platform](../../docs/decisions/ADR-005.md#selected-platform). The STM32H7S3 reaches the 48 and 96 kHz TDM clock requirements on paper. Its slave transmit limit excludes the present 192 kHz TDM8 layout. The MCU, USB firmware and radio are unqualified.

- Require USB 2.0 High-Speed **device** operation, UAC2 isochronous IN and OUT with asynchronous feedback, service isolation and stop/drain/restart. Support both computer choices simultaneously on the serving box. NETWORK is the group endpoint. USB carries local channels only. A secondary cannot expose group USB audio. Preserve independent Type-C PD source negotiation as a proposed charging option.
- Budget two simultaneous TDM8 lanes each way with 16 hardware slots. Validate DMA through a 24.576 MB/s aggregate serial load and a separate 18.432 MB/s USB PCM load at the stress rate. Include copies, packing, descriptors, cache coherency, service and interrupt latency. For 12 channels in 32-bit containers, require peaks of 336 / 624 / 1,200 bytes per 125 µs in each direction. The last needs multiple transactions. Packed PCM24 peaks at 900 bytes there. [Packet arithmetic and limits](FPGA-INTERFACES.md#local-usb-admission).
- Evaluate at least eight peak service intervals in each controller reservoir, 2,688 / 4,992 / 9,600 bytes of PCM per direction plus DMA buffers. This is a comparison size. [Twelve missed intervals caused losses](PHASE-4-RESULTS.md). The eight-frame FPGA queues and the MCU reservoirs use different units. Test realistic stalls, feedback accuracy, host sleep, detach, PD renegotiation and gateway changes on target hosts.
- Require a local supervisor with an independent watchdog, hardware mute authority, power-good inputs, temperature monitoring, switch and phantom readback and a controlled reset state. It may share the USB controller only if a hung host stack cannot defeat the inhibit path. USB disconnect must leave the local mixer available. Validate brownout, stuck commands and lost clock with monitored outputs.

## Management controller and NETWORK

Meet [REQ-WIFI-001–010](../../docs/REQUIREMENTS.md) with a single ESP32-C5-MINI-1U-N4. PG6 may reset the radio alone. Keep that operation independent of mixer clocks and FPGA state. Provide Standalone, Join network, same-channel Hybrid, Wired only, authenticated browser and tablet app clients, peer discovery and access control, session and graph ownership, update integrity, a rollback path and persistent versioned scenes. Require bounded requests, readback, generation checks and a separate local approval path for role changes. No controller wakeup lies in the mixer sample deadline. Stopping management must preserve a known local scene and end dependent remote sessions safely.

For a comparison, a bidirectional 8-bit mailbox running at 125 MHz has a raw shared ceiling of 125 MB/s. The [traffic experiment](FPGA-INTERFACES.md) implies 24.576 MB/s **per direction** for one 256-byte body each 96 kHz sample. Add arbitration, turnaround and queues. At 192 kHz the transmit limit is 80 bytes while reception can accept 256. A 50-tap reader transferring [three 32-bit register words per tap](../rtl/dsp/analysis/meter_bank.v#L34) at 60 Hz adds 36 kB/s before protocol overhead or snapshot retries. Reserve separate space for control bursts and scene upload. Test sustained service, stalls and resets. The current byte mailboxes cannot provide arbitrary Ethernet management frames or bulk updates.

Compare gigabit full-duplex PHYs with a 1.8 V MAC option, independent receive clock, management interface, measured latency and link/fault reporting. A candidate RGMII adapter needs four bits and control on both edges of 125 MHz per direction. Resolve skew once in the PHY, FPGA or PCB for each direction. Check [RGMII setup and hold](https://www.ti.com/lit/an/snla243/snla243.pdf) with trace and clock variation. Provide MDC/MDIO, reset, interrupt and link status. Timestamp at the MAC boundary, measure PHY and FIFO delay, and relate the counter to audio time. The current 125 MHz byte simulations lack the physical RX crossing. Test direct and switched operation on the front NETWORK connector with actual magnetics and cabling.

## LINK A and B

Reserve a simultaneous full-duplex path for **each** rear RJ45. Evaluate CAT5e/CAT6 at 1, 10, 30, 50 and 100 m as test points, including patch joins and interference. Maximum supported length is unknown. Provision isolation and transient protection for the selected physical layer. Check misconnection to NETWORK. The [record and timing sweep](BETTY-LINK-PROTOCOL.md) gives 345 bytes per sample per direction and up to 134 extra byte clocks in one aligned simulation. That 1.072 µs margin includes every additional delay before the tested receive boundary. It is not a cable rating. The comparison in the rate table assumes two Ethernet slots totaling 447 bytes. Actual encapsulation and receive gating must be tested again.

Evaluate the [two rear DP83867IRRGZR PHYs](FPGA-INTERCONNECT.md#rear-link-connections) first. Compare against a separately framed source-synchronous option if needed. The PHYs use the existing RGMII bank reservations. For the alternative, fit duplex data and clock in four cable pairs and draw up a new electrical, coding, skew and isolation budget. Reject an option that fits raw throughput but misses the grant, cannot recover timing or adds unbudgeted samples. Test five hops both ways, split, reconnect, CRC loss, restart and worst phase variation. Require zero undetected corruption, duplicate source owners and stale replay in the injected test set. Collect physical error counts, observation hours and confidence bounds before setting a field reliability claim.

## Optional history

[The memory workload](MEMORY-ARCHITECTURE.md) requires **zero external bytes** for today's dry mixer. Compare an optional single-rank x16 DDR3(L) path only if history or effects justify it. The largest 192 kHz model stores 115,906,560 bytes and moves 76.8 MB/s. An illustrative 256 MiB device at 800 MT/s would use 400 MHz CK, a 128-bit 100 MHz user port and a qualified delay reference. Separate the UI clock, bound refresh and arbitration delays, and test backpressure and calibration failure. The [history experiment](../reports/audit/history.json) does not establish actual service time. Require returns before their assigned sample deadlines and bypass on misses. Keep the source, route and dry path entirely on chip.
