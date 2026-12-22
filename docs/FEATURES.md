# BETTY feature list

This is the current product scope for one mixer and a linked rack. Use it with the [requirements](REQUIREMENTS.md), [test plan](validation/TEST-PLAN.md) and [implementation notes](../firmware/README.md). A feature in this list is a design commitment. The prototype has no hardware qualification. Keep it unpowered.

The [responsibility map](architecture/RESPONSIBILITIES.md) traces one command across clients, U3, U2 and U1. The [v1 protocol](../protocol/README.md) has the same binary payloads on Wi-Fi, NETWORK and USB management. ESP32 SPIFFS holds the browser console. STM32 U88 is reserved for mixer settings and wired recovery.

[Save a session](architecture/SESSIONS.md) on BETTY itself or on the current device. Both the browser and the installed app must export and import the same portable binary `.betty` file. Recall starts muted after review. The simulator currently uses local browser and mock master storage.

The [control app plan](architecture/BETTY-CONTROL.md) uses one web interface for the hotspot and all installed apps. A single Flutter project bundles the same files for Windows, Android phones and tablets, macOS, iPhone and iPad. The browser still works independently of the app.

The [software feature freeze](architecture/WINDOWS-AUDIO.md) lists the Windows products, DAW connections, power cases, scope limits and tests. BETTY Control can close during recording. The audio path must keep running independently.

## What the team can review now

| Work area | Design scope | What can be checked today |
| --- | --- | --- |
| Mixer and monitoring | Twelve reversible FLEX sockets, fixed Main L/R, stereo PHONES and independent mono AUX headphone mixes. | [Try the controls](../control-ui/index.html) and [compare signal processing with the FPGA](../control-ui/FEATURES.md). The preview uses simulated audio and meters. |
| Control and service | Local browser, installed clients, wired fallback, protected hotspot, recovery button and three update paths. | [Firmware](../firmware/README.md) covers the controller and radio. An image build alone cannot establish working USB, wireless control or update delivery. |
| Audio transport | Local USB and native Thunderbolt, wired network audio and dedicated rack LINK A/B. No audio over Wi-Fi. | [FPGA development](../fpga/README.md) includes digital tests. Timing closure, signal integrity, interoperability and real-time audio remain separate checks. |
| Expansion and startup | Reserve 8 MiB volatile FPGA RAM for future processing. Maintain separate nonvolatile program storage and a recovery path. | [Update design](architecture/OFFLINE-UPDATES.md) defines installation and recovery requirements. External RAM requires controller and board qualification. |
| Chassis and cooling | Seven custom boards including [CORE](../hardware/controller/README.md), bought-in 24 V supply, fan speed feedback, inlet temperature and conservative power limits. | [Inside the bay](../mechanical/board-fit.html#bay) shows mechanical allowances. The [schematic gallery](../hardware/studio/index.html) and [review list](../hardware/REVIEW.md) identify work before layout release. |
| Rear AC power | One IEC C14 inlet with a two-pole rocker per mixer. Each linked unit uses a separate C13 cord. | [Inspect the single inlet](../mechanical/board-fit.html#ac). The MCU observes downstream DC. The rocker controls local AC only. |

## Mix from a tablet

Take an **iPad or Android tablet** into the room. Join BETTY’s protected hotspot, even at a venue with no router or Internet. Open the local console in a browser, or launch the installed BETTY app and tap **Find BETTY**. Choose the mixer by name and unit ID, connect and sign in. On a shared network the same app can find the stage rack and monitor desk separately.

![Two tablet views showing mixer discovery and a drummer’s independent monitor mix](../control-ui/assets/previews/tablet-guide.png)

The planned apps for **Android phones and tablets, iPhone, iPad, Windows and macOS** carry their own controls, artwork and fonts. They open without a browser. In either interface an engineer can adjust the room mix and musicians can control their assigned sends. Wi-Fi carries commands and meters. Audio stays on the mixer and its wired connections.

**Available for review** · The touch interface and discovery demonstration use simulated devices. The [Windows preview](../software/BETTY-Control/tools/windows-preview/README.md) opens the simulated console. Distribution packages, real discovery, pairing and live control still require integration.

## What musicians will use

| Feature | Intended behavior | Evidence and limits today |
| --- | --- | --- |
| Twelve FLEX sockets | Set each XLR/TRS position to an input or an output. Start with eight inputs and four outputs. Keep the fixed Main L/R pair and the stereo PHONES monitor. | Console preview and MAIN circuits. Twelve FLEX outputs leave zero local FLEX inputs. |
| Monitor mixes | Choose line or mono headphones on each FLEX output. Twelve separate mixes with independent level and mute. Both ears receive the same signal through separate drivers. | Console and FPGA preview, twelve proposed amplifiers and [solid-state TRS selectors](../hardware/MAIN-POWER-REVIEW.md#solid-state-flex-switching). No verified headphone load or output power. Use an external amplifier until qualified. |
| Microphones | Arm phantom per XLR mic input with operator confirmation, mute and safe discharge before changing mode. | Feed circuits and protection proposal. Voltage ceiling, discharge measurement, transients and connector qualification remain open. Keep phantom disabled. |
| Mixing | Route and mix, adjust gain, EQ, dynamics and effects, store and recall scenes, monitor levels and protect outputs. | [Console feature review](../control-ui/FEATURES.md) tracks individual controls against the FPGA. The browser preview can work offline. Hardware control is pending. |
| App discovery | Find BETTY on a local network or its hotspot, select a unit, authenticate and open the mix. The same device can be reachable by several paths. | [Try the tablet walkthrough](../control-ui/index.html?demo=tablet) or see its [offline test](../control-ui/tests/tablet.py). Discovery grants no control privileges. |
| Wired access | Use the same app or browser through NETWORK or USB-C on a supported computer while recording over UAC2. Only a wired administrator with an active connection can stop Wi-Fi. | USB networking and NETWORK management still need working device drivers. The virtual soundcard is a separate computer audio product. |
| Lost access | Release the recessed rear WIFI SETUP button after five seconds to restore the protected hotspot. At fifteen seconds restore network defaults only. | SW1 is on MAIN. Debounce and release timing tested. Applying the request on the radio remains open. |
| Local control | Choose [Standalone, Join network, Hybrid or Wired only](decisions/ADR-005.md#wireless-operating-contract). The venue sets the single shared channel when connected. Wired control stays separate. | Browser demonstration and C5 SDIO heartbeat. Wi-Fi carries control, meters and local file upload. Audio uses wired paths. |
| Computer audio | Use the right USB / PD port for local multichannel UAC2 at USB 2.0 High-Speed. Wired NETWORK is the audio and control path for the linked group. | Target link speed 480 Mbit/s. The initial TDM8 design targets 48 and 96 kHz. Its transmit limit excludes 192 kHz USB in this configuration. Drivers, host compatibility, channel counts and sustained performance require validation. |
| Internal power | [RPS-65-24](research/POWER.md#power-bay-selection) on an open carrier. One switched C14 on the rear panel. | 65 W nominal before derating. J110 fan and J111 temperature inputs on MAIN. Cooling, protection, wiring and audio noise remain unqualified. |
| Rack | Link B to the next A for up to six mixers and 72 FLEX sockets. Each mixer must have local AC power. | Six-unit FPGA simulations. Timing closure, cable tests and [electrical safety](research/POWER.md#local-power-and-service) remain open. Keep the study unpowered. |
| Portable files | Record stereo Main or play a stereo WAV file directly on a USB drive. | Initial scope is 48 kHz, 24-bit PCM. Software round trip and FPGA stream selection tested. Filesystem, host stack, throughput and safe removal remain open. |
| Maintenance | Update the STM32 application, FPGA configuration and radio, separately or together, by local file, USB drive or an online release check and approved download. | [Offline procedure and recovery](architecture/OFFLINE-UPDATES.md). Policy tests and flash allocations exist. No runnable installer yet. |

## Native computer audio and front status

The [computer audio design](architecture/HOST-TRANSPORT.md) has two USB-C sockets. **USB / PD** connects to the STM32 for USB audio, control, power or accessories. **PCIe / AC** connects a computer to the FPGA through a dedicated bridge. Only one local computer stream can own capture and playback. NETWORK remains independent.

Thunderbolt requires local AC, an authorised PCIe tunnel, an operational FPGA link and a ready driver. It cannot charge a phone, host a drive or run on the other port’s PD contract. The [FPGA tests](architecture/HOST-TRANSPORT.md#what-compiles-today) cover the internal stream. The extra receptacle, bridge, AC budget and computer driver still need qualification.

The [front STATUS lens](../mechanical/front-view.png) beside WI-FI is a single addressable RGB indicator wired to MAIN. Identify the mixer, see the selected audio path and check the app for faults and power details. [Colour and pulse meanings](architecture/HOST-TRANSPORT.md#front-status-lamp) are proposed. The placement study shows MAIN J114, U92 and PA8. The pixel timing and driver remain unqualified.

## Full single-mixer operation on USB-C PD

**Product requirement** · A computer or charger delivering 20 V / 3 A must support the same local audio functions as AC. This includes individual phantom power, preamps, conversion, DSP, wired NETWORK, Wi-Fi control, fixed Main L/R, stereo PHONES, cooling and every legal FLEX patch. No extra external phantom supply should be needed. Firmware must refuse insufficient power and explain the reason. It must never silently remove P48 from a supported patch.

| Example patch on one BETTY | Phantom-capable XLR microphones | Independent line or mono headphone sends | Always available in the target |
| --- | --- | --- | --- |
| Recording | Up to 12 | 0 | Main L/R and stereo PHONES |
| Default stage setup | Up to 8 | 4 | Main L/R and stereo PHONES |
| Monitor distribution | 0 | Up to 12 | Main L/R and stereo PHONES |

The twelve positions share one direction each. Every mixture between those extremes must fit the final budget, including startup and sustained loads. Phantom defaults off. An explicit operator confirmation applies only to a compatible XLR microphone input. A mode change requires muting, isolation and verified discharge. No phantom on TRS, line or headphones.

**Where to look in MAIN** · [USB and PD](../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=36) → [either source into the shared bus](../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=53) → [P48 generation, cutoff and requests](../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=55) → [FLEX 01 feed](../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=4). These are proposed circuits. D14 and U86 are held. W13, the U85 patch, U91 and voltage feedback need qualification. **The prototype cannot run on USB or deliver approved phantom power today.** See the [power budget](architecture/power-modes.html) and [the complete path and outstanding limits](../hardware/MAIN-POWER-REVIEW.md).

## USB / PD modes

BETTY has no battery. AC is preferred. 20 V / 3 A targets full local operation. At 15 V / 3 A, confirm limited mode for up to four powered FLEX positions total across P48 and mono headphone AUX. Hold all other contracts, including 20 V / 2.25 A. LINK, Thunderbolt and USB power output require local AC. See [power estimates and the startup sequence](architecture/USB-POWER.md).

| AC at this mixer | Device on USB / PD | Intended result |
| --- | --- | --- |
| No | 20 V / 3 A PC or Mac | Run one mixer including P48, exchange USB audio and manage it over USB networking. LINK stays off. |
| No | 20 V / 3 A PD charger | Run one complete mixer including P48. Use Wi-Fi control or wired audio and control. LINK stays off. |
| No | 15 V / 3 A PC or charger | Start muted. Confirm limited mode. A fifth powered request is refused. Balanced outputs and fixed PHONES stay available. |
| No | Weak source or no source | Keep mixer and outputs off. |
| Yes | None | Standalone or linked mixer. |
| Yes | PC or Mac | Self-powered UAC2 and USB network management. No operating power drawn from the computer. |
| Yes | Phone or tablet | Supply charging power. Permit audio only if roles and formats match. Charge-only leaves USB data off. |
| Yes | USB storage | Host a drive for stereo files or a manually approved update. |
| Yes | MIDI controller or supported USB audio device | Host the peripheral subject to its class, format and power budget. |

USB power input, charging and host operation are design targets. First charging target is 5 V at up to 3 A. W08 carries signals. Qualify the W13 pair and protection before enabling power. The controller firmware monitors the exhaust, the supply air and the AC-derived 24 V indication. It has no validated PD or rail snapshot. Default limits are zero. Loss of AC revokes Thunderbolt, sourcing and LINK. A new valid input contract is needed to restart. Uninterrupted transfer is outside scope.

## Operator controls and audio profiles

Use the [live band acceptance test](../fpga/docs/LIVE-SOUND.md) for eight inputs, stereo playback and four monitor sends. The [C1 FPGA simulation](../fpga/docs/LIVE-C1.md) carries a separate headphone cue, two feedback suggestions and shared delay and reverb. The engineer confirms each cut. [U33 OUT7/8](../hardware/MAIN-POWER-REVIEW.md#house-and-private-listening) have their own PHONES path in the schematic. Firmware control, load and mute tests are pending. Speech cleanup and remote-call echo cancellation are separate experiments.

- Adjust trim, polarity, low and high cuts, eight parametric bands per input, gate, dynamics, limiter, pan, mute, solo and groups. The [control inventory](../control-ui/FEATURES.md) separates interactive controls, DSP trials and missing implementations.
- Choose pre/post sends and per-source gains, mix live inputs with computer returns, audition local files and recall scenes. Recall cannot arm phantom or unmute a newly changed headphone output.
- Connect NETWORK to the computer or network switch. LINK A and B are dedicated mixer connections. A six-unit group can expose 72 FLEX positions. Allow one separate AC outlet per mixer.
- Select one computer session owner. Linked secondary units have no USB audio session. USB on the owner serves its local channels. Network audio for the group needs the computer audio driver. ASIO qualification and the network virtual soundcard are separate tasks.
- Target local UAC2 at 48 and 96 kHz. The 12-in / 12-out and stereo compatibility profiles need host and throughput tests. The present TDM8 configuration excludes 192 kHz USB. USB-drive recording starts with a single 48 kHz, 24-bit stereo stream.
- A phone can charge with its data connection off. Phone audio while charging needs compatible negotiated roles. AC is required to source power or host a peripheral. Choosing another USB function requires ending the previous session.

## How an update will work

In Join network or Hybrid mode with internet, choose **Check for updates** and select a compatible release. A check alone never starts an installation. For offline use, download the signed release on a phone or computer with internet access. Save the file locally. Put **one AC-powered mixer** into maintenance with audio stopped and LINK inactive. Join that mixer’s Wi-Fi, stay connected even when the phone reports no internet, open the local console and choose **Maintenance → Update**. Select the file or insert a USB drive and choose the drive copy. Review the serial number and each version before confirming. Reconnect after any radio restart and check the reported result. Both offline methods work without internet access. Insertion alone cannot install a file.

## Outside the first release

30 W USB output, multitrack recording to a drive, wireless audio, stereo on each FLEX headphone feed, powering a rack through USB and automatic internet updates are outside the initial scope. The 8 MiB FPGA expansion RAM is volatile. Retained firmware uses separate flash. No mains, phantom, powered headphone or charging circuit has been released for use.
