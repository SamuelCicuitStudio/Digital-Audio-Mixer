# Who does what in BETTY

**Start here** · [Control protocol](../../protocol/README.md) · [Installed apps](BETTY-CONTROL.md) · [Firmware](../../firmware/README.md) · [DAW audio](WINDOWS-AUDIO.md)

There are **two software products**, **two firmware projects** and **one FPGA design**. The mixer screen and protocol are shared source files. An engineer edits the screen once. The installed application and the web server receive copies at build time.

| Owner | Job | Boundary |
| --- | --- | --- |
| [BETTY Control](../../software/BETTY-Control/README.md) | Flutter app for Windows and Android phones and tablets. Opens the packaged mixer offline. Hosts the file picker. The intended app discovers mixers, authenticates and keeps track of which unit is selected. | Closing Control must leave the running mixer and DAW streams alone. An offline screen has no hardware authority. |
| [BETTY Audio](../../software/BETTY-Audio/README.md) | Windows audio software. Connects the DAW to USB, PCIe over Thunderbolt or NETWORK as available. | Audio stream timing and driver buffers stay outside Flutter. The installable PCIe and ASIO drivers are pending. |
| [ESP32-C5 U3](../../firmware/esp32/README.md) | Hosts the web files in **SPIFFS**. Provides the hotspot, joins venue Wi-Fi and relays authenticated control over SDIO to U2. Downloads authorized update packages when online. | No independent audio, session ownership, power decisions or direct FPGA writes. Connecting to Wi-Fi grants no control privileges. |
| [STM32 U2](../../firmware/stm32/README.md) | Authority for pairing, roles, state revisions, interlocks, USB management, update coordination and mixer saves on U88. Checks the actual ingress and forwards approved edits to U1. | An edit succeeds only after the controlled subsystem confirms it. Hardware protection can veto an enable. U2 must keep wired recovery available when U3 is unavailable. |
| [FPGA U1](../../fpga/README.md) | Runs the clocked sample path, DSP, routing and host interfaces. Reports status to U2. | A ready PCIe link alone cannot select audio. Power, tunnel, driver and operator conditions must all pass. |
| [Shared console](../../control-ui/README.md) and [protocol](../../protocol/README.md) | One mixer interface and one versioned control contract. | No separate radio UI, mobile mixer or alternate wired command language. |

## How a session works

1. **Browser on a tablet** · The tablet joins the hotspot or venue network and requests the page from U3. U3 reads the web resources from the SPIFFS copy paired with its running application. The browser runs the screen locally.
2. **Installed app** · The Windows or Android app opens the identical files from its own package. The operator selects a discovered mixer and confirms its identity. The app can operate locally without downloading a second interface.
3. **Choose a connection** · Both clients use the same control messages. AP and station traffic enters through U3. Local Ethernet and USB management enter through verified wired services. Only an authorized wired administrator can disable the radio. A change of path requires fresh authentication and a snapshot.
4. **Edit the mix** · To mute FLEX 3, Control sends a request with the current revision. U2 checks the user, selected unit, path and state. U1 applies the change. U2 acknowledges the new revision and updates other clients. A lost reply requires a refresh. Audio continues independently.
5. **Save a show** · The operator chooses this device, a portable file or the mixer. The [session record](SESSIONS.md) holds settings. U88 on the group master owns the durable mixer copy. ESP32 SPIFFS contains web assets only. Recall begins muted with phantom off.
6. **Record in a DAW** · The computer opens an audio device independently. Sharing the control protocol does not put PCM on the Wi-Fi control link. LINK A/B carry mixer-chain traffic separately from NETWORK.

## Release and recovery

The [shared packer](../../control-ui/tools/console_bundle.py) feeds both Flutter and ESP-IDF. The ESP32 has two application slots, each with a matching SPIFFS partition. Stage the inactive application and web image together and verify both before selecting the trial. A rollback restores the previous pair. Never format a failed web partition at boot. Keep an independent wired recovery console in U88. Preserve user settings when updating the web files.

## What has actually been verified

The Windows and Android builds use a simulated mixer. Desktop startup, responsive phone and tablet layouts, file transfers and the loopback gateway have software tests. The firmware builds and host codec tests do not demonstrate a paired device. Wi-Fi provisioning, authenticated live services, the wired recovery path, MCU-to-FPGA application of edits, U88 writes and update rollback require implementation or bench verification.

Vivado routed the [PCIe study](../../fpga/reports/audit/host-c1.json) with 131,803 routed nets and zero routing errors. Setup and hold slack were +0.021 ns and +0.033 ns. Clock crossings, reset timing, incomplete constraints and physical interoperability remain open. No production bitstream is approved.
