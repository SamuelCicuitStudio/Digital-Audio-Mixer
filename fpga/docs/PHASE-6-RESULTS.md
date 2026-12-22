# Phase 6 · Computer Ethernet audio

[Packet and impairment results](../reports/implementation/S027.json) · [72-channel duplex](../reports/implementation/S027-duplex.json) · [RTL top](../rtl/top/betty_network.v)

## Boundary and ownership

The FPGA's test MAC consumes and produces one byte per clock, including seven 55 preamble bytes and d5, the Ethernet body and the four little-endian FCS bytes. Receive valid is contiguous. The external PHY, electrical interface, speed negotiation, conversion to this synchronous byte interface and physical timestamp calibration remain open. The controller owns ARP, addresses, neighbour discovery and ordinary control. Hold profile addresses stable while streaming. Reset the block to change its generation, rate, addresses or width.

The first classifier uses an untagged [IPv4](https://www.rfc-editor.org/rfc/rfc791.html) fixture with no options, DF set, nonzero TTL, [UDP](https://www.rfc-editor.org/rfc/rfc768.html) port 40112 and a mandatory nonzero UDP checksum. Check both Internet checksums including the UDP pseudo-header against the [Python model](../reference_models/ethernet.py) using [one's-complement summation](https://www.rfc-editor.org/rfc/rfc1071.html). Discard audio with invalid addressing, length, fragmentation, generation, rate, layout, FCS, padding or checksum. This is a closed test profile. The general network stack, VLANs and arbitrary payloads are outside this receiver.

## BP version 1 payload

| Byte | Field |
| ---: | --- |
| 0–3 | ASCII BP, version 1, stream 1 capture or 2 playback |
| 4–7 | Profile generation |
| 8–11 | Sequence equal to the low 32 bits of the first sample number |
| 12–19 | First sample number |
| 20–23 | Rate code 0/1/2 for 48/96/192 kHz, channel count, 16-bit frame count |
| 24 onward | Interleaved signed PCM24 in high bits of network-order 32-bit slots |

All integers are big endian. The RTL carries one sample per channel per packet. The [PC test program](../reference_models/pc_peer.py) also supports packing more frames within a 1,472-byte UDP payload. The four-entry FPGA queue accepts only the current and next three sample IDs. A duplicate, past ID or current ID arriving at its playout edge is rejected. A missing frame produces a silent sample and increments the loss counter. The capture stream continues. The selected system profile must supply a deliberate playout offset, slew missing paths in the mixer and provide an appropriate host queue. Four frames do not cover typical OS scheduling delays.

## Scheduling and management

The [transmitter](../rtl/ethernet/mac_tx.v) reserves the next packet for audio as the [packetizer](../rtl/ethernet/pcm_packet.v) calculates checksums. The original fixture used 60–256 byte bodies. The [live mailbox](LIVE-C1.md) now receives up to 1,514 bytes and transmits up to 640 at 48 or 96 kHz. It starts only with more than body length plus 25 clocks available. A non-preemptible transmission can finish before the next audio reservation if the supplied countdown is conservative. A full or oversized management packet is refused and counted. The [receiver](../rtl/ethernet/mac_rx.v) continues validating audio when the management mailbox stalls. A full-size control transfer still needs larger buffering, fragmentation at the application boundary or a switch. There is no guaranteed service for management packets that never fit. The integrated classifier avoids another switch in this fixture. A hardware switch remains worth testing for line-rate large management packets, with explicit measurements of its contention and buffering.

## S027 results

- The first PC run exchanged 256 datagrams per rate between two local sockets. The deterministic sequence and every channel matched. Synthetic ±100 ppm trials over half a second used a two-frame initial fill and a feedback policy adjusting the number of produced frames. The high-water mark stayed at three of four with no lost frames. These runs measure logic and local loopback. They do not establish OS scheduling accuracy, cable latency or ASIO performance.
- The [12-channel fault bench](../simulation/system/tb_network.v) compared each transmitted byte including FCS, all eight captures, seven accepted playback frames and one deliberate silence. A burst reached four buffered packets. Three stale, duplicate or out-of-window requests and four damaged or fragmented packets were rejected. The stalled management queue retained its first ARP body and refused twelve additional arrivals. A queued management transmit waited for its guard interval. First preamble appeared 41 clocks after each capture request.
- The [72-channel stress test](../simulation/system/tb_duplex.v) exercised 24 captures, 24 playback packets and 24 management transmissions across three rates. Audio began at index 160 with tick indexed zero. At 192 kHz, one 366-byte audio transmission and one 72-byte ARP transmission with gaps and checksum preparation fit within 651 clocks. This 72-channel test exercises a transport width and does not imply 72 simultaneous physical inputs plus 72 outputs.
- Both benches passed ISim and Icarus. The tests assume synchronized byte interfaces at 125 MHz. Only a routed integrated profile can establish FPGA timing. A production network stack, independent clocks, host driver and hardware loopback remain untested.

## Reproduce

Run [host preparation](../README.md) and `python fpga/reference_models/pc_peer.py --channels 72 --rate 96000 --frames 128`. Both sockets bind only to 127.0.0.1. From `fpga/` use `bash scripts/verify.sh isim network duplex` and `bash scripts/verify.sh iverilog network duplex`. Export each result with `python scripts/evidence.py NAME build/isim.XXXXXX build/iverilog.XXXXXX build/NAME.json`. Add `--study build/network_study.json` for `network`. The production BETTY Virtual Soundcard and ASIO implementation are separate PC projects.
