# BETTY Audio · Windows driver package

Build [BETTY Audio](CMakeLists.txt) independently of BETTY Control. Windows hosts local USB or network audio while the console is closed.

| Component | Purpose | Current boundary |
| --- | --- | --- |
| ASIO frontend | Choose USB or NETWORK in the DAW. | Planned. |
| USB backend | Local UAC2 through FX3. | WASAPI packet and worker tests use simulated endpoints. |
| Ethernet service and virtual soundcard | One NETWORK device for a mixer or a synchronized rack. Keep the audio service running if Control closes. | The [Winsock transport](src/ethernet/session.hpp) binds an explicit peer, maps 72 wire slots to the active patch and silences gaps. The operating system service, clock tracking and virtual endpoint are pending. |
| Common code | Validate [channel counts](src/host.hpp) and [stream lifecycle](src/stream.hpp). | Offline tests. |

## Select and stop a stream

Choose one local serial or an ordered NETWORK group, patch revision, profile, rate and block size. The [stream tests](tests/test_stream.cpp) exercise the selection across 48 and 96 kHz with 32, 64, 128 and 256 frames. These are test cases. Publish only measured buffer sizes.

1. **Stopped**. The operator explicitly starts a new attempt. Reject duplicate IDs, local aggregation, missing revisions or invalid channel counts.
2. **Preparing**. Require an exact format and fresh reports. Check USB device role or the Ethernet service and clock lock. Require AC and group sync on every linked unit. Start delivery only after acknowledgement.
3. **Running**. Keep the rate, serials, FLEX masks, map revision and backend fixed. Ignore stale replies. Check the deadline using a monotonic clock even when reports stop. The app can close without changing the selection.
4. **Draining**. On stop, loss or configuration change, silence affected returns, stop submissions, quiesce the device and discard queued periods. Accept completion only for the same attempt with empty queues. Restart from an explicit choice.

The control service must authenticate the device, bind its serial to the physical interface and supply fresh reports. Tests provide the reports locally. The CLI cannot grant ownership or start recording.

## Windows audio backends

Build from this folder in PowerShell. The normal test command uses real UDP sockets on Windows loopback only. It leaves the machine’s default audio settings alone.

```powershell
.\test.cmd
.\build\betty_audio.exe --help
```

For manual diagnostics, `--list` shows active Windows capture and playback endpoints, including unrelated devices. Use `--probe "endpoint ID"` with one exact ID to query stereo and Universal formats at 48 and 96 kHz. This activates the selected client without starting a stream. The reported periods describe the endpoint. Reported support for either direction still requires a duplex test.

**USB.** The service owns a [Worker](src/usb/worker.hpp), a callback object and the selected device binding. Call `start` with a monotonic deadline. After preparing the endpoints, forward each supervisor report with the worker's attempt number using `post`. Call `stop` to join the worker and retrieve counters. Only one control producer may use this interface. Keep callbacks short and free of blocking operations. The worker runs [WASAPI](src/usb/wasapi.cpp) on one COM thread, requests the [Pro Audio scheduling class](https://learn.microsoft.com/en-us/windows/win32/procthread/multimedia-class-scheduler-service) and reports whether registration succeeded. It checks endpoint ID, direction and the [Windows container ID](https://learn.microsoft.com/en-us/windows/win32/coreaudio/device-properties) against the binding. It rejects an altered period or format, primes silence, and releases both endpoints on error. The buffer tests use doubles for the [capture](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudiocaptureclient-getbuffer) and [render](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudiorenderclient-getbuffer) APIs.

**NETWORK.** Supply the local and gateway IPv4 addresses, generation, first capture tick and logical FLEX block for each serial. [Connected UDP](https://learn.microsoft.com/en-us/windows/win32/api/winsock2/nf-winsock2-connect) filters the source address and port. The [socket](src/ethernet/udp.cpp) uses port 40112 at both ends, nonblocking traffic and DF. Drive receive and playout from the service. Each packet holds one sample for every physical slot. Return scheduling accepts a lead of 1–255 device ticks. The host queues up to 256 captures. This differs from the FPGA buffer depth. The service still needs a disciplined clock, discovery, authentication, loss metrics under load and a real NIC test.

Use the USB or Ethernet backend appropriate to the selected device. The diagnostic program cannot install a driver.

The [WASAPI packet tests](tests/test_wasapi.cpp) check capture and playback with simulated endpoint buffers. A signed driver, DAW callbacks and real device tests remain open.

## Channel order

Universal USB keeps all twelve FLEX positions visible. USB Direct exposes only the active positions to the DAW, in socket order. Both use twelve physical slots per open direction. For example, with FLEX 1–8 recording and 9–12 playing, the first DAW return goes to wire slot 9. Unused returns carry silence. Stereo uses two physical slots and records MAIN L/R. NETWORK Direct follows the ordered FLEX patch.

## What builds today

The Windows x64 build passed 11 standalone checks and 14 with STM32 and FPGA comparisons on 21 December 2026. [Socket tests](tests/test_udp.cpp) use only 127.0.0.1 and 127.0.0.2. [Packet tests](tests/test_wasapi.cpp) and the [worker test](tests/test_usb_worker.cpp) use simulated audio endpoints. No physical recording or measured latency is claimed.

The Windows build verifies USB formats, WASAPI worker behavior, stream lifecycle and UDP loopback. Target hardware validation remains open.

[USB tests](tests/test_usb.cpp) build `betty_usb_test.exe`. Run `test.cmd interop` to compare all 49,152 rate, layout, mask and direction cases against the [STM32 USB planner](../../firmware/stm32/Services/usb_audio.c). The optional comparison builds in `build/interop`. Neither test opens an audio device.

The same optional command checks [1,440 Ethernet packets](../../scripts/software/BETTY-Audio/tests/compare_ethernet.py) against the [FPGA project’s PC peer](../../fpga/reference_models/pc_peer.py). This comparison needs Python 3. It covers 1–72 slots, both directions, both rates and wraparound. It never opens a socket. The [current wire study](../../fpga/docs/PHASE-6-RESULTS.md) sends one sample frame per datagram. At 96 kHz that is 96,000 packets per second per direction. A four-frame queue covers just 41.7 µs. Real NIC scheduling, link timing, buffering and packet loss still require measurements. Configurable channel counts in the test do not change the FPGA’s fixed build profile.

Numbered sockets request [direct-out channels](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/dsspeaker-directout-speaker-configuration). The stereo profile uses left and right. [Windows audio format](https://learn.microsoft.com/en-us/windows/win32/api/mmreg/ns-mmreg-waveformatextensible) requests use 24 valid bits in 32. A [nearby format](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudioclient-isformatsupported) requires a separate decision. A disabled direction has no endpoint.

No installable driver exists yet. Use the [feature and limits table](../../docs/architecture/WINDOWS-AUDIO.md), [FPGA session protocol](../../docs/architecture/HOST-TRANSPORT.md#driver-and-supervisor-contract) and [WDK download guide](../../third_party/windows_development/README.md) for implementation.

[Software projects](../README.md) · [BETTY Control](../BETTY-Control/README.md)
