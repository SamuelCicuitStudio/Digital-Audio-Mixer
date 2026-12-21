# BETTY Audio · Windows driver package

**Native audio package for Windows** · Open [CMakeLists.txt](CMakeLists.txt) in this folder. Run `test.cmd` for the offline x64 build. The intended release is one audio package. Each row below belongs to that package.

| Component | Purpose | Current boundary |
| --- | --- | --- |
| ASIO frontend | Let a professional DAW choose one BETTY device, rate, buffer and transport. | Windows selector, ASIO implementation and distribution rights remain open. |
| USB backend | Local USB audio through STM32 UAC2. Test the Windows class driver and WASAPI first. | [USB format planner](src/usb/format.hpp) builds WASAPI requests and checks exact support. Shared stereo and multichannel require real device tests. |
| Native PCIe driver | Send local audio through an authorised Thunderbolt tunnel directly to the FPGA. | [Frame codec](src/pcie/betty_pcie.h) and synthetic packets exist. KMDF, ACX, actual DMA and signing are pending. |
| Ethernet service and virtual soundcard | One NETWORK device for a mixer or a synchronized rack. Keep the audio service running if Control closes. | The [UDP payload codec](src/ethernet/pcm.hpp) checks the stream generation and sample number, reorders a bounded window and silences gaps. The operating system service, clock tracking and virtual endpoint are pending. |
| Common code | [src/host.hpp](src/host.hpp) validates layouts and packs or unpacks native periods. | [Stream selection](src/stream.hpp) verifies device reports and closes a failed stream without switching transports. Software cannot grant device power or take ownership of a live return. |

## Select and stop a stream

Choose one local serial or an ordered NETWORK group, patch revision, profile, rate and block size. The [stream tests](tests/test_stream.cpp) exercise the selection across 48 and 96 kHz with 32, 64, 128 and 256 frames. These are test cases. Publish only measured buffer sizes.

1. **Stopped**. The operator explicitly starts a new attempt. Reject duplicate IDs, local aggregation, missing revisions or invalid channel counts.
2. **Preparing**. Require matching, unexpired observations from the selected backend. USB requires the device role. NETWORK requires a wired service and, for a rack, AC on every unit and group sync. PCIe requires a verified native power budget, authorized tunnel, SAI stopped, a fresh FPGA offer and both queues posted. A heartbeat can prepare the stream. Wait for the active acknowledgement before delivering audio.
3. **Running**. Keep the rate, serials, FLEX masks, map revision and backend fixed. Ignore stale replies. Check the deadline using a monotonic clock even when reports stop. The app can close without changing the selection.
4. **Draining**. On stop, loss or configuration change, silence affected returns, stop submissions, quiesce the device and discard queued periods. Accept completion only for the same attempt with empty queues. Restart from an explicit choice.

The C++ model consumes simulated reports on a serialized control queue. The next adapter must obtain trusted identity and fresh device grants, enforce deadlines, run real cancellation and drain operations and hand state to the audio callbacks. The model cannot perform those operations itself.

## Channel order

[Channel mapping](src/channel_map.hpp) is shared by the stream tests and Windows USB planner. USB Universal and PCIe preserve socket numbers 1–12 in both directions and disable the unused side. USB Direct and NETWORK list enabled sockets in ascending order within each member. Member order follows the selected serial list. A different gateway must not renumber tracks. A six-unit 8/4 rack maps the ninth capture to unit 2 socket 1 and the 24th playback to unit 6 socket 12. Tests cover 4,096 rack patterns and every native FLEX mask.

## What builds today

[Host tests](tests/test_host.cpp) and [C frame tests](tests/test_frames.c) produce `betty_host_test.exe` and `betty_pcie_test.exe` in the local ignored `build` directory. They check 48 and 96 kHz, all FLEX masks, stable slot numbering, signed PCM, stale tokens, damaged packets and counter wrap. On a discontinuity, stop and establish fresh cursors. Never submit an invalid packet.

[USB tests](tests/test_usb.cpp) build `betty_usb_test.exe`. Run `test.cmd interop` to compare all 49,152 rate, layout, mask and direction cases against the [STM32 USB planner](../../firmware/stm32/Policy/usb_audio.c). The optional comparison builds in `build/interop`. Neither test opens an audio device.

The same optional command checks [1,440 Ethernet packets](tests/compare_ethernet.py) against the [FPGA project’s PC peer](../../fpga/reference_models/pc_peer.py). This comparison needs Python 3. It covers 1–72 slots, both directions, both rates and wraparound. It never opens a socket. The [current wire study](../../fpga/docs/PHASE-6-RESULTS.md) sends one sample frame per datagram. At 96 kHz that is 96,000 packets per second per direction. A four-frame queue covers just 41.7 µs. Real NIC scheduling, link timing, buffering and packet loss still require measurements. Configurable channel counts in the test do not change the FPGA’s fixed build profile.

Numbered sockets request [direct-out channels](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/dsspeaker-directout-speaker-configuration). The stereo profile uses left and right. [Windows audio format](https://learn.microsoft.com/en-us/windows/win32/api/mmreg/ns-mmreg-waveformatextensible) requests use 24 valid bits in 32. A [nearby format](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudioclient-isformatsupported) requires a separate decision. A disabled direction has no endpoint.

No installable driver exists yet. Use the [feature and limits table](../../docs/architecture/WINDOWS-AUDIO.md), [FPGA session protocol](../../docs/architecture/HOST-TRANSPORT.md#driver-and-supervisor-contract) and [WDK download guide](../../third_party/windows_development/README.md) for implementation.

[Software projects](../README.md) · [BETTY Control](../BETTY-Control/README.md)
