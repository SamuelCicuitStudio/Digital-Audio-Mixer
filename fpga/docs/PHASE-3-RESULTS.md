# Phase 3 · Scheduled mixing and routing

[Scene compiler and integer oracle](../reference_models/fixed_point/fabric.py) · [FPGA](../rtl/top/betty_fabric.v) · [S024 regression](../reports/implementation/S024.json) · [Live change](../reports/implementation/S024-live.json)

## How a patch becomes a schedule

1. Choose the active FLEX mask. A set bit selects the ADC and inhibits that socket's DAC send. Keep two dedicated Main buses independent. The [local fixture](../tests/vectors/fabric.py) uses IDs 0–11 for raw signals, 12–23 for optional processed returns and 72–73 for playback. These IDs are fixture assignments.
2. Supply available streams and ordered, named buses to `compile_graph`. A source may be a stream or another bus. The compiler visits dependencies first, rejects cycles and emits one sorted list. An empty row becomes a zero-gain term. The control layer owns the map from names to physical outputs and must preserve row identity during a live update.
3. The `console` example compiles linked faders, DCA, mute groups, constant-power mono pan, stereo balance, pre/post sends, group, Main, mono and stereo AUX, matrix, mix-minus, an external key, raw and processed recording and pre/post-EQ taps. A processed return selects an insert. Bypass selects its raw source. PFL and AFL feed the monitor bus. Solo-in-place requires an explicit flag. PHONES remains wired to Main L/R. The example supplies the processor returns as stimuli.
4. Load a complete frame while idle, one signed Q5.27 word per `source_we`. Pulse `start` with its 32-bit frame number. A cleared presence bitmap prevents reading an old sample when a source is absent. Preserve valid contributions, mark partial loss and propagate it through dependent buses. Zero-gain terms ignore missing sources. Stage the next frame upstream while busy. Reset on epoch changes.

## Hardware transaction

Pulse `begin_cfg`. Send one `write_cfg` per 32-bit word. Bits 31–27 are zero, bit 26 ends the row, bits 25–18 select source 0–191 or prior result 192–255. The low 18 bits are a signed gain with 15 fraction bits. `route_table` independently rejects self-reference and forward dependencies. No implicit feedback paths are allowed. The [MAC](../rtl/mixer/bus_mac.v) combines two partial products per term and accumulates at 61 bits, retaining 42 fraction bits through the sum. Round ties to even and saturate once at each bus. An output clip flag describes that bus.

Send `commit` separately with the next 8-bit generation, requested sample and rolling check value (seed 0x42545901, rotate left five then XOR each word). This is an upload error check. Validate the transport independently. The [controller](../rtl/routing/route_table.v) rejects incomplete rows, more than 64 buses, over 1,023 terms, altered bus count after first load, excessive cost and wrong generation. An exact sample match switches banks. Time comparisons use a half-range window. A late request expires and leaves the old schedule active. The upstream controller must supply the intended word count, check availability and coordinate distributed commits.

During a change, compute both graphs against the same source frame and blend each output over 16 frames using weights 1/16 through 16/16. A new upload waits until the old bank is free. There is no duplicate output event. `done` coincides with the last result. An overlapping start or source write faults without interrupting the current mix.

## Measured RTL cycles and limits

One pass costs the term count plus seven clocks per bus. The final output adds two more clocks. Transitions run the old pass then the new pass through step 15. Reserve twice the maximum when admitting arbitrary changes. Each frame also requires input loading and a start edge. The default pass allocation is 480 clocks.

| Fixture | Pass | Worst two identical passes plus output | Interpretation at 125 MHz |
| --- | ---: | ---: | --- |
| All 4,096 local masks with playback and fixed Main | ≤128 | 258 | Fits the shortest 651-clock frame before other work |
| Two dense 192-way sums and two dependent buses | 415 | 832 | Fits 96 kHz with 192 input writes, exceeds 192 kHz |
| One stream feeding 60 buses | 480 | 962 | Maximum admitted default cost |
| 64 buses from one stream | 512 | 1,026 | Separate test with raised limit |
| 192 sources to 32 fully populated buses | 6,368 | 12,738 | Rejected by both storage and cycle limits |

The largest vector transition took 831 clocks, switching from a 415-clock graph to a 414-clock one. At 48/96/192 kHz, 125 MHz provides 2,604/1,302/651 whole clocks. For the local maximum with 14 writes and a start, 2,331/1,029/378 clocks remain before other work. This schedule assumes a working 125 MHz clock. Physical timing and integrated concurrency require Phase 7 evidence.

## Reproduction and scope

Run [preparation](../README.md) and then `bash scripts/verify.sh isim fabric fabric_live` and `bash scripts/verify.sh iverilog fabric fabric_live` from `fpga`. Export via `python scripts/evidence.py fabric build/isim.XXXXXX build/iverilog.XXXXXX build/check.json --study build/fabric_study.json` and repeat with `fabric_live` without the study. Replace directory suffixes with the two actual runs.

21 Python tests passed, including independent physical mask checks. Both simulators verified 57,792 results in 4,130 frames (seed 0xB37A), exact deadlines, saturation, cancellation, missing and muted sources, stale requests, bad digest, generation, feedback, incomplete uploads, overlapping starts and a 481-clock rejection. The [live bench](../simulation/integration/tb_fabric_live.v) verified 128 further results, a concurrent upload, wrap from 0xffffffff to zero and reset in flight. Results apply to the digital transaction boundary. Physical direction switching, fault recovery ramps for returning sources and coordinated multi-unit activation remain separate integration concerns.
