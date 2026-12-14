# Phase 4 · Converter and USB-controller PCM

[Serial results](../reports/implementation/S025.json) · [FIFO results](../reports/implementation/S025-fifo.json) · [Controller and service model](../reports/implementation/S025-usb.json)

## Physical boundary

The [serial port](../rtl/audio_interfaces/serial_audio.v) receives BCLK and frame sync. It samples input at rising edges and changes output at falling edges. An I²S left boundary or TDM sync pulse leads transmitted MSB by one rising edge. Receive offset is selectable at elaboration, zero or one bit. I²S uses two slots and checks both word-select halves. TDM uses a one-clock marker. Each slot contains signed PCM24, MSB first, with eight trailing zeros on transmit. The receiver ignores padding. Channel zero occupies the low 24 bits of the parallel frame. Channel index equals lane × slots + slot.

The receiver commits a whole frame at its next marker. A short frame, missing marker or misplaced I²S transition discards that frame. A new marker and one correct interval restore capture. Output starvation loads zero. The [bridge](../rtl/audio_interfaces/audio_bridge.v) uses separate eight-frame FIFOs. A full write drops the arriving frame. An empty read returns silence. Three consecutive missed input ticks flush both queues so a stopped peer cannot return old capture frames. The tick and core timestamp counters continue through peer loss.

For a USB peer, enable only when attached and either standalone or master. Clear both queues on detach or loss of master permission. Select only local sources when wiring the capture bus. Use the frame count, timestamp and FIFO levels for the external MCU feedback loop. Sticky faults from bit 4 down indicate framing, playback overflow, capture starvation, capture overflow and playback starvation. They clear on detach, role disable or reset.

## Checks at S025

| Test | Observations in both Icarus and ISim |
| --- | --- |
| [ADC source and DAC checker](../simulation/models/serial_peer.v) | 108 frames, 1,224 channel transactions. Stereo I²S, inverted four-lane TDM4 with zero receive offset and dual-lane TDM8 with one-bit offset. All audio bits, padding, sign extremes and channel order matched. |
| [Dual-clock FIFO](../simulation/unit/tb_fifo.v) | 40,000 write periods per drift trial. Read periods 19.998 and 20.002 ns against 20 ns. No duplicated, stale or reordered accepted samples. Peak occupancy eight. Seven and ten writes refused, 24 and 19 empty requests respectively including deliberate stalls. Mid-stream asynchronous flush discarded six queued entries in each trial. |
| [USB controller fixture](../simulation/integration/tb_usb_peer.v) | 19 core ticks across frame slips, full queues, stopped clock, three empty reads, detach, reattach, standalone, master and secondary operation. No stale return after flush. |

The serial fixture uses the nominal bit periods for 48, 96 and 192 kHz, with idle gaps for scoreboard and queue service. An initial failure on the second transmitted bit exposed an incorrect load of packed PCM. The corrected transmitter loads the padded, lane-ordered word. No external component timing has been assumed.

The [Python controller model](../tests/vectors/usb_peer.py) runs 16,000 intervals at 8 kHz, ±100 ppm at each audio rate. It models separate MCU queues with eight intervals of storage, half full initially. A fill correction allows one frame per interval. Clean runs lost zero frames. A 12-interval service outage plus a later 2,048-interval feedback outage gave 54/108/216 silent frames and equal capture losses at 48/96/192 kHz. Recovery to target after the service outage took 18/36/72 intervals. These are model choices. USB PHY, descriptors, UAC2 packets, host compatibility, real feedback and PD belong to separate controller validation.

## CDC review

[Frame FIFO](../rtl/synchronization/frame_fifo.v) uses binary local pointers, registered Gray pointers through two synchronizer stages, first-word-visible memory, common asynchronous clear and local synchronous release. Observed fill lags the other side. Sticky remote fault levels cross separately. Hold role and enable inputs stable in the core domain. Synchronize external status before connecting it. Physical sign-off must constrain Gray bus skew and maximum delay, verify shared reset paths, clock stoppage, synchronizer placement, RAM inference, falling-edge BCLK timing and board delays. Simulation does not demonstrate metastability margins or long-term rate agreement.

## Reproduce

Run [host preparation](../README.md), then `bash scripts/verify.sh isim serial fifo usb_peer` and `bash scripts/verify.sh iverilog serial fifo usb_peer` from `fpga/`. Use `python scripts/evidence.py NAME build/isim.XXXXXX build/iverilog.XXXXXX build/NAME.json` with the actual bench names and run directories. Add `--study build/usb_study.json` for `usb_peer`. This phase covers behavioral and RTL simulation. Integration and physical sign-off have separate gates.
