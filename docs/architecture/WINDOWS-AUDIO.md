# BETTY software feature freeze

**21 December 2026 · Windows 11 x64 first · Design baseline**
This fixes the intended behaviour and the order of development. No distributable driver, live console, qualified computer or measured round trip exists yet. Keep the prototype unpowered. The [requirements](../REQUIREMENTS.md) define the whole product. Use this page to decide which software a show needs and what still has to pass.

## Two Windows projects

[BETTY Control](BETTY-CONTROL.md) runs the mixer interface. [BETTY Audio](../../software/BETTY-Audio/README.md) owns USB and Ethernet audio, with ASIO planned.

## Choose a setup

| Job | Connection and software to build | Limit or recovery |
| --- | --- | --- |
| Mix without a computer | Local FPGA mix. Open BETTY Control on a tablet through the protected hotspot, or the local browser console. Use AC or a qualified PD supply. | Audio must continue if the tablet leaves. Wi-Fi carries commands, meters and maintenance. Recording audio requires a wired path or drive. |
| Record on a Windows laptop | Connect COMPUTER for FX3 UAC2 at USB 3.0 or USB 2.0 High Speed. | Validate formats and latency with the actual host. |
| Use an ASIO DAW | Select **BETTY Audio** in the planned ASIO control panel. Choose one physical serial or rack ID, transport, profile, rate and buffer. | Separate install and licence review. One backend at a time. A DAW may list several Windows endpoints. No guarantee of one name across native Windows APIs. |
| Record over a direct cable or wired LAN | Front NETWORK to PC or suitable Gigabit network. Install BETTY Virtual Soundcard and its streaming service. Choose one group or unit. | No audio over Wi-Fi. Validate network load, packet loss and clock drift. A blocked discovery path permits manual address entry. Ethernet carrier alone cannot start audio. |
| Record a rack | AC on each mixer. NETWORK on the serving unit. | USB stays local. Do not aggregate independent clocks. |
| Use two connections | USB and Ethernet may operate together. | Choose return ownership explicitly. |
| Use a charger and a laptop | Charger on COMPUTER and Ethernet to laptop. | HOST cannot accept input power. |
| Capture a rehearsal without a PC | On AC, STM32 hosts one drive. Record Main L/R to a new 48 kHz 24-bit PCM WAV or play one stereo file to returns 1–2. | Stop before eject. No multitrack, overdub or simultaneous computer role. Reject unsupported media and report stalls or removal without blocking the mix. |
| Power a phone or use a peripheral | On AC, choose charge only, a supported phone audio role, or host one approved MIDI or audio peripheral. | Charge only detaches audio. Simultaneous phone audio and charging depends on negotiated roles and device support. Host classes require separate approval. Export target up to 5 V / 3 A after validation. No 30 W commitment. |
| Service the mixer | Admin selects a signed compatible set for STM32, FPGA and/or radio. Upload locally, read a drive on AC, or check and fetch over an Internet-connected station. | No Internet needed for the first two paths. Stage, verify, mute and confirm separately. Preserve rollback. Windows drivers have a separate installer. No automatic installation during a performance. |

![Tablet discovery and personal monitor control](../../control-ui/assets/previews/tablet-guide.png)

## What runs where

| Deliverable | Implementation and responsibility | Acceptance before enabling it |
| --- | --- | --- |
| BETTY Control | Bundle the [existing console](../../control-ui/FEATURES.md) and assets locally. The Windows Flutter build opens the simulator in WebView2. Windows, Android, macOS, iOS and iPadOS share one Flutter project. Keep the browser and app on the same versioned protocol. | Find by stable ID across interfaces, authenticate, fetch a snapshot, send revision-checked changes and reconcile after reconnect. Closing every window leaves audio and the DAW running. |
| Mixer and scenes | STM32 owns permissions and the applied patch. FPGA runs the deterministic DSP and monitoring. Save labels, patch, processing, faders, sends and Main assignment against member IDs. Support [session libraries and portable files](SESSIONS.md) in both clients. | Engineer and musician permissions enforced on device. Recall to muted review. Never silently restore phantom, solo or file playback. Missing members keep their slots silent. |
| Network control | ESP32 handles Wi-Fi. STM32 validates wired and wireless commands. | Require authenticated NETWORK access to switch off Wi-Fi. |
| USB audio | FX3 handles UAC2 and USB feedback. | Validate GPIF II and clock recovery. |
| Professional audio | Plan one ASIO selector for USB and Ethernet. | Verify with real DAWs. |
| BETTY Virtual Soundcard | Windows service owns discovery, stream lease, packet sequencing, timestamps, reordering, drift tracking and bounded playout. A virtual audio endpoint and ASIO backend consume the same timeline. Study [Microsoft virtual audio examples](https://learn.microsoft.com/en-us/windows-hardware/drivers/audio/sample-audio-drivers). | The [offline packet test](../../software/BETTY-Audio/README.md) matches 1,440 reference packets. Check the wire format and queue limits against real FPGA captures. Test out-of-order, missing and late packets, service termination and gateway changes. Silence missing audio and count gaps. |
| Installer and diagnostics | Separate optional control, professional driver and network components. Record versions, serial, clock, power class, active transport, session, queue health and fault reasons. | [Sign driver packages](https://learn.microsoft.com/en-us/windows-hardware/drivers/install/driver-signing), check upgrade, rollback and uninstall on clean machines. No drivers installed by the console. Do not log passwords or audio samples. |

## Channel and timing contract

- Each box has twelve FLEX sockets. The operator starts with eight inputs and four outputs. A position accepts one direction at a time. Fixed Main L/R and stereo PHONES are separate. Each mono AUX headphone send occupies one FLEX output and feeds both ears. See the [mixing controls and DSP limits](../../control-ui/FEATURES.md). Local monitoring stays in hardware. Avoid sending the same monitored signal back through the DAW.
- **USB Universal** carries twelve slots in each direction. Inactive slots remain silent.
- **USB Direct** uses the same twelve-slot endpoint for each open direction. BETTY Audio gathers the selected inputs and sends returns to the corresponding socket positions, zeroing unused slots. An 8/4 patch exposes eight capture and four return channels to the DAW. Changing the patch requires reopening the stream.
- **USB Stereo** uses a separate two-channel device profile selected before attachment. Capture follows MAIN L/R. Changing the device profile requires re-enumeration.
- **NETWORK Direct** sums the inputs and outputs of the selected patches. Six 8/4 boxes give 48 capture and 24 returns. Six 6/6 boxes give 36 and 36. Seventy-two FLEX sockets never imply 72 simultaneous inputs plus 72 outputs. Keep group ID, map revision, member serial and socket number distinct from the gateway and timing leader. [Link cost and group Main](LINKED-MIXERS.md) still need proof.
- **USB** at 8,000 microframes/s averages 288 or 576 bytes per direction for twelve channels. Allow one additional frame for feedback variation in the first descriptor study, 336 or 624 bytes. Verify actual scheduling, endpoint memory and clock drift.
- **Latency** at 128 frames is 2.67 ms at 48 kHz or 1.33 ms at 96 kHz for one buffer. Neither number includes conversion, scheduling, other queues or plug-ins. Test 32, 64, 128 and 256 frames before advertising a size. Measure loopback, dropouts and jitter against UAC2 on the same PC. The 250 µs local analog goal excludes the computer.

## Admission and failure behaviour

The [stream model](../../software/BETTY-Audio/src/stream.hpp) rejects stale observations, invalid roles and format changes.

Use the [power policy](USB-POWER.md) before offering audio. Healthy AC permits linked operation. For one local unit the C1 full target is 20 V / 3 A including up to twelve phantom or powered AUX positions in any legal patch. At 15 V / 3 A require fresh confirmation and at most four combined. Reject a fifth without dropping another socket. Other contracts stay held. Revoke on power loss. There is no battery.


1. Select the physical unit or rack, then profile, rate and transport. Check identity, map revision, clock lock and power. Reserve one local owner. A network session uses its own grant.
2. Verify format, power and active acknowledgement before delivery.
3. On loss, silence affected returns, invalidate the session, quiesce and clear queues. Preserve unrelated local audio where power permits. Report the reason and a restart choice. Recheck the map and obtain a fresh grant before unmuting. Never auto-promote another transport.
4. STATUS shows the highest priority indication. The console lists concurrent sessions and the reason for any restriction. A colour cannot prove power safety or recording progress.

## Build order and release evidence

1. **Offline Windows kit** — the [BETTY Audio tests](../../software/BETTY-Audio/README.md) passed synthetic profile, packet and failure tests using the host frame codec. The Windows Flutter release passed its packaged console startup test. The USB planner comparison covers 49,152 host and firmware cases without opening a device. The [driver development packages](../../third_party/windows_development/README.md) are downloaded and signature checked. No hardware, driver or administrator privileges required.
2. **Control and USB** — bind the simulator and Windows client to the same protocol. Validate UAC2 and wired management on instrumented hardware before making compatibility claims. Record OS build, DAW version, channels, rate, buffer and failures.
3. **Accessories** · Test independent stereo capture to a drive and HOST removal during playback.
4. **Network** — prove one unit first. Repeat on two and six units with end and middle gateways. Move the PC and confirm stable channel names, muted gaps and deliberate restart.
5. **Professional release** — validate the common ASIO selection, long sessions under CPU and network load, recovery, installer and removal. Publish only tested combinations. Other operating systems require their own packaging and driver qualification.
