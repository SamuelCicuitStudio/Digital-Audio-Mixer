# BETTY feature list

This is the current product scope for one mixer and a linked rack. Use it with the [requirements](REQUIREMENTS.md), [test plan](validation/TEST-PLAN.md) and [implementation notes](../firmware/README.md). A feature in this list is a design commitment. The prototype has no hardware qualification. Keep it unpowered.

## Mix from a tablet

Take an **iPad or Android tablet** into the room. Join BETTY’s protected hotspot, even at a venue with no router or Internet. Open the local console in a browser, or launch the installed BETTY app and tap **Find BETTY**. Choose the mixer by name and unit ID, connect and sign in. On a shared network the same app can find the stage rack and monitor desk separately.

![Two tablet views showing mixer discovery and a drummer’s independent monitor mix](../control-ui/assets/previews/tablet-guide.png)

The planned apps for **Android phones and tablets, iPhone, iPad, Windows and macOS** carry their own controls, artwork and fonts. They open without a browser. In either interface an engineer can adjust the room mix and musicians can control their assigned sends. Wi-Fi carries commands and meters. Audio stays on the mixer and its wired connections.

**Available for review** · The touch interface and discovery demonstration use simulated devices. Installed application packages, real discovery, pairing and live control still require integration.

## What musicians will use

| Feature | Intended behavior | Evidence and limits today |
| --- | --- | --- |
| Twelve FLEX sockets | Set each XLR/TRS position to an input or an output. Start with eight inputs and four outputs. Keep the fixed Main L/R pair and the stereo PHONES monitor. | Console preview and MAIN circuits. Twelve FLEX outputs leave zero local FLEX inputs. |
| Monitor mixes | Choose line or mono headphones on each FLEX output. Twelve separate mixes with independent level and mute. Both ears receive the same signal through separate drivers. | Console and FPGA preview, twelve proposed amplifier and relay circuits. No verified headphone load or output power. Use an external amplifier until qualified. |
| Microphones | Arm phantom per XLR mic input with operator confirmation, mute and safe discharge before changing mode. | Feed circuits and protection proposal. Voltage ceiling, discharge measurement, transients and connector qualification remain open. Keep phantom disabled. |
| Mixing | Route and mix, adjust gain, EQ, dynamics and effects, store and recall scenes, monitor levels and protect outputs. | [Console feature review](../control-ui/FEATURES.md) tracks individual controls against the FPGA. The browser preview can work offline. Hardware control is pending. |
| App discovery | Find BETTY on a local network or its hotspot, select a unit, authenticate and open the mix. The same device can be reachable by several paths. | [Try the tablet walkthrough](../control-ui/index.html?demo=tablet) or see its [offline test](../control-ui/tests/tablet.py). Discovery grants no control privileges. |
| Wired access | Use the same app or browser through NETWORK or USB-C on a supported computer while recording over UAC2. Only a wired administrator with an active connection can stop Wi-Fi. | USB networking and NETWORK management still need working device drivers. The virtual soundcard is a separate computer audio product. |
| Lost access | Release the recessed rear WIFI SETUP button after five seconds to restore the protected hotspot. At fifteen seconds restore network defaults only. | SW1 is on MAIN. Debounce and release timing tested. Applying the request on the radio remains open. |
| Local control | Choose [Standalone, Join network, Hybrid or Wired only](decisions/ADR-005.md#wireless-operating-contract). The venue sets the single shared channel when connected. Wired control stays separate. | Browser demonstration and C5 SDIO heartbeat. Wi-Fi carries control, meters and local file upload. Audio uses wired paths. |
| Computer audio | Use one USB-C port for local multichannel UAC2 at USB 2.0 High-Speed. Wired NETWORK is the audio and control path for the linked group. | Target link speed 480 Mbit/s. The initial TDM8 design targets 48 and 96 kHz. Its transmit limit excludes 192 kHz USB in this configuration. Drivers, host compatibility, channel counts and sustained performance require validation. |
| Internal power | [RPS-65-24](research/POWER.md#power-bay-selection) on an open carrier. Desk cord or removable TRUE1 rack dock at one switched C14. | 65 W nominal before derating. J110 fan and J111 temperature inputs on MAIN. The dock, cooling, wiring and audio noise remain unqualified. Keep unpowered. |
| Rack | Link B to the next A for up to six mixers and 72 FLEX sockets. Each mixer must have AC power. | Six-unit FPGA simulations. Timing closure, cable tests and [unused inlet isolation](research/POWER.md#keeping-the-blades-beside-the-rocker-safe) remain open. Rack OUT may remain live with the rocker off. Keep the study unpowered. |
| Portable files | Record stereo Main or play a stereo WAV file directly on a USB drive. | Initial scope is 48 kHz, 24-bit PCM. Software round trip and FPGA stream selection tested. Filesystem, host stack, throughput and safe removal remain open. |
| Maintenance | Update the STM32 application, FPGA configuration and radio, separately or together, by local file, USB drive or an online release check and approved download. | [Offline procedure and recovery](architecture/OFFLINE-UPDATES.md). Policy tests and flash allocations exist. No runnable installer yet. |

## One USB-C connection at a time

BETTY has no battery. AC is preferred. For USB input the design targets an adequate negotiated 20 V supply with enough power for the full single mixer. The final current requirement depends on measured load. An ordinary laptop port may be insufficient.

| AC at this mixer | Attached device | Intended result |
| --- | --- | --- |
| No | Compatible PC or Mac | Run one mixer, exchange USB audio and manage it over USB networking. LINK stays off. |
| No | Compatible PD charger | Run one complete mixer. Use Wi-Fi control or wired audio and control. LINK stays off. |
| No | Weak source or no source | Keep mixer and outputs off. |
| Yes | None | Standalone or linked mixer. |
| Yes | PC or Mac | Self-powered UAC2 and USB network management. No operating power drawn from the computer. |
| Yes | Phone or tablet | Supply charging power. Permit audio only if roles and formats match. Charge-only leaves USB data off. |
| Yes | USB storage | Host a drive for stereo files or a manually approved update. |
| Yes | MIDI controller or supported USB audio device | Host the peripheral subject to its class, format and power budget. |

USB power input, charging and host operation are design targets. First charging target is 5 V at up to 3 A. The present W08 harness has insufficient rated current. Replace or requalify the full path and prove the supply budget before enabling it. The controller firmware monitors the exhaust, the supply air and the AC-derived 24 V indication. It has no validated PD or rail snapshot. Default limits are zero. Loss of AC revokes sourcing and LINK. A new valid input contract is needed to restart. Uninterrupted transfer is outside scope.

## How an update will work

In Station or Both mode with internet, choose **Check for updates** and select a compatible release. A check alone never starts an installation. For offline use, download the signed release on a phone or computer with internet access. Save the file locally. Put **one AC-powered mixer** into maintenance with audio stopped and LINK inactive. Join that mixer’s Wi-Fi, stay connected even when the phone reports no internet, open the local console and choose **Maintenance → Update**. Select the file or insert a USB drive and choose the drive copy. Review the serial number and each version before confirming. Reconnect after any radio restart and check the reported result. Both offline methods work without internet access. Insertion alone cannot install a file.

## Outside the first release

30 W USB output, multitrack recording to a drive, wireless audio, stereo on each FLEX headphone feed, powering a rack through USB and automatic internet updates are outside the initial scope. The 8 MiB FPGA expansion RAM is volatile. Retained firmware uses separate flash. No mains, phantom, powered headphone or charging circuit has been released for use.
