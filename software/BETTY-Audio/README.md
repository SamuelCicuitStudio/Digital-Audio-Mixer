# BETTY Audio · Windows driver package

**Native audio package for Windows** · Open [CMakeLists.txt](CMakeLists.txt) in this folder. Run `test.cmd` for the offline x64 build. The intended release is one audio package. Each row below belongs to that package.

| Component | Purpose | Current boundary |
| --- | --- | --- |
| ASIO frontend | Let a professional DAW choose one BETTY device, rate, buffer and transport. | Windows selector, ASIO implementation and distribution rights remain open. |
| USB backend | Local USB audio through STM32 UAC2. Test the Windows class driver and WASAPI first. | The [Windows audio worker](src/usb/worker.cpp) opens exact exclusive formats on approved endpoints. The [diagnostic tool](src/usb/inspect.cpp) can query both modes. Live identity, grants and hardware tests are pending. |
| Native PCIe driver | Send local audio through an authorised Thunderbolt tunnel directly to the FPGA. | The [period adapter](src/pcie/periods.hpp) packs DAW blocks. The [transfer queue](src/pcie/transfers.hpp) retires asynchronous requests, orders capture packets and blocks stale callbacks. KMDF, ACX, actual DMA and signing are pending. |
| Ethernet service and virtual soundcard | One NETWORK device for a mixer or a synchronized rack. Keep the audio service running if Control closes. | The [Winsock transport](src/ethernet/session.hpp) binds an explicit peer, maps 72 wire slots to the active patch and silences gaps. The operating system service, clock tracking and virtual endpoint are pending. |
| Common code | [src/host.hpp](src/host.hpp) validates layouts and packs or unpacks native periods. | [Stream selection](src/stream.hpp) verifies device reports and closes a failed stream without switching transports. Software cannot grant device power or take ownership of a live return. |

## Select and stop a stream

Choose one local serial or an ordered NETWORK group, patch revision, profile, rate and block size. The [stream tests](tests/test_stream.cpp) exercise the selection across 48 and 96 kHz with 32, 64, 128 and 256 frames. These are test cases. Publish only measured buffer sizes.

1. **Stopped**. The operator explicitly starts a new attempt. Reject duplicate IDs, local aggregation, missing revisions or invalid channel counts.
2. **Preparing**. Require matching, unexpired observations from the selected backend. USB requires the device role. NETWORK requires a wired service and, for a rack, AC on every unit and group sync. PCIe requires local AC, a verified native power budget, authorized tunnel, SAI stopped, a fresh FPGA offer and both queues posted. A heartbeat can prepare the stream. Wait for the active acknowledgement before delivering audio.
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

**Native PCIe.** Post both DMA queues before acknowledging an approved session. The adapter supplies a silent 32-frame prefill, waits for active readback, and groups 1, 2, 4 or 8 periods per DAW block. A missing refresh stops delivery after 15 ms on the host. The FPGA watchdog expires at 20 ms. Service the lease independently of the UI. The kernel component must submit the token, process completions and confirm queues have drained. No BAR or device address is exposed by this library.

**DAW buffers.** On the serialized audio worker, call `submit_planar` once per playback block and `next` for each 32-frame transfer. Use `accept_planar` for each capture completion. Bind each view to the current attempt and pass a separate signed 32-bit channel buffer for each requested FLEX position. Each buffer spans exactly the selected block size. Use an empty channel for an omitted slot. Playback drops the low eight bits. Capture restores the 24 bits at full scale and returns the first mixer frame on a counter extended across 32-bit rollover within this session. The starting high word is unknown.

Only `ready` authorizes delivery. On `more` wait for the remaining packets. A damaged final packet or expired grant silences the whole pending block. Reject a stale attempt or mismatched view without publishing its data. The adapter never retains the DAW pointers. The [period tests](tests/test_periods.cpp) exercise the real conversion with one RTL capture and synthetic streams at both rates. Driver installation, DMA and DAW callbacks still require OS integration.

The [PCIe test](tests/test_periods.cpp) reads [512 captured AXI beats](tests/pcie-v1.txt) from the [RTL bench](../../fpga/simulation/live/tb_pcie.v). Regenerate with `bash fpga/scripts/pcie.sh` from the repository root after building the endpoint IP and test vectors. Compare `fpga/build/native/pcie-v1.txt` to the checked-in fixture. Investigate any change before accepting it. The 96 kHz trace has 2,048 bytes per direction. Separate synthetic tests cover both rates.

The [supervisor test](tests/test_supervisor.cpp) replays [five SPI, token and BAR observations](tests/pcie-grants.txt) through the STM32 policy and Windows audio code together. The host requires a matching supervisor session. The last observation contains an underrun while the endpoint still reports active. The driver must withhold its heartbeat and stop delivery immediately. Compare both trace files after rerunning the bench. A separate run drops local AC while the simulated mixer still reports adequate power and an active endpoint. The supervisor withdraws PCIe and the host drains its queues. USB-only operation cannot start native audio. These inputs are simulated.

## Native transfer lifetime

Use one [Transfers](src/pcie/transfers.hpp) instance on the serialized Windows audio worker. Driver descriptor readiness and a valid STM32 grant are prerequisites. The object has eight outstanding period slots in each direction. Each 32-frame packet holds 2,048 bytes. Driver buffers remain with the driver.

1. Call `begin`, then `observe` for each current device report. Stop immediately if the heartbeat write fails or the supervisor withdraws the grant. Poll with the same monotonic millisecond clock even when no packets arrive. Set transfer deadlines from the negotiated service window. Test deadlines are synthetic.
2. Call `capture` or `playback` to obtain a ticket and retain it with the OS request. The first playback during preparation is silent. Submit DAW samples only after active acknowledgement. A full queue returns `busy` without consuming the next frame.
3. Return every issued ticket once through `played` or `recorded`, including submission failures and cancellations. Pass the actual byte count. Complete captures are copied before the driver recycles their buffers. Call `read` in a loop until `more` and publish only `ready` blocks. On a fault, silence the endpoint and stop. Stale completions cannot retire a new request.
4. Stop submissions and cancel outstanding transfers before calling `drained`. Both a hardware-idle acknowledgement and zero outstanding tickets are required. An OS driver must enforce the hardware part of this contract.

The [transfer tests](tests/test_transfers.cpp) use the captured RTL packet plus synthetic completions in reverse order, repeated slot reuse, late callbacks, failed requests, timeout and restart. The [supervisor replay](tests/test_supervisor.cpp) revokes playback with requests still outstanding. These tests use ordinary memory. The OS driver still has to allocate buffers and execute DMA.

## Channel order

[Channel mapping](src/channel_map.hpp) is shared by the stream tests and Windows USB planner. USB Universal and PCIe preserve socket numbers 1–12 in both directions and disable the unused side. USB Direct and NETWORK list enabled sockets in ascending order within each member. Member order follows the selected serial list. A different gateway must not renumber tracks. A six-unit 8/4 rack maps the ninth capture to unit 2 socket 1 and the 24th playback to unit 6 socket 12. Tests cover 4,096 rack patterns and every native FLEX mask.

## What builds today

The Windows x64 build passed 11 standalone checks and 14 with STM32 and FPGA comparisons on 21 December 2026. [Socket tests](tests/test_udp.cpp) use only 127.0.0.1 and 127.0.0.2. [Packet tests](tests/test_wasapi.cpp) and the [worker test](tests/test_usb_worker.cpp) use simulated audio endpoints. No physical recording or measured latency is claimed.

[Host tests](tests/test_host.cpp) and [C frame tests](tests/test_frames.c) produce `betty_host_test.exe` and `betty_pcie_test.exe` in the local ignored `build` directory. They check 48 and 96 kHz, all FLEX masks, stable slot numbering, signed PCM, stale tokens, damaged packets and counter wrap. On a discontinuity, stop and establish fresh cursors. Never submit an invalid packet.

[USB tests](tests/test_usb.cpp) build `betty_usb_test.exe`. Run `test.cmd interop` to compare all 49,152 rate, layout, mask and direction cases against the [STM32 USB planner](../../firmware/stm32/Policy/usb_audio.c). The optional comparison builds in `build/interop`. Neither test opens an audio device.

The same optional command checks [1,440 Ethernet packets](tests/compare_ethernet.py) against the [FPGA project’s PC peer](../../fpga/reference_models/pc_peer.py). This comparison needs Python 3. It covers 1–72 slots, both directions, both rates and wraparound. It never opens a socket. The [current wire study](../../fpga/docs/PHASE-6-RESULTS.md) sends one sample frame per datagram. At 96 kHz that is 96,000 packets per second per direction. A four-frame queue covers just 41.7 µs. Real NIC scheduling, link timing, buffering and packet loss still require measurements. Configurable channel counts in the test do not change the FPGA’s fixed build profile.

Numbered sockets request [direct-out channels](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/dsspeaker-directout-speaker-configuration). The stereo profile uses left and right. [Windows audio format](https://learn.microsoft.com/en-us/windows/win32/api/mmreg/ns-mmreg-waveformatextensible) requests use 24 valid bits in 32. A [nearby format](https://learn.microsoft.com/en-us/windows/win32/api/audioclient/nf-audioclient-iaudioclient-isformatsupported) requires a separate decision. A disabled direction has no endpoint.

No installable driver exists yet. Use the [feature and limits table](../../docs/architecture/WINDOWS-AUDIO.md), [FPGA session protocol](../../docs/architecture/HOST-TRANSPORT.md#driver-and-supervisor-contract) and [WDK download guide](../../third_party/windows_development/README.md) for implementation.

[Software projects](../README.md) · [BETTY Control](../BETTY-Control/README.md)
