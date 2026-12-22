# Firmware · Two projects

Both firmware builds compile the [v1 control codec](../protocol/README.md). Wi-Fi AP, Wi-Fi station, Ethernet and USB management carry identical commands. The STM32 checks actual ingress before accepting wired-only operations. Pairing, command dispatch and storage services still need implementation.

The [session plan](../docs/architecture/SESSIONS.md) assigns on-device saves to STM32 U2 and U88 flash. The ESP32 relays authorized requests and serves the console. The shared console already supports local file export and import in a browser.

The [roles and connection flow](../docs/architecture/RESPONSIBILITIES.md) explain the two firmware projects and the shared UI. U3 stores the web files in [paired SPIFFS partitions](esp32/README.md#console-and-update-slots). U2 owns durable scenes on U88.

The [shared mixer bundle](../docs/architecture/BETTY-CONTROL.md) comes from `control-ui/`. The ESP32 will serve it over the local hotspot and station network. The STM32 must keep it available for wired recovery when Wi-Fi is stopped. Verify independent storage or access before release. The installed Flutter app packages the same files on the operator’s computer, phone or tablet.

| Project | Open this folder | What it builds | Responsibility |
| --- | --- | --- | --- |
| [1 · STM32 supervisor](stm32/README.md) | `firmware/stm32` | Boot and Appli from one [CubeMX project](stm32/BETTY/BETTY.ioc) | USB, power, control, recovery, FPGA supervision and STATUS. |
| [2 · ESP32 radio](esp32/README.md) | `firmware/esp32` | One ESP-IDF 5.5.1 radio application | Wi-Fi and the SDIO connection to STM32. |

Each firmware folder contains its own source and build entry points. The [Windows projects](../software/README.md) own PC code and drivers. The [FPGA project](../fpga/README.md) produces the programmable logic design. Boot and Appli are targets inside the STM32 project. All device builds remain for offline checks.

## STM32 project and USB contract

Open [BETTY.ioc](stm32/BETTY/BETTY.ioc) in STM32CubeMX 6.18.1. MAIN U2 is an STM32H7S3L8H6. Boot and Appli are CMake projects for STM32Cube FW_H7RS V1.3.0. The CubeMX code export updates the existing CMake tree. [Policy](stm32/Policy) compiles with Appli. The startup loops do not run an audio engine or installer. Never flash this development build.

The earlier CubeMX 6.18.1 round trip covered 59 signals. The IOC now assigns 60. Recheck the PA8 addition on the next CubeMX export. Run `python firmware/stm32/pins/check_pins.py` from the root to compare U2 and the IOC. Add a CubeMX pinout CSV path to check the round trip. This verifies pin names and positions. Confirm clock tolerances, PLL settings, USB HS reference, memory map, power configuration, interrupt priorities, DMA and cache coherency in the generated code. SWD uses PA13 and PA14. Radio enable, heartbeat and ready start low. The six GPIO chip selects start high. SPI1 uses hardware NSS. Ensure deselection between transactions. Do not drive the analog outputs on reset.

The [STM32H7S3](https://www.st.com/en/microcontrollers-microprocessors/stm32h7s3l8.html) has 64 KiB boot flash and 620 KiB SRAM. Reserve internal flash for recovery. U88 adds a proposed 64 MiB XSPI2 NOR store for application and update banks. U89 gates STM32 ownership of the FPGA TAP. PG9 starts high, disabling that path. U6 is volatile FPGA RAM. The radio uses [ESP-IDF 5.5.1 for ESP32-C5](esp32/README.md).

**Code generation precautions.** I2C1 needs the factory I2C selection on the shared I3C peripheral. Keep the early return in the user section of FLASH_Init. The CMake link guard rejects a live HAL_FLASHEx_OBProgram call. Preserve the separate peripheral files and betty-sources.cmake include when regenerating. Inspect generated GPIO levels, clocks, the execution address and the FLASH guard before any target use. Boot has no handoff or external flash driver yet.

## Native audio and STATUS requirements

The [native transport](../docs/architecture/HOST-TRANSPORT.md#who-selects-the-stream) uses the left PCIe / AC socket. The right USB / PD socket keeps USB 2.0 management on U2 where supported. PA8 at F12 drives STATUS through U92 and W14. CubeMX holds it low until the pixel and TIM1/DMA timing are qualified. ESP32 may forward operator requests. Only U2 can grant a session.

The [STM32 policy test](stm32/tests/live_spi.c) denies native admission on USB alone across nine simulated budgets from 60 to 100 W. The grant requires verified local AC on every sample, fresh tunnel status, a qualified budget, a suitable data cable, operator request and stopped SAI. Starting delivery also requires driver and DMA readiness. AC loss clears the grant even if PD keeps the rest of BETTY alive. A new request and fresh session are required after recovery. The [host replay](../software/BETTY-Audio/tests/test_supervisor.cpp) checks withdrawal with a stale active endpoint. Real controller telemetry, the runtime service and board measurements remain open. Boot and Appli remain build-only.

Keep C1 PD limits for the current build. Only the STM32 port may power the mixer from PD. Review the TIM1_CH1 reservation, DMA channel and buffered data output for [one W14 pixel](../docs/architecture/HOST-TRANSPORT.md#front-status-lamp). Review against SAI and USB timing before enabling alternate function output. The ESP32 relays operator requests. It cannot grant a stream or a power limit. The [SPI and AXI register contract](../docs/architecture/HOST-TRANSPORT.md#driver-and-supervisor-contract) is exercised in simulation. The current images cannot yet negotiate or operate the native path.

## Local updates

Follow the [offline procedure](../docs/architecture/OFFLINE-UPDATES.md). The same signed package can arrive by local upload or an attached flash drive. The update policy consumes trusted observations supplied by future platform drivers. It cannot authenticate a file by itself. All installation methods require explicit confirmation on a stopped, isolated, AC-powered unit. Only the optional online check and download need an internet service.

## Full local audio on PD

[REQ-USB-007](../docs/REQUIREMENTS.md) includes P48 and AUX on qualified PD. The mixer budget must cover the highest validated demand across all legal patches, including twelve microphone loads, twelve headphone outputs and mixed use. The supervisor requires all 13 full-mode entries of `patch_mw`, indexed by FLEX input count. Each entry is the worst complete bus load across every legal use of that split. A missing entry blocks operation. It uses the greater of the largest entry and the mixer floor, then adds reserve once. Include conversion losses and thermal margin once. The 20 V / 3 A policy fixture alone cannot prove that budget. The MIX flag permits no physical phantom switching. Qualification of each microphone request, protection and discharge proof are independent. U82 P14 observes AC-derived DC only. No pin operates the AC rocker or proves isolation. USB-only operation excludes LINK and USB export.

20 V / 3 A targets full local operation. At 15 V / 3 A, confirm limited mode for up to four powered FLEX positions total across P48 and mono headphone AUX. Hold all other contracts, including 20 V / 2.25 A. LINK and USB export require local AC. The [budget](../docs/architecture/USB-POWER.md) uses separate qualification tables. The limited table has five worst-case bus loads for zero through four active positions. Require coherent fixed PDO/RDO proof, power ready and fresh measurements. Apply the larger of measured floor and table maximum plus reserve against 40.5 W or 54 W. Also enforce `sink_bus_mw` for the qualified path at minimum voltage, protection tolerance and temperature. A missing limit holds the input. A changed mask needs revoke, muted transition, new grant and exact readback at 0x0f03 before any output. A new contract requires fresh consent. Never infer consent from a saved scene. See [FPGA profile](../fpga/docs/LIVE-C1.md).

## Pin checks and image boundaries

[Controller pin evidence](stm32/pins/pin-evidence.csv) covers U2 and U3. Run `python -B firmware/stm32/pins/check_pins.py` from the root. Supply the CubeMX pinout CSV for an additional export check. Use `--report` to regenerate the table after an intentional mapping change. The check reads the generated Boot and Appli headers, peripheral GPIO setup, embedded USB PHY selection, SDIO radio pin assertions and published MAIN netlist.

SPI1 on U2 is the host. U11 carries three outputs to U1 and returns MISO. U12 returns IRQ and sends ready and heartbeat. The optional debugger request `c1_probe_requested` reads the [C1 diagnostic FPGA](../fpga/README.md#c1-package-review). Its eight sample bytes are asynchronous observations. Only a completed transfer sets `c1_probe_valid`. No read grants power, changes an audio route or confirms a valid clock. Leave the request false on all other designs. Use the separate inactive-by-default `live_probe_requested` with the live C1 profile. It sends three read requests in order, 0x0F00, 0x0F04 and 0x0F04. The first response is discarded. Both subsequent responses must pass address and CRC checks before publishing `live_probe_status`, `live_probe_native` and the valid flag. No periodic transfers or writes are scheduled.

The generated SDMMC1 startup function skips discovery while PG6 holds U3 in reset. The supervisor still needs a bounded radio startup, identification and recovery driver. Keep the board unpowered. No new CubeMX pin is required for mechanical source selection.

## Pin approval before MAIN review

Use the [feature inventory](../docs/FEATURES.md) with this table. All 60 U2 signal assignments are **provisional**. A successful code export or a matching net name alone cannot approve them.

| Capability | U2 GPIOs | What the firmware build must cover |
| --- | --- | --- |
| Rear Wi-Fi setup | PG10 / R13 | SW1 to GND, R572 10 kΩ to 3V3. Appli input, active low. No FPGA path or new cable. |
| Level and service | PA0, PA13–14 | ADC1 input and SWD recovery |
| FPGA supervision | PA4–7, PG3–5, PG7 | SPI1 host, IRQ, ready, host alive and watchdog. [Live C1 protocol](../fpga/docs/LIVE-C1.md#supervisor-packets) uses one continuous select across eight bytes. [Packet codec](stm32/Policy/live_spi.c) and [host tests](stm32/tests/live_spi.c) are offline. Runtime transactions and physical timing remain open. |
| Front end and channel states | PB13–15, PF0–3 | SPI2, both row selects and fault inputs. Confirm the physical I/O expander path for AUX, phantom and interlocks. |
| Converter control | PE12–14, PF4–7 | SPI4 with separate converter selects and safe idle state |
| Cooling | PB6, PG11, PA1 | TIM4 CH1 inverted fan PWM, falling-edge EXTI11 tachometer and ADC2 IN1 bay air probe |
| Port and power control | PB8–9, PM5–6 | I2C1 controller, USB HS D−/D+, role changes and AC status. Confirm external pull-ups and shared bus addresses. |
| Local audio streams | PD11–13, PE3–7 | Four SAI blocks with active 8-slot TDM, external clocks and direction checks |
| Wireless | PC8–12, PD2, PG6 | Four-bit SDMMC1, independent C5 enable and bounded health check |
| Update storage | PN1–6 | XSPI2 clock, select and four data lines |
| FPGA programming | PG0–2, PG8–9 | TAP, TDO input and inactive output-enable at reset |

1. Regenerate CMake from the saved IOC, keeping user sections. Record CubeMX, HAL, compiler and board revision.
2. Export the pinout CSV. Run `python firmware/stm32/pins/check_pins.py path/to/export.csv` and the TraceForge audit against the actual MAIN netlist.
3. Run `cmake -P firmware/stm32/verify-arm.cmake` with CMake, Ninja and Arm GNU on PATH. It builds Boot and Appli one at a time and checks their linked symbols. Review pin mux, generated initialization, option-byte guard, clocks, DMA ownership and the linker maps. Check every feature above against the built drivers and record missing runtime paths.
4. Require the reviewed build and complete feature list before pin approval or a detailed MAIN review. The current builds are scaffolding. Host USB, UAC2, persistent boot, wireless service and signed installation still lack target integration. Keep hardware validation separate and deferred.

## Cooling and admission

Follow [MAIN sheet 56](../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=56) to [U2 on sheet 35](../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=35). The AC inlet choice selects no software mode. The rocker and AC protection must work without the controller.

| Connection | Firmware action | Review limit |
| --- | --- | --- |
| PB6 / E5 → U90 → J110.4 | TIM4 CH1 at 64 MHz / 2,560 gives 25 kHz. PWM1 compare zero requests full speed through the inverter. | R573 sets the reset state. Test 5 V fan startup, fuse derating and logic power sequencing. |
| J110.3 → PG11 / F3 | Falling EXTI11 edges, two per revolution. Count over a full second. | A 1,000–6,000 RPM plausibility window is provisional. Confirm stall response and noise immunity. |
| J111.1 → PA1 / M2 | ADC2 IN1, 12 bits and 247.5 cycles every 100 ms. PA0 remains on ADC1 for LEVEL. | Nominal 10 kΩ, B3977 curve with a 10 kΩ pull-up. Calibrate the installed probe and establish an error margin. |

[Cooling policy](stm32/Policy/cooling.c) requires a valid probe and an entire tach window. A sample gap above 250 ms discards the window. Probe faults, implausible speed or an inlet above 70 °C remove the budget. The nominal AC ceiling falls from 65 W at 50 °C to 32.5 W at 70 °C. It cannot increase a lower approved limit. After the 90% delivery allowance require at most 54 W on 20 V / 3 A or 40.5 W on confirmed 15 V / 3 A. The AC-only 5 V, 3 A offer needs another 18 W above mixer demand and reserve.

**MAIN I2C1 map.** PB8 and PB9 carry SCL and SDA. Use seven-bit addresses 0x20 for U82, 0x21 for U5, 0x22 for U84 (AUX 07–12) and 0x23 for U83 (AUX 01–06). U40 expects 0x54 under its factory setup, subject to EEPROM verification. U85 at 0x50 belongs to the separate U5 boot bus. Check the [physical straps and cold-start dependency](../hardware/MAIN-POWER-REVIEW.md#i2c1-addresses-and-usb-startup). The STM32 can verify an established input after boot. Initial USB power admission requires a controller that already has power.

**AC-derived DC.** On I2C1, [TCA9535 U82](https://www.ti.com/lit/ds/symlink/tca9535.pdf#page=23) uses 7-bit address 0x20. Read port 1 configuration, polarity and input at 0x07, 0x05 and 0x01. Bit 4 must be an input with normal polarity. No output latch or phantom request is written. After 300 ms of consistent samples the 24 V hint may agree with the independent power snapshot. A read error, mismatch or sample older than 250 ms vetoes grants. DC absence does not indicate a disconnected or safe AC input.

**Current build.** Appli samples the probe and tachometer and commands full speed. Variable speed is disabled. The debugger can inspect `fan_telemetry`, `dc_telemetry` and `load_request`. The board limits remain unset and the external PD and rail monitor snapshot is unavailable. The resulting trip issues no grant, no FPGA write and no source command. No software action protects exposed mains. The boot and application images are separate build checks. Do not flash them as a combined product.

Reproduce with `python firmware/stm32/pins/check_pins.py` plus the optional CubeMX-exported pin CSV as the last argument. Run `bash fpga/experiments/power/check.sh` from the repository root under Linux with GCC, Icarus and Yosys. The host test covers wraparound, stale readings, thermal boundaries, sensor faults, tach loss, overspeed, USB budgets and unqualified hardware.

## Tablet and wired management

[![iPad and Android tablet preview showing discovery and monitor controls](../control-ui/assets/previews/tablet-guide.png)](../control-ui/index.html?demo=tablet)

The [client contract](../docs/decisions/ADR-005.md#tablet-and-computer-control) covers the browser and full installed apps on iPad, Android tablets, phones and computers. Support local discovery, explicit device selection, authentication and snapshot recovery. Wi-Fi is optional during a wired session. Keep assets on the wired side as well as on the radio. Expose network management alongside UAC2 on compatible computers. Evaluate CDC-NCM with the HS endpoint and FIFO budget. No USB network session in host or charge-only operation. This needs composite drivers and a network stack.

[Policy](stm32/Policy/control.c) checks the actual local wired admin session independently of client type. Accept Wired only exclusively from NETWORK or an established USB management interface. STM32 polls PG10 and records the last release event for inspection. Re-arm after release at boot. A debounced hold of 5 to under 15 seconds requests the protected hotspot. Release at 15 seconds or later requests network defaults. Keep identity, authorization and mixer state. The radio command handler and persistent settings are pending. The [host test](stm32/tests/control.c) covers thresholds, bounce, wrap, startup and authority checks.

## Wireless management

**Confirmed responsibilities · REQ-WIFI-001–010 and REQ-UPD-001–003.** The STM32 sends approved network settings, accepts status and requests from either interface and returns one authoritative mixer snapshot. Keep authorization, safety interlocks, current generation and the existing FPGA adapter on the STM32. No wireless task can wait in the audio or watchdog path. A C5 failure is a communications fault. Never derive FPGA reset, mute, clock selection, power lease expiry or scene recall from a missing Wi-Fi heartbeat. Continue servicing real safety conditions independently.

### SDIO message contract

[Wiring and direction](../fpga/docs/FPGA-INTERCONNECT.md#controller-to-wi-fi-connection) · [Operating states](../docs/decisions/ADR-005.md#wireless-recovery-state-machine) · [Test plan](../docs/validation/TEST-PLAN.md#v26-wireless-control-and-recovery).

**Present implementation.** The C5 exposes CMD52 registers 0–2 as BTY, 3 as protocol 1, 4 as zero capabilities and 5 as a wrapping counter every 250 ms. No configuration, control or update services are advertised. No STM32 runtime currently consumes this mailbox. [The shared indication format](stm32/Policy/front_status.h) reserves 6–9 for a one-way copy of the front lamp status. The FPGA, power and USB state machines never read this information back as permission. The radio can check an indication locally. The supervisor does not transmit it on a device yet.

Use nonzero sequence numbers, wrapping 255 to 1. Clear register 6, write indication to 7, its byte complement to 8 and sequence to 9, then publish sequence to 6. Refresh every 100 ms, including when the indication stays constant. Read 6–9 and then 6 again at each 250 ms radio heartbeat. Require matching, stable sequence bytes and a valid indication. Require progress after boot. Discard a torn or incorrect packet immediately. Two consecutive polls without progress also clear the indication. Unknown status gives no assurance about power or phantom.

**Proposed protocol extension.** Negotiate capabilities before CMD53 transfers. A change of boot ID invalidates outstanding work. Use four-bit SDMMC1, host-initiated transfers and DAT1 notification. A bounded descriptor queue carries a 16-byte little-endian header (version u8, type u8, interface u8, flags u8, boot ID u32, sequence u32, payload length u16, reserved zero u16) and up to 240 data bytes. Identify the AP or STA ingress explicitly. Validate type, size and session before parsing. Never treat an ingress tag as proof of identity. Reject unnegotiated or out-of-order writes, acknowledge duplicates without reapplying them and resynchronize after gaps. Use credit-based fragments with transaction ID, total size and offset for longer payloads. Limit active transactions and cancel on timeout. Wire encoding and quotas require review.

| Message family | Direction | Contents and action |
| --- | --- | --- |
| HELLO, HEALTH | Both | Boot ID, capabilities, version and current health. Compare progress across heartbeat wrap. |
| CONFIG, SCAN, RETRY, OFF | U2 → U3 | Generation, requested mode, region, preferred band/channel/width, AP identity, security, subnet, station profile, DHCP or static addressing and retry policy. Deliver credentials only in a protected provisioning transaction. Return accepted or reason for refusal. |
| SCAN_RESULT, STATUS, EVENT | U3 → U2 | Sequence, timestamp, desired and actual mode, AP and STA states, SSIDs, preferred and observed bands, primary channels and widths, external channel, RSSI, addresses and prefixes, AP client count, uptime, attempts, errors, change reason and reachability. Use unknown for absent observations. Include SDIO health at the STM32. |
| CONTROL, RESULT, STATE | Both | Session, target mixer, expected revision, operation, bounded arguments and request ID. U2 validates login, permission, source identity, unit, ranges, generation and rate. Return rejection or applied revision only after confirmation. Fan out changes to both listeners. |
| METERS | U2 → U3 | Timestamped latest samples for authorized subscriptions. Drop obsolete observations. |
| CHECK, CATALOG, RELEASE_CHUNK | Both | Internet checks through STA only. Identical bounded staging for local and online data. U2 validates signed material and independent consent. USB storage bypasses U3. |

### Recovery timing proposal

Poll the counter in a lower-priority task. After four missed 250 ms intervals probe the link with a bounded timeout. If still unresponsive, invalidate the session, reset only PG6 / RADIO_EN according to the qualified EN timing, reinitialize SDIO and wait for a new HELLO. Try at most three resets in a minute, then report offline and require supervised retry. Freeze this monitor when Off is intentional and use the separate trial timeout for a supervised radio update. A working AP with a lost uplink never warrants a hardware reset. Use separate bounded queues for health, control, metering and bulk data. Backpressure bulk first. Profile worst-case scheduling and audio latency before enabling.

### Regeneration record

CubeMX 6.18.1 was run against **firmware/stm32/BETTY/BETTY.ioc**. The previous 59-pin export matched MAIN. Adding PA8 brings Appli ownership to 21 discrete GPIOs. Repeat the CubeMX export to verify that change. A full scratch generation confirmed PG10, PB6, PG11, PA1 and ADC2 sampling. Check each image against its own 64 KiB internal flash limit. Both linker scripts still target internal flash independently. No combined image, boot handoff, functional driver qualification or pin sign-off follows from these measurements.

Use the project in this directory for subsequent regeneration. In CubeMX select Boot and Appli. Keep ExtMemLoader off for this configuration and preserve user sections. The project location must end in `firmware\stm32`, with project name BETTY. Avoid temporary build directories.

## CubeMX USB selection

Leave USBPD, USB_DEVICE and USB_HOST middleware unselected in this generation. [U5 owns Type-C power negotiation](../docs/decisions/ADR-004.md#who-negotiates-usb-power). PM5/PM6 carry USB HS data. The saved IOC initializes the internal PHY in device mode. A future USB device stack must implement UAC2 for a PC. A host stack must support storage and selected peripherals. Stop the active stack before switching roles. Enabling both middleware checkboxes does not implement a dual-role manager. A drive requires host power and the AC policy.

## USB AUDIO and PD, no battery

This table describes the STM32 socket. The independent Thunderbolt port is an AC-only peripheral. Never source power to a phone or host accessories through the native connector. The [supervisor policy](stm32/Policy/power_policy.c) consumes a qualified board profile and a fresh snapshot from a trusted driver. All hardware capabilities and power limits start at zero. Test fixtures demonstrate decisions only. Never copy their budgets into production.

| Local power and attachment | USB power direction | Data owner | Permitted operation |
| --- | --- | --- | --- |
| No AC, compatible PC or Mac | In, qualified 20 V / 3 A | Computer | Full local mixer and UAC2. No LINK. |
| No AC, compatible charger | In, qualified 20 V / 3 A | None | Full local mixer. Ethernet audio and control, Wi-Fi control. No LINK. |
| No AC, PC or charger | In, fixed 15 V / 3 A | PC or none | Limited after confirmation. Four powered positions shared. No LINK. |
| No AC, weak source | Negotiation only | None | Keep the mixer off. No reduced-power promise. |
| AC, no cable | None | None | Local mixer or rack member. |
| AC, PC or Mac | No operating draw from USB | Computer | Self-powered audio. Only the rack gateway offers data. |
| AC, compatible phone | Out | Phone after role agreement | Offer charging. Start UAC2 only with compatible data roles and enumeration. |
| AC, charge only | Out | None | Keep audio and USB classes detached. |
| AC, flash drive | Out | BETTY | Read and play files or record to the drive. |
| AC, MIDI controller | Out | BETTY | Accept supported, mapped events. |
| AC, USB audio device | Out | BETTY | Exchange supported audio streams after format negotiation. |

A drive and a computer cannot use the same socket at once. A USB-powered mixer cannot run a bus-powered drive. No passive Y lead, hub, simultaneous host/device operation or unattended format is assumed. Network audio uses wired NETWORK. Wi-Fi controls the mixer. USB power alone never permits LINK. Every rack member needs its own healthy AC-derived supply. The mechanical AC selector remains outside firmware authority.

### Power and role transitions

1. Keep the mixer inhibited during startup. Only the port controller can negotiate before MCU boot. U5 needs a validated, versioned EEPROM patch enabling a sufficient contract before connecting the load. A circular dependency on an unpowered MCU cannot work. Reject inadequate sources at the PD controller.
2. Confirm local AC independently of the diode-combined bus. U82 P14 is reserved as an input. Read PD status over I2C1 and verify rails, peer roles, supported cable and load budget. Code passes negotiated nominal voltages in mV, not unfiltered ADC measurements. Hardware must implement fault cutoff, inrush limiting and reverse blocking independently.
3. For AC-powered source operation target **5 V, 3 A maximum** only after qualification. Reserve 18 W of available DC input in the test policy for a full 15 W offer. Validate actual losses and startup. Verify the W13 power pair, W08 reference currents and source-path protection before offering 3 A. Do not advertise higher voltages. Future 9 V/3 A, 15 V/2 A and 20 V/1.5 A require a redesigned source path, cable review and new PD configuration.
4. Treat the firmware plan as a request. Confirm the completed power role, then data role. The IOC starts in HS device mode. The CubeMX OTG preset expects an ID pin at PM9. The board has Type-C CC control on U5. Firmware must stop the current class and DMA, deassert stream-ready, drain old slots, reset the interface, switch the USB controller under PD supervision and start a single new stack. No host stack is enabled by opening the IOC.
5. Revoke service on detach, bad telemetry, fault or power loss. Inhibit playback, record the fault and stop writing immediately on removal. A clean stop flushes before unmount. Abrupt power loss can lose data. No battery or guaranteed hold-up exists. A previous load must detach before a fresh sink startup. Recheck AC on all members before rack recovery.

### FPGA contract

The combined live build takes a local write at `0x0C00`. Its `BETTY_PD_LIMITS` wrapper accepts a separate 0xB8 or 0xB9 limited word and rejects unreserved powered AUX. Verify the exact limited word on 0x0F03 before enabling anything. In the original full and AC format the high 22 bits match `0xB7D00000`. Bits 0 through 9 are local mixer, local AC, USB operating input, USB export, LINK permission, UAC device, UAC host, charge only, storage and MIDI. Only one USB service may be selected. Zero or an invalid word revokes permission. At 125 MHz the 1,250,000-cycle lease expires after 10 ms. Refresh only with fresh telemetry. This internal register is not a physical supervisor transport or a remote command.

In drive mode the SAI stream-ready input admits stereo files. The FPGA sends muted-aware Main L/R in slots 1 and 2 and silences the other recording slots. Incoming slots 1 and 2 enter the local return buses. Extra slots are discarded. Ordinary UAC2 uses the existing twelve local channels. The SAI1 receiver and SAI2 transmitter each use two eight-slot lanes. Both A blocks take external timing and B follows A. Check the 24-bit left-aligned slot format in DMA memory before connecting the file codec.

### Flash drive requirements

The first proposed file profile is one direction at a time, stereo 48 kHz, signed 24-bit PCM in a canonical little-endian RIFF/WAVE file. [wav.c](stm32/Policy/wav.c) packs and unpacks sample pairs, checks the header and provides a nonblocking single-producer/single-consumer ring. Other WAV layouts, sample rates and compressed files are outside this first profile.

- Record Main L/R directly to a new file. Never overwrite an existing take. Select and play an existing file through returns 1 and 2. Keep DSP running independently of storage deadlines.
- Use the STM32 USB Mass Storage Class host and a qualified filesystem. Initially target FAT32. Check media, free space and write protection before arming. Handle short writes, full disk, stalled drives and removal. No drive should need to be formatted by BETTY.
- The data rate is 288,000 bytes/s or 1.0368 GB per hour. A block is 256 frames or 1,536 bytes. Each 48-block queue gives 73,728 bytes or 256 ms at this rate. A real drive can stall longer. On underrun output silence. On overflow stop and report the incomplete recording. Never overwrite a pending block. Segment before reaching the FAT32/RIFF size limit. Flush, repair the length fields, sync and unmount before indicating safe removal.
- The [test](stm32/tests/wav.c) uses a host temporary file. The USB host, filesystem, DMA, recovery logic, safe eject interface and drive timing tests are outstanding. Multitrack recording requires a separate buffer and throughput budget.

From `fpga/`, run `bash experiments/power/check.sh` then `bash experiments/hyperram/check.sh`. The C tests run on the development machine. FPGA tests use Icarus and generic Yosys synthesis. Hardware validation remains deferred.
