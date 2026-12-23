# FX3 · COMPUTER audio

The CYUSB3014-BZXI target moves USB audio between COMPUTER and the FPGA. Mixer sessions use Wi-Fi and NETWORK. HOST belongs to the STM32. See the [MAIN interface contract](../../hardware/docs/USB-REVIEW.md) and [package pin map](../../hardware/controller/fx3-package.csv).

## Build the portable packet tests

```sh
cmake -S firmware/fx3 -B fpga/build/fx3-codec
cmake --build fpga/build/fx3-codec --parallel 1
ctest --test-dir fpga/build/fx3-codec --output-on-failure
```

[stream.c](stream.c) handles one 125 µs service interval. Start with a zeroed stream. Select 2 or 12 channels at 48 or 96 kHz. Each USB sample carries signed PCM in the upper 24 bits of a little-endian 32-bit slot. Zero the low byte. Stereo uses slots 1 and 2. Disabled slots remain silent. At 96 kHz the 12-channel nominal packet contains 576 bytes per direction. Reserve 624 bytes for the extra frame. Stop and flush before reconfiguration.

### Servicing a stream

Call [fx_period_service](period.c) once per 125 µs interval from one serialized owner. Supply independent input and output buffers. Always collect FPGA timing data, including during playback alone. The first feedback value is nominal. The next measurement uses 128 continuous intervals. The endpoint sends the latest value every eight intervals. Hardware must still establish the relationship between USB service intervals and FPGA samples.

A missing playback packet inserts silence for the observed number of samples and increments the underrun count. A malformed packet, discontinuity or insufficient output space invalidates both output lengths and drops clock qualification. Stop ONLINE, flush the queues and reset the service state before restarting. The [service tests](test_period.c) cover both rates, both profiles, one-way streams, wraparound and recovery boundaries. The SDK image exercises the service on synthetic data with the USB link disabled.

## Cross-compile the packet library

Use Arm GNU for the ARM926EJ-S. From the repository root run the following commands with CMake and Ninja on PATH.

```sh
cmake -G Ninja -S firmware/fx3 -B fpga/build/fx3-arm -DCMAKE_TOOLCHAIN_FILE=arm926.cmake -DCMAKE_BUILD_TYPE=MinSizeRel
cmake --build fpga/build/fx3-arm --parallel 1
arm-none-eabi-readelf -A fpga/build/fx3-arm/libfx3_stream.a
```

Check the ARM926EJ-S attribute. The static library contains no startup, USB stack or GPIF configuration. For device work use the [Infineon Windows SDK 1.3.5](https://softwaretools.infineon.com/tools/com.ifx.tb.tool.ezusbfx3sdk) including GPIF II Designer. Keep the installer and vendor binaries outside Git. Verify the firmware headers, release libraries, startup, linker script and elf2img before producing an image.

## Build the Windows SDK engineering image

Install the SDK with ARM GCC. Put Ninja, CMake and Python 3 on PATH. Run in PowerShell from the repository root.

```powershell
$sdk = 'C:\Program Files (x86)\Cypress\EZ-USB FX3 SDK\1.3'
$env:PATH = "$sdk\ARM GCC\bin;$env:PATH"
cmake -G Ninja -S firmware/fx3 -B fpga/build/fx3-device "-DCMAKE_TOOLCHAIN_FILE=$((Resolve-Path firmware/fx3/arm926.cmake).Path)" "-DFX3_SDK=$sdk" -DCMAKE_BUILD_TYPE=MinSizeRel
cmake --build fpga/build/fx3-device --parallel 1
python -B scripts/firmware/fx3/check_image.py fpga/build/fx3-device/betty_fx3_check.img
```

The build links the SDK startup and ThreadX, then checks the image header, sections, entry point and checksum. Before entering the kernel, [device.c](device.c) selects the 16-bit GPIF layout with SPI on GPIO53–56. Status 0xE3 indicates an I/O matrix configuration error. The worker exercises packets, configuration descriptors, a clock query and synthetic clock measurements. USB and GPIF streaming remain disabled. Do not flash this engineering image. The bundled newlib emits wide-character ABI warnings. The worker uses no wide characters.

## SPI boot on MAIN

[U97 and its strap circuit](../../hardware/docs/USB-REVIEW.md#u97-boot-flash-and-recovery) provide one ROM boot address. The SDK engineering image uses control byte 0x1C. During boot the 19.2 MHz Y5 reference gives a nominal 19.2 MHz SPI read clock at this setting. The later 50.4 MHz GPIF clock belongs to the running application. The build checks the STM32 staging ceiling, executable control bits, SPI speed encoding, alignment, overlap and checksum. These checks do not authorize installation. Physical USB recovery, signed programming and rollback remain open.

## DMA ownership and recovery

[The bridge worker](bridge.c) opens a capture channel and a playback channel before starting the GPIF state machine. The [SDK implementation](gpif.c) uses 32 capture buffers of 48 bytes and four playback buffers of 624 bytes. That reserves 4,032 payload bytes before descriptor overhead and alignment. Each capture transaction returns one complete twelve-slot frame. A playback commit carries only the bytes for that USB interval. Capture continues during playback-only operation to measure the mixer clock.

One serialized worker must supply a measured frame count at each USB service boundary. A missing USB playback packet inserts silence. A failed DMA acquisition, partial frame, stale timestamp or commit failure stops both directions. Discard the interval if the call fails. Stop GPIF before releasing either channel. A failed close retains ownership for retry and prevents a restart. Require fresh clock lock and reselect the streaming interfaces after a stop.

The [host test](test_bridge.c) injects 32 setup and transfer failures and exercises 3,072 intervals covering stereo and twelve-channel capture, playback and duplex. It also checks a failed teardown and retry. The ARM image links the SDK backend and exercises a memory-backed worker when run. The physical backend remains disconnected. Measure the cost of per-frame acquisition at 96 kHz, prove how the USB service boundary is timestamped, and test withdrawal of ONLINE before enabling the real worker.

## USB endpoint service

[The endpoint driver](endpoints.c) configures OUT 0x01 for playback, IN 0x81 for capture and IN 0x82 for feedback. Each has four DMA buffers. The data endpoints accept up to 104 or 624 bytes, depending on the selected channel count. The feedback endpoint carries four bytes. Allocations are padded to 32-byte boundaries. Packet lengths exclude the padding.

The SDK event callback records configuration, alternate selection, suspend, resume and reset. [The session logic](link.c) records a generation with each change so a reconnect cannot reuse old buffers. Run fx_service in worker context even during idle periods. It checks the current configuration before reconciling interface selections and polling active endpoints. A change of streaming interfaces restarts both directions. The host must tolerate that interruption. Idle interfaces can report a qualified clock before the DAW starts.

The SOF/ITP callback snapshots completed capture bytes from PIB socket 0. The worker discards the partial first interval and uses unsigned counter differences to count complete 48-byte frames. A missed service interval or a malformed difference shuts down streaming. A separate two-OS-tick timeout checks for a stopped USB clock. Test the socket API in interrupt context, interrupt latency, short packet completion and the timeout on real silicon. DMA completion is only a proxy for sample arrival until these measurements are available.

Host tests cover six additional endpoint failures, 1,536 USB service intervals, simultaneous counter wraps, reset, reconfiguration, suspend, resume and cleanup retry. The SDK driver compiles into the image. The disconnected self-test does not start USB or poll the physical backend.

## USB identity and attachment

[Descriptor builder](descriptors.c) prepares eleven persistent, cache-aligned SDK buffers. High Speed and SuperSpeed share a 16-digit uppercase hexadecimal serial and the same device identity. Full Speed exposes an idle interface with no endpoints for audio or mixer control. The BOS identifies High Speed as the minimum speed for audio.

The device worker checks that a blank identity fails. The [host test](test_descriptors.c) supplies synthetic identifiers and intercepts registration before any physical device is involved. No product VID or PID is assigned in this tree. Provision an authorized pair, a BCD revision and a unique serial per mixer. Bind that serial to the authenticated device record in BETTY Audio. A USB string alone cannot establish trust.

Start the SDK USB driver before calling `betty_fx3_register`. Keep the link detached until all registrations and endpoint handlers are ready. On registration failure stop the driver before reuse. The driver retains descriptor pointers. Stop it before changing profile, power declaration or identity. The shared current declaration covers both speeds and must fit the High Speed field. Account for PD separately.

The FX3 worker samples the negotiated speed between two reads of the USB configuration token. A changed token, Full Speed or an unknown speed produces no configured request. Before servicing a configured audio lease it compares both the token and speed against the live link. A mismatch stops the session and requires fresh authorization. The [worker tests](test_attach.c) exercise a High Speed renewal, a SuperSpeed lease, reset during service and a speed change with an unchanged token. Physical fallback still needs a provisioned board, a real VBUS observation and host testing.

## Computer audio profiles

[UAC2 configuration](uac2.c) uses one fixed boot clock and two independent streaming interfaces. Alternate zero consumes no bandwidth. Alternate one enables asynchronous PCM. Playback endpoint 0x01 uses explicit feedback on 0x82. Capture uses 0x81. Each service interval is 125 µs. Feedback uses four little-endian bytes in 16.16 samples per interval. See [Windows USB Audio 2.0 requirements](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/usb-2-0-audio-drivers).

Choose the channel count before connecting. A profile change requires a fresh enumeration. Keep the physical USB slot count fixed when the DAW selects a subset of FLEX channels. Stereo capture uses MAIN L/R. Test twelve-channel audio in exclusive mode, since Windows shared mode has multichannel restrictions.

| Channels each way | 48 kHz nominal | 96 kHz nominal | Endpoint ceiling |
| --- | --- | --- | --- |
| 2 | 48 B | 96 B | 104 B |
| 12 | 288 B | 576 B | 624 B |

Configuration length is 218 bytes at High Speed and 236 bytes at SuperSpeed, including three companion descriptors. Configuration power fields describe conventional USB current. They cannot grant mixer power. The SDK setup handler returns only the current boot rate, either 48 or 96 kHz, and reports clock validity separately. It rejects frequency writes before reading any payload. The FX3 SDK 1.3.5 header `cyu3usb.h` documents automatic acknowledgement when CyU3PUsbGetEP0Data receives the last OUT byte. A later clock failure cannot undo that acknowledgement.

Keep the active audio state and both transport tables allocated until teardown succeeds. If the worker loses or replaces a binding during streaming, it stops through the original callbacks and requires a fresh USB selection before restarting. The driver retains a pointer for clock reads. Status 0xE4 indicates a failed EP0 response. A disconnected worker tests the unprovisioned case only. Host tests exercise the two boot rates, short queries, a wrong interface, clock loss and rejected writes. Programmable rate changes remain a host model until the supervisor can coordinate stopped streams, switch the hardware, confirm lock and signal errors to the host.

## GPIF II Designer project

The SDK image build runs [gpif.py](../../scripts/firmware/fx3/gpif.py) and the installed GPIF II Designer console. It writes a local project under `gpif/BettyGpif.cydsn` in the build directory and compiles the generated register table into the ARM image. [gpif.c](gpif.c) checks the bus configuration and provides PIB initialization and socket selection. The engineering worker checks the table in memory only. It leaves the state machine stopped.

Use the 19.2 MHz external Y5 oscillator on D7 with FSLC bits 100 and request the 403.2 MHz system clock. The PIB divider of eight gives 50.4 MHz. Enable the master DLL. See [Infineon FX3 API guide](https://community.infineon.com/gfawx74859/attachments/gfawx74859/cnusblowfullhighspeed/386/1/FX3APIGuide.pdf#page=145) and SDK 1.3.5 headers `cyu3system.h` and `cyu3pib.h`. The Designer preview rounds to whole MHz. The [FPGA timing constraint](../../fpga/constraints/vivado/fx3.xdc) rounds the nominal 19.841 ns down to 19.800 ns.

Thread 0 receives capture. Thread 1 supplies playback. Each half of the loop waits for direction settling, tests READY and its own DMA flag, then transfers one halfword or skips it. The longest uninterrupted duplex loop takes 18 clocks per pair. At 24 pairs per frame the ideal ceiling is 116,667 frames/s. Stalls and clock tolerance reduce that margin.

After building the SDK image, run `bash fpga/scripts/gpif.sh` from the repository root with Icarus available. The test extracts actions and transitions from the Designer project, uses the generated state numbers and checks both rates against the FPGA RTL. The test assumes two clocks of control delay and aligned drive data. It does not emulate the silicon, DLL, USB scheduling or socket packing. Verify those assumptions before enabling the master.

## FPGA interface under test

On FPGA-to-FX3 transfers each of the twelve slots retains its audio in bits 31–8. The low bytes form a private header. FX3 strips them from every USB sample.

| One-based GPIF slots | Low byte content |
| --- | --- |
| 1–4 | FPGA sample counter, least significant byte first |
| 5 | Playback occupancy in bits 5–0, reserved bit 6 and capture overflow in bit 7 |
| 6 | Format marker 0xB3 |
| 7–9 and 10–12 | Signed MAIN left and right, least significant byte first |

Drain FPGA capture even during playback-only operation. Group accepted frames by actual USB service interval. The observer computes a rate over 128 intervals and rejects jumps, missing intervals, bad markers and overflow. A discontinuity clears both stream directions. Requalify clock and reset both queues before restarting. A DMA completion timestamp alone does not establish the USB interval. The board still needs a validated SOF/ITP sampling path and feedback endpoint scheduling.

Run `bash fpga/scripts/usb.sh` after preparing FPGA test vectors. This compiles a native C reader and feeds it the actual Icarus GPIF trace. It checks all twelve raw samples, the stereo pair, timestamps and zero USB padding.

The [RTL](../../fpga/rtl/audio_interfaces/fx3_pcm.v) targets a custom FX3 GPIF II master. Generate PCLK at 50.4 MHz. Transfer low halfword first, 24 accepted beats per frame. Assert READ for FPGA capture and release the FX3 bus drivers before doing so. Leave an idle clock on both sides of a direction change. Assert STROBE only with READY. A rejected beat leaves both pointers unchanged. Each direction retains its own offset through pauses. ONLINE must fall on reset, disconnect or format change. Discard partial DMA buffers in both directions before rearming.

The [pin study](../../fpga/constraints/vivado/fx3.xdc) uses 21 provisional CORE pins. The [RTL test](../../fpga/tests/fx3_pcm_tb.v) checks sample order and queue behavior. The timing budget is provisional. [AN65974](https://www.infineon.com/assets/row/public/documents/24/42/infineon-an65974-designing-with-the-ez-usb-fx3-slave-fifo-interface-applicationnotes-en.pdf) uses a different master arrangement. Its state machine cannot be loaded unchanged.

## Worker scheduling

After the packet self-test, [device.c](device.c) checks fx_board_read. Its default implementation returns false. Only a provisioned board with its own VID, PID, serial number, descriptor current and a live VBUS sensor can start the workers. Startup failure sets debugger status 0xE5.

The [ThreadX adapter](worker_sdk.c) runs audio at priority 8 and blocking I2C at priority 12. USB callbacks and completed supervisor replies signal the audio worker. A one-tick timeout lets it check for lost clocks and expired grants without USB events. The queues each hold one message. Only the audio thread opens or closes USB. A stalled supervisor cannot extend a lease. The [runtime](worker.c) requests a refresh every eight ticks and tracks one live request. At 30 ticks it retires the request and revokes the grant even if the bus thread has stalled. The bus thread skips expired queued requests when it resumes. A reply for a retired sequence cannot consume the new request. A matching response must also agree with the requested USB speed and configuration. A permanently blocked bus still needs separate hardware recovery.

The [worker tests](test_attach.c) simulate VBUS loss during a request, missing identity, transition from enumeration to streaming and a stalled refresh. They also cover counter rollover, late replies after retry, mismatched speed and a response timestamp predating its request. Confirm tick duration, ISR notification, ThreadX scheduling and sustained duplex throughput on silicon. An interrupt notification can coalesce with another event. A skipped interval must stop the stream.

## COMPUTER attachment

The ARM build links [the attachment sequence](attach.c) against the installed SDK. The boot self-test leaves the port disconnected. The board binding still needs a provisioned identity and live evidence of VBUS, authorized power, clock lock, channel count and sample rate. A structurally valid VID and PID alone do not establish ownership.

Keep one zero-initialized attachment alive across all callbacks. Call fx_attach once after qualification. Pass the descriptor current separately from the negotiated PD budget. Call fx_service continuously with fresh evidence, including while the DAW is idle. A false return can mean no active alternate. Inspect the state before proceeding. Power or clock loss and profile changes require a new attachment. Retry fx_detach in FX_CLEANUP before reusing storage. The [host fixture](test_attach.c) substitutes SDK calls and checks ordered cleanup, retry and grant withdrawal.

### Two authorizations

STM32 computer_attach permits enumeration after role and budget checks. It leaves the audio lease off. Once configured at High Speed or SuperSpeed, fx_device_configuration returns a nonzero token. Return this token to the supervisor and require an echo with stream_valid only after COMPUTER_AUDIO and matching FPGA acknowledgement. Reset and reconfiguration invalidate earlier tokens within a boot. A cold restart needs separate session invalidation. Loss of an established grant disconnects the device.

The [request and reply codec](../../protocol/README.md#internal-fx3-supervisor-exchange) runs in host tests. The [SDK bus driver](supervisor_bus.c) is linked for 100 kHz transfers. The self-test does not start this blocking worker. Verify the [physical exchange](../../hardware/docs/USB-REVIEW.md#computer-supervisor-exchange) before enabling it. Tests inject these inputs. Neither the application nor the USB host can supply them.

## Remaining gates

Measure the GPIF II state machine on hardware. Bind the actual clock and power evidence, run the worker against physical USB endpoints, provision an identity and test enumeration at both speeds. Verify clock requests and asynchronous feedback from the actual mixer clock. Prove reset coordination and queue fault reporting, test concurrent capture and playback, and check AC and PD startup, attach and detach. Verify SPI boot, USB recovery, signed updates and rollback. The [Infineon SDK](https://www.infineon.com/design-resources/development-tools/sdk/usb-controllers-sdk/ez-usb-fx3-software-development-kit) is required for the device build. There is no release image yet.
