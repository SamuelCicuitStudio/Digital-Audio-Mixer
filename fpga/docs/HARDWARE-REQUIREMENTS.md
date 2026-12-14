# Hardware evidence required before selection

[Confirmed FPGA](FPGA-RESOURCE-BUDGET.md) · [Mechanical study](../../mechanical/PACKAGING.md) · [Power study](../../docs/research/POWER.md)

Only the FPGA target and established product interfaces are fixed here. Existing fit models, connector candidates and electrical studies remain provisional. Keep the 142 × 90 mm board envelope under review until routing and thermal evidence exist. Do not translate the probe's automatically placed pins into a board design.

| Open item | Extract from the validated FPGA before selection |
| --- | --- |
| ADC and DAC | Lane counts at all FLEX extremes plus two Main feeds, clock ratios, alignment, noise and allowed filter group delay |
| USB MCU and supervision | Duplex DMA deadlines, TDM lane count, UAC2 feedback precision, independent fault handling, service and PD interactions |
| Linux processor | Queue throughput and command/telemetry bandwidth, boot, recovery, authentication and update requirements |
| NETWORK PHY | MAC clock and voltage, RGMII timing or alternative, worst packet delay, timestamp location and reset |
| LINK A/B | Two simultaneous paths, pair budget, isolation, cable qualification, per-hop latency and skew |
| Reference clock | Required jitter spectrum, holdover, rate discipline, fan-out, reset and measured phase alignment |
| External memory | Maximum live history, burst rate, contention, refresh stalls, I/O count and isolated failure behaviour |
| Configuration flash | Actual image size, update and recovery images, startup time and configuration mode |
| Board and pins | Bank voltages, configuration pins, differential pairs, clocks, escape, SI/PI, routing layers, test access and full external constraints |
| Power and cooling | Post-route activity and simultaneous workload, startup rails, worst-case PD and phantom load, measured junction and case temperatures, airflow and acoustic noise |

Phase 9 converts these limits into a part comparison, placement and constraints review. Keep board pin locations, final UCF/XDC and production image generation out of the current build. No physical test result exists.
