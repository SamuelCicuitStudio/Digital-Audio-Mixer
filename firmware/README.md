# Firmware · Three targets

STM32 and ESP32 share the [control codec](../protocol/README.md). Wi-Fi and Ethernet carry mixer commands. FX3 implements the COMPUTER audio path.

The [session plan](../docs/architecture/SESSIONS.md) assigns on-device saves to STM32 U2 and U88 flash. The ESP32 relays authorized requests and serves the console. The shared console already supports local file export and import in a browser.

See the [responsibility map](../docs/architecture/RESPONSIBILITIES.md) for the two software products, three firmware targets and FPGA.

The [shared mixer bundle](../docs/architecture/BETTY-CONTROL.md) comes from `control-ui/`. The ESP32 will serve it over the local hotspot and station network. The STM32 must keep it available for wired recovery when Wi-Fi is stopped. Verify independent storage or access before release. The installed Flutter app packages the same files on the operator’s computer, phone or tablet.

| Project | Open this folder | What it builds | Responsibility |
| --- | --- | --- | --- |
| [1 · STM32 supervisor](stm32/README.md) | `firmware/stm32` | Boot and Appli from one [CubeMX project](stm32/BETTY/BETTY.ioc) | HOST peripherals, power, control, recovery, FPGA supervision and STATUS. |
| [2 · ESP32 radio](esp32/README.md) | `firmware/esp32` | One ESP-IDF 5.5.1 radio application | Wi-Fi and the SDIO connection to STM32. |
| [3 · FX3 audio](fx3/README.md) | `firmware/fx3` | C tests and SDK 1.3.5 engineering image | COMPUTER audio. The image exercises packets, configuration descriptors and clock handling offline. USB and GPIF II streaming remain disabled. |

Each firmware folder contains its own source and build entry points. The [Windows projects](../software/README.md) own PC code and drivers. The [FPGA project](../fpga/README.md) produces the programmable logic design. Boot and Appli are targets inside the STM32 project. All device builds remain for offline checks.

## STM32 project and USB contract

Open [BETTY.ioc](stm32/BETTY/BETTY.ioc) in STM32CubeMX 6.18.1. CORE U2 is an STM32H7S3L8H6. Boot and Appli are CMake projects for STM32Cube FW_H7RS V1.3.0. The CubeMX code export updates the existing CMake tree. [Policy](stm32/Policy) compiles with Appli. The startup loops do not run an audio engine or installer. Never flash this development build.

The earlier CubeMX 6.18.1 round trip covered 59 signals. The IOC now assigns 62. Recheck PA8 and I2C2 on PB10/PB11 on the next CubeMX export. Run `python scripts/firmware/stm32/pins/check_pins.py` from the root to compare CORE U2 with the IOC, verify MAIN signal contacts and check the address of the read-only [U5 monitor](stm32/Services/pd_monitor.c). Add a CubeMX pinout CSV path to check the round trip. This verifies pin names and positions. Confirm clock tolerances, PLL settings, USB HS reference, memory map, power configuration, interrupt priorities, DMA and cache coherency in the generated code. SWD uses PA13 and PA14. Radio enable, heartbeat and ready start low. The six GPIO chip selects start high. SPI1 uses hardware NSS. Ensure deselection between transactions. Do not drive the analog outputs on reset.

The [STM32H7S3](https://www.st.com/en/microcontrollers-microprocessors/stm32h7s3l8.html) has 64 KiB boot flash and 620 KiB SRAM. Reserve internal flash for recovery. U88 adds a proposed 64 MiB XSPI2 NOR store for application and update banks. U89 gates STM32 ownership of the FPGA TAP. PG9 starts high, disabling that path. U6 is volatile FPGA RAM. The radio uses [ESP-IDF 5.5.1 for ESP32-C5](esp32/README.md).

**Code generation precautions.** I2C1 needs the factory I2C selection on the shared I3C peripheral. Keep the early return in the user section of FLASH_Init. The CMake link guard rejects a live HAL_FLASHEx_OBProgram call. Preserve the separate peripheral files and betty-sources.cmake include when regenerating. Inspect generated GPIO levels, clocks, the execution address and the FLASH guard before any target use. Boot has no handoff or external flash driver yet.

## USB audio and STATUS requirements

[COMPUTER](../docs/architecture/HOST-TRANSPORT.md#who-selects-the-stream) uses FX3. HOST uses STM32. Only Wi-Fi and NETWORK carry mixer commands.

The [STM32 policy](stm32/Policy/power_policy.c) grants the two ports independently. Verify the USB FIFO and both power lease words in the [SPI snapshot](stm32/tests/live_spi.c). HOST storage can receive stereo MAIN alongside twelve COMPUTER inputs. Voltage, thermal and load qualification remain open.

Only COMPUTER may supply the mixer from PD. Review TIM1_CH1 and DMA timing for [W14](../docs/architecture/HOST-TRANSPORT.md#front-status-lamp). ESP32 relays operator requests and cannot grant power.

## Local updates

Follow the [offline procedure](../docs/architecture/OFFLINE-UPDATES.md). The same signed package can arrive by local upload or an attached flash drive. The three firmware images and the FPGA bitstream form one release set. FX3 requires proof of local recovery before staging. The update policy consumes trusted observations supplied by future platform drivers. It cannot authenticate a file by itself. All installation methods require explicit confirmation on a stopped, isolated, AC-powered unit. Only the optional online check and download need an internet service.

## Full local audio on PD

[REQ-USB-007](../docs/REQUIREMENTS.md) includes P48 and AUX on qualified PD. The mixer budget must cover the highest validated demand across all legal patches, including twelve microphone loads, twelve headphone outputs and mixed use. The supervisor requires all 13 full-mode entries of `patch_mw`, indexed by FLEX input count. Each entry is the worst complete bus load across every legal use of that split. A missing entry blocks operation. It uses the greater of the largest entry and the mixer floor, then adds reserve once. Include conversion losses and thermal margin once. The 20 V / 3 A policy fixture alone cannot prove that budget. The MIX flag permits no physical phantom switching. Qualification of each microphone request, protection and discharge proof are independent. U82 P14 observes AC-derived DC only. No pin operates the AC rocker or proves isolation. USB-only operation excludes LINK and USB export.

20 V / 3 A targets full local operation. At 15 V / 3 A, confirm limited mode for up to four powered FLEX positions total across P48 and mono headphone AUX. Hold all other contracts, including 20 V / 2.25 A. LINK and USB export require local AC. The [budget](../docs/architecture/USB-POWER.md) uses separate qualification tables. The limited table has five worst-case bus loads for zero through four active positions. Require coherent fixed PDO/RDO proof, power ready and fresh measurements. Apply the larger of measured floor and table maximum plus reserve against 40.5 W or 54 W. Also enforce `sink_bus_mw` for the qualified path at minimum voltage, protection tolerance and temperature. A missing limit holds the input. A changed mask needs revoke, muted transition, new grant and exact readback at 0x0f03 before any output. A new contract requires fresh consent. Never infer consent from a saved scene. See [FPGA profile](../fpga/docs/LIVE-C1.md).

## Pin checks and image boundaries

[Controller pin evidence](stm32/pins/pin-evidence.csv) covers U2 and U3. Run `python -B scripts/firmware/stm32/pins/check_pins.py` from the root. Supply the CubeMX pinout CSV for an additional export check. Use `--report` to regenerate the table after an intentional mapping change. The check reads the generated Boot and Appli headers, peripheral GPIO setup, embedded USB PHY selection, SDIO radio pin assertions and published MAIN netlist.

Set `live_probe_requested` only with the matching live profile. The read-only sequence is 0x0F00, 0x0C00, 0x0F03, 0x001A, 0x0F03, 0x0C00, 0x0F00. Ignore the first pipelined result, check the next six addresses and CRCs, and require matching leases across the USB observation. Inspect `live_probe_usb` for FIFO status.

The generated SDMMC1 startup function skips discovery while PG6 holds U3 in reset. The [radio discovery service](stm32/README.md#radio-discovery) handles card selection in steps after enable. The reset policy is integrated and host-tested. The unqualified power plan holds PG6 low. Bench validation remains open. Keep the board unpowered. No new CubeMX pin is required for mechanical source selection.

## Pin approval before MAIN review

Use the [feature inventory](../docs/FEATURES.md) with this table. All 62 U2 signal assignments are **provisional**. A successful code export or a matching net name alone cannot approve them.

| Capability | U2 GPIOs | What the firmware build must cover |
| --- | --- | --- |
| Rear Wi-Fi setup | PG10 / R13 | SW1 to GND, R572 10 kΩ to 3V3. Appli input, active low. No FPGA path or new cable. |
| Level and service | PA0, PA13–14 | ADC1 input and SWD recovery |
| FPGA supervision | PA4–7, PG3–5, PG7 | SPI1 host, IRQ, ready, host alive and watchdog. [Live C1 protocol](../fpga/docs/LIVE-C1.md#supervisor-packets) uses one continuous select across eight bytes. [Packet codec](stm32/Drivers/FPGA/live_spi.c) and [host tests](stm32/tests/live_spi.c) are offline. Runtime transactions and physical timing remain open. |
| Front end and channel states | PB13–15, PF0–3 | SPI2, both row selects and fault inputs. Confirm the physical I/O expander path for AUX, phantom and interlocks. |
| Converter control | PE12–14, PF4–7 | SPI4 with separate converter selects and safe idle state |
| Cooling | PB6, PG11, PA1 | TIM4 CH1 inverted fan PWM, falling-edge EXTI11 tachometer and ADC2 IN1 bay air probe |
| Port and power control | PB8–9, PM5–6 | I2C1 control and USB HS HOST D−/D+. Verify independent port controllers, fault detection and power switching. |
| Local audio streams | PD11–13, PE3–7 | Four SAI blocks with active 8-slot TDM, external clocks and direction checks |
| Wireless | PC8–12, PD2, PG6 | Four-bit SDMMC1, independent C5 enable and bounded health check |
| Update storage | PN1–6 | XSPI2 clock, select and four data lines |
| FPGA programming | PG0–2, PG8–9 | TAP, TDO input and inactive output-enable at reset |

1. Regenerate CMake from the saved IOC, keeping user sections. Record CubeMX, HAL, compiler and board revision.
2. Export the pinout CSV. Run `python scripts/firmware/stm32/pins/check_pins.py path/to/export.csv` and the TraceForge audit against the actual MAIN netlist.
3. Run `cmake -P firmware/stm32/verify-arm.cmake` with CMake, Ninja and Arm GNU on PATH. It builds Boot and Appli one at a time and checks their linked symbols. Review pin mux, generated initialization, option-byte guard, clocks, DMA ownership and the linker maps. Check every feature above against the built drivers and record missing runtime paths.
4. Require the reviewed build and complete feature list before pin approval or a detailed MAIN review. The current builds are scaffolding. Host USB, UAC2, persistent boot, wireless service and signed installation still lack target integration. Keep hardware validation separate and deferred.

## Cooling and admission

Follow [MAIN sheet 51](../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=51) to U2 on the Supervisor sheet of the [CORE schematic](../hardware/studio/CORE/handoff/BETTY-CORE.pdf). The AC inlet choice selects no software mode. The rocker and AC protection must work without the controller.

| Connection | Firmware action | Review limit |
| --- | --- | --- |
| PB6 / E5 → U90 → J110.4 | TIM4 CH1 at 64 MHz / 2,560 gives 25 kHz. PWM1 compare zero requests full speed through the inverter. | R573 sets the reset state. Test 5 V fan startup, fuse derating and logic power sequencing. |
| J110.3 → PG11 / F3 | Falling EXTI11 edges, two per revolution. Count over a full second. | A 1,000–6,000 RPM plausibility window is provisional. Confirm stall response and noise immunity. |
| J111.1 → PA1 / M2 | ADC2 IN1, 12 bits and 247.5 cycles every 100 ms. PA0 remains on ADC1 for LEVEL. | Nominal 10 kΩ, B3977 curve with a 10 kΩ pull-up. Calibrate the installed probe and establish an error margin. |

[Cooling policy](stm32/Policy/cooling.c) requires a valid probe and an entire tach window. A sample gap above 250 ms discards the window. Probe faults, implausible speed or an inlet above 70 °C remove the budget. The nominal AC ceiling falls from 65 W at 50 °C to 32.5 W at 70 °C. It cannot increase a lower approved limit. After the 90% delivery allowance require at most 54 W on 20 V / 3 A or 40.5 W on confirmed 15 V / 3 A. The AC-only 5 V, 3 A offer requires a qualified HOST input budget above mixer demand and reserve. The test minimum is 18 W. A missing or smaller qualification disables HOST.

**MAIN I2C1 map.** PB8 and PB9 carry SCL and SDA. Use seven-bit addresses 0x24 for U82 and 0x20 for HOST U103 via U106, 0x21 for U5, 0x22 for U84 (AUX 07–12) and 0x23 for U83 (AUX 01–06). U40 expects 0x54 under its factory setup, subject to EEPROM verification. U85 and [U104](../hardware/power/u104-policy.json) each use 0x50 on separate private boot buses. U82 P17 requests U86 power. Firmware keeps P17 as an input until the output hardware is qualified. Check the [physical straps and cold-start dependency](../hardware/docs/MAIN-POWER-REVIEW.md#i2c1-addresses-and-usb-startup). The STM32 can verify an established input after boot. Initial USB power admission requires a controller that already has power.

**HOST diagnostics.** The [STM32 monitor](stm32/Services/pd_monitor.c) reads two complete counted snapshots of U103 on a debugger request (`host_pd_probe_requested`). It checks the source-only configuration, USB 2 data, swap controls, one fixed 5 V / 3 A offer and the PP5V switch. `HOST_PD_SOURCING` indicates the observed switch and role state. Verify the negotiated contract separately. The AC budget must cover the qualified worst-case branch even before accessory detection. `host_supply` requests the local detector supply, while `permit_out` belongs to the accessory policy. A request edge starts one provisional 1,000 ms window for detector startup. A held request cannot extend the window or retry a denied grant. The first fresh reading ends the exception. Production startup remains disabled pending measured timing, hardware shutdown and U104 image qualification.

**AC-derived DC.** On I2C1, [TCA9535 U82](https://www.ti.com/lit/ds/symlink/tca9535.pdf#page=23) uses 7-bit address 0x24. Read port 1 configuration, polarity and input at 0x07, 0x05 and 0x01. Bit 4 must be an input with normal polarity. No output latch or phantom request is written. After 300 ms of consistent samples the 24 V hint may agree with the independent power snapshot. A read error, mismatch or sample older than 250 ms vetoes grants. DC absence does not indicate a disconnected or safe AC input.

**Current build.** Appli samples the probe and tachometer and commands full speed. Variable speed is disabled. The debugger can inspect `fan_telemetry`, `dc_telemetry` and `load_request`. The board limits remain unset and the external PD and rail monitor snapshot is unavailable. The resulting trip issues no grant, no FPGA write and no source command. No software action protects exposed mains. The boot and application images are separate build checks. Do not flash them as a combined product.

Reproduce with `python scripts/firmware/stm32/pins/check_pins.py` plus the optional CubeMX-exported pin CSV as the last argument. Run `bash fpga/experiments/power/check.sh` from the repository root under Linux with GCC, Icarus and Yosys. The host test covers wraparound, stale readings, thermal boundaries, sensor faults, tach loss, overspeed, USB budgets and unqualified hardware.

## Tablet and wired management

[![iPad and Android tablet preview showing discovery and monitor controls](../control-ui/assets/previews/tablet-guide.png)](../control-ui/index.html?demo=tablet)

The [client contract](../docs/decisions/ADR-005.md#tablet-and-computer-control) covers the browser and full installed apps on iPad, Android tablets, phones and computers. Support local discovery, explicit device selection, authentication and snapshot recovery. Wi-Fi is optional during a wired session. Keep assets on the wired side as well as on the radio. Use the FPGA management channel for NETWORK. Limit COMPUTER to DAW audio and transport management. HOST handles accessories and offline update media.

[STM32 policy](stm32/Policy/control.c) allows only the authenticated administrator of the paired mixer over active NETWORK to turn Wi-Fi off. Unknown ingress values fail closed. The recovery button remains available.

## Wireless management

**Confirmed responsibilities · REQ-WIFI-001–010 and REQ-UPD-001–003.** The STM32 sends approved network settings, accepts status and requests from either interface and returns one authoritative mixer snapshot. Keep authorization, safety interlocks, current generation and the existing FPGA adapter on the STM32. No wireless task can wait in the audio or watchdog path. A C5 failure is a communications fault. Never derive FPGA reset, mute, clock selection, power lease expiry or scene recall from a missing Wi-Fi heartbeat. Continue servicing real safety conditions independently.

### SDIO message contract

[Wiring and direction](../fpga/docs/FPGA-INTERCONNECT.md#controller-to-wi-fi-connection) · [Operating states](../docs/decisions/ADR-005.md#wireless-recovery-state-machine) · [Test plan](../docs/validation/TEST-PLAN.md#v26-wireless-control-and-recovery).

**Present implementation.** The C5 exposes CMD52 registers 0–2 as BTY, 3 as protocol 1, 4 as capability bits 0 and 1 for local SW1 delivery and completion and 5 as a wrapping counter every 250 ms. No configuration, control or update services are advertised. The [STM32 service](stm32/Services/radio_status_service.c) requires a matching identity and a changing heartbeat. Poll every 250 ms. After 750 ms without change or a failed transfer, it requires a new baseline and another change. [Host tests](stm32/tests/radio_status.c) cover rollover and each interrupted transfer. After selection, the [driver](stm32/Drivers/ESP32C5/c5_sdio.c) preserves other function enables and checks the function 1 ready bit. The service allows 250 ms for readiness and 250 ms per mailbox exchange. It performs at most one CMD52 per foreground iteration and abandons a pending indication if it changes before publication. These software deadlines are checked between calls. Measure the worst-case duration of a single HAL transfer against the 4 ms supervisor target. Card selection has only been tested with simulated responses. [The shared indication format](../protocol/radio_status.h) reserves 6–9 for a one-way copy of the front lamp status. The FPGA, power and USB state machines never read this information back as permission. The radio can check an indication locally. Physical transmission still needs bench verification.

**SW1 delivery.** U2 holds a release for up to five seconds during radio startup. After a verified identity and changing heartbeat, U2 clears register 10 and waits for zero in 11. U2 writes 0x5A for hotspot or 0xA5 for network defaults. U3 echoes the request while busy. The [recovery worker](esp32/main/recovery.c) requires protected credentials. Development defaults disable protected storage and therefore reject recovery. U2 polls at intervals of at least 20 ms between status exchanges, using one CMD52 per iteration. It clears register 10 on a matching result or after five seconds. A timeout leaves the outcome unknown.

| Register 11 | Meaning |
| --- | --- |
| 0x00 | Ready for a new request |
| 0x5A or 0xA5 | Processing the corresponding request |
| 0x33 | Hotspot start event observed |
| 0xCC | Onboarding hotspot start event observed and network defaults committed |
| 0x0F | Failed. An AP may already be active if storage failed |

The result remains until U2 clears its request. U3 ignores another request until it observes idle. AP start does not establish client connectivity or grant an administrator session.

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

### Radio recovery and remaining integration

Poll the counter in a lower-priority task. After four missed 250 ms intervals probe the link with a bounded timeout. If still unresponsive, invalidate the session, reset only PG6 / RADIO_EN according to the qualified EN timing, reinitialize SDIO and wait for a new HELLO. Try at most three resets in a minute, then report offline and require supervised retry. Freeze this monitor when Off is intentional and use the separate trial timeout for a supervised radio update. A working AP with a lost uplink never warrants a hardware reset. Use separate bounded queues for health, control, metering and bulk data. Backpressure bulk first. Profile worst-case scheduling and audio latency before enabling.

### Regeneration record

CubeMX 6.18.1 was run against **firmware/stm32/BETTY/BETTY.ioc**. The current pin audit matches 62 assigned STM32 signals with CORE intent. Recheck HOST mode, I2C2 and PA8 after CubeMX regeneration. A full scratch generation confirmed PG10, PB6, PG11, PA1 and ADC2 sampling. Check each image against its own 64 KiB internal flash limit. Both linker scripts still target internal flash independently. No combined image, boot handoff, functional driver qualification or pin sign-off follows from these measurements.

Use the project in this directory for subsequent regeneration. In CubeMX select Boot and Appli. Keep ExtMemLoader off for this configuration and preserve user sections. The project location must end in `firmware\stm32`, with project name BETTY. Avoid temporary build directories.

## CubeMX USB selection

PM5/PM6 belong to HOST. The IOC uses Internal_Phy_Host and Host_HS. Appli initializes the embedded HS PHY and 16-channel HCD with external VBUS control. ST’s H7RS V1.3.0 MSC_RTOS project supplied the mode and initialization reference. The IOC and C changes were made directly. Confirm them on the next CubeMX regeneration. No class driver, VBUS grant or device enumeration is implied.

## USB AUDIO and PD, no battery

The first four rows describe COMPUTER input. Rows for phones, drives and peripherals refer to HOST. Both may operate together under AC after combined load verification.

| Local power and attachment | USB power direction | Data owner | Permitted operation |
| --- | --- | --- | --- |
| No AC, compatible PC or Mac | In, qualified 20 V / 3 A | Computer | Full local operation and FX3 audio. No LINK or HOST. |
| No AC, compatible charger | In, qualified 20 V / 3 A | None | Full local mixer. Ethernet audio and control, Wi-Fi control. No LINK. |
| No AC, PC or charger | In, fixed 15 V / 3 A | PC or none | Limited after confirmation. Four powered positions shared. No LINK. |
| No AC, weak source | Negotiation only | None | Keep the mixer off. No reduced-power promise. |
| AC, no cable | None | None | Local mixer or rack member. |
| AC, PC or Mac | No operating draw from USB | Computer | Self-powered audio. Only the rack gateway offers data. |
| AC, compatible phone | Out via HOST | BETTY | Charge within the advertised limit. Accept supported peripheral classes only. |
| AC, charge only | Out via HOST | None on HOST | COMPUTER audio remains independent. |
| AC, flash drive | Out | BETTY | Read and play files or record to the drive. |
| AC, MIDI controller | Out | BETTY | Accept supported, mapped events. |
| AC, USB audio device | Out | BETTY | Exchange supported audio streams after format negotiation. |

A phone and drive compete for the HOST socket. A computer on COMPUTER can stay connected. Prove simultaneous operation with worst-case loads before granting accessory current.

### Power and role transitions

1. Keep the mixer inhibited during startup. Only the port controller can negotiate before MCU boot. U5 needs a validated, versioned EEPROM patch enabling a sufficient contract before connecting the load. A circular dependency on an unpowered MCU cannot work. Reject inadequate sources at the PD controller.
2. Confirm local AC independently of the diode-combined bus. U82 P14 is reserved as an input. Read PD status over I2C1 and verify rails, peer roles, supported cable and load budget. Code passes negotiated nominal voltages in mV, not unfiltered ADC measurements. Hardware must implement fault cutoff, inrush limiting and reverse blocking independently.
3. For AC-powered source operation target **5 V, 3 A maximum** only after qualification. Reserve 18 W of available DC input in the test policy for a full 15 W offer. Validate actual losses and startup. Verify the W15 HOST power pair, W08 reference currents and source-path protection before offering 3 A. Do not advertise higher voltages. Future 9 V/3 A, 15 V/2 A and 20 V/1.5 A require a redesigned source path, cable review and new PD configuration.
4. Treat the firmware plan as a request. Confirm role and power independently at each port. Keep the STM32 in HS host mode. Only start host class traffic after the external port controller and budget checks approve it. Never change the STM32 to device mode for COMPUTER.
5. Revoke service on detach, bad telemetry, fault or power loss. Inhibit playback, record the fault and stop writing immediately on removal. A clean stop flushes before unmount. Abrupt power loss can lose data. No battery or guaranteed hold-up exists. A previous load must detach before a fresh sink startup. Recheck AC on all members before rack recovery.

### FPGA contract

The combined live build takes a local write at `0x0C00`. Its `BETTY_PD_LIMITS` wrapper accepts a separate 0xB8 or 0xB9 limited word and rejects unreserved powered AUX. Verify the exact limited word on 0x0F03 before enabling anything. In the original full and AC format the high 22 bits match `0xB7D00000`. Bits 0 through 9 are local mixer, local AC, USB operating input, USB export, LINK permission, UAC device, UAC host, charge only, storage and MIDI. Select at most one HOST class or charge-only mode. COMPUTER audio can remain active independently. Zero or an invalid word revokes permission. At 125 MHz the 1,250,000-cycle lease expires after 10 ms. Refresh only with fresh telemetry. This internal register is not a physical supervisor transport or a remote command.

In drive mode the SAI stream-ready input admits stereo files. The FPGA sends muted-aware Main L/R in slots 1 and 2 and silences the other recording slots. Incoming slots 1 and 2 enter the local return buses. Extra slots are discarded. Ordinary UAC2 uses the existing twelve local channels. The SAI1 receiver and SAI2 transmitter each use two eight-slot lanes. Both A blocks take external timing and B follows A. Check the 24-bit left-aligned slot format in DMA memory before connecting the file codec.

### Flash drive requirements

The first proposed file profile is one direction at a time, stereo 48 kHz, signed 24-bit PCM in a canonical little-endian RIFF/WAVE file. [wav.c](stm32/Services/wav.c) packs and unpacks sample pairs, checks the header and provides a nonblocking single-producer/single-consumer ring. Other WAV layouts, sample rates and compressed files are outside this first profile.

- Record Main L/R directly to a new file. Never overwrite an existing take. Select and play an existing file through returns 1 and 2. Keep DSP running independently of storage deadlines.
- Use the STM32 USB Mass Storage Class host and a qualified filesystem. Initially target FAT32. Check media, free space and write protection before arming. Handle short writes, full disk, stalled drives and removal. No drive should need to be formatted by BETTY.
- The data rate is 288,000 bytes/s or 1.0368 GB per hour. A block is 256 frames or 1,536 bytes. Each 48-block queue gives 73,728 bytes or 256 ms at this rate. A real drive can stall longer. On underrun output silence. On overflow stop and report the incomplete recording. Never overwrite a pending block. Segment before reaching the FAT32/RIFF size limit. Flush, repair the length fields, sync and unmount before indicating safe removal.
- The [test](stm32/tests/wav.c) uses a host temporary file. The USB host, filesystem, DMA, recovery logic, safe eject interface and drive timing tests are outstanding. Multitrack recording requires a separate buffer and throughput budget.

From `fpga/`, run `bash experiments/power/check.sh` then `bash experiments/hyperram/check.sh`. The C tests run on the development machine. FPGA tests use Icarus and generic Yosys synthesis. Hardware validation remains deferred.
