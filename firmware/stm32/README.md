# STM32 · Mixer supervisor

**Planned session library.** U2 validates the active user, mixer IDs, patch, power exclusions and expected revision. Use [U88 user storage](../../docs/architecture/SESSIONS.md#proposed-storage-on-main) independently of firmware A/B and boot metadata. Confirm a save only after verification and maintain a recoverable previous generation. Enforce the same permissions for the browser and installed app. Flash persistence, import validation, export and muted live recall are open.

**Supervisor firmware** · U2 on CORE, STM32H7S3L8H6. Open [BETTY.ioc](BETTY/BETTY.ioc) in STM32CubeMX. Keep the generated CMake project in `firmware/stm32/BETTY`. This folder owns the mixer’s decisions about power, control and USB.

| Start here | Responsibility |
| --- | --- |
| [Boot](BETTY/Boot/Src/main.c) | Boot image startup. The eventual recovery and verified handover still require integration. |
| [Appli](BETTY/Appli/Src/main.c) | Application startup, generated peripherals and the supervisor loop. |
| [Device drivers](Drivers) | One directory per device family. Each driver owns bus transactions, device registers and transfer errors. See the device map below. |
| [Policy](Policy) | Power admission, [COMPUTER audio permission](Policy/computer_audio.c), cooling, access control, STATUS selection and update rules. The [STATUS format](../../protocol/radio_status.h) is also read by the ESP32. |
| [Services](Services) | [PD diagnostics](Services/pd_monitor.c), [FX3 request and reply](Services/fx_supervisor_service.c), [WAV buffering](Services/wav.c), [wired recovery](Services/wired.c) and USB format planning. |
| [USB profiles](Services/usb_audio.c) | Capture and playback maps, disabled slots, 24-bit packet budgets and explicit feedback requirements. Run the [Windows comparison](../../software/BETTY-Audio/README.md) after a change. |
| [Tests](tests) | Offline C tests of drivers, services and policies. The [adapter tests](tests/adapters.c) simulate SPI and I2C failures on a development computer. Physical timing and wiring still need bench checks. |
| [Pin review](pins/pin-evidence.csv) | Compare U2 and radio U3 with the IOC, board and source using [check_pins.py](../../scripts/firmware/stm32/pins/check_pins.py). |

**Supply configuration** · [CORE](../../hardware/source/BETTY-CORE.json) uses U2’s internal LDO. Keep `RCC.SupplySource=PWR_LDO_SUPPLY` in the IOC and verify the [generated Boot initialization](BETTY/Boot/Src/stm32h7rsxx_hal_msp.c) after every CubeMX export. [Check the supply connections](../../hardware/docs/MAIN-POWER-REVIEW.md#stm32-supervisor-supply) alongside the pin list. The external SMPS inductor is absent.

## Verify from the repository root

```powershell
cmake -P firmware/stm32/verify-arm.cmake
cmake -DCONFIG=Release -P firmware/stm32/verify-arm.cmake
python -B scripts/firmware/stm32/pins/check_pins.py
```

Use CMake and Ninja with STM32 Arm GNU 14.3 first on PATH. The older Arm GNU 7 linker fails on the generated READONLY sections. Use a fresh OUT directory after switching compilers. Boot and Appli are separate build targets and overlap in internal flash. Never flash them as a pair. Appli now links HAL_HCD_Init and excludes the STM32 device stack. PM5/PM6 serve HOST only. The current pin evidence covers 62 assigned signals including SWD. Retain STM32H7S3L8 while evaluating storage, DMA, audio and recovery. Debug keeps application code unoptimized and optimizes selected vendor I2C, SDIO, SDMMC and extended clock routines for size. Release uses size optimization throughout.

| Build | Boot flash | Appli flash | Appli flash free | Appli RAM | Appli DTCM |
| --- | ---: | ---: | ---: | ---: | ---: |
| Debug | 14,620 B | 61,240 B | 4,296 B | 5,388 B | 1,536 B |
| Release | 9,028 B | 39,396 B | 26,140 B | 5,384 B | 1,536 B |

Each link assumes the entire 65,536-byte internal flash. These figures exclude runtime stack peaks, future class buffers and unreferenced functions removed by the linker, including the PGA2500 and converter transactions. Repeat size and RAM high-water checks with the actual USB classes before considering a smaller device.

## Driver register maps

Each driver owns one `*_registers.h` covering the registers and fields it uses. The file describes access and bit meaning. Operating decisions belong in Policy. Shared wire formats stay in the protocol directory.

| Driver | Register or interface definitions |
| --- | --- |
| Cirrus | [cirrus_registers.h](Drivers/Cirrus/cirrus_registers.h) |
| Cooling | [cooling_registers.h](Drivers/Cooling/cooling_registers.h) |
| DP83867 | [dp83867_registers.h](Drivers/DP83867/dp83867_registers.h) |
| ESP32C5 | [c5_registers.h](Drivers/ESP32C5/c5_registers.h) |
| FPGA | [fpga_registers.h](Drivers/FPGA/fpga_registers.h) |
| FX3 | [fx_target_registers.h](Drivers/FX3/fx_target_registers.h) |
| Level | [level_registers.h](Drivers/Level/level_registers.h) |
| PGA2500 | [pga2500_registers.h](Drivers/PGA2500/pga2500_registers.h) |
| TCA9535 | [tca9535_registers.h](Drivers/TCA9535/tca9535_registers.h) |
| TPS25751 | [tps25751_registers.h](Drivers/TPS25751/tps25751_registers.h) |
| W25Q512JV | [w25q512_registers.h](Drivers/W25Q512JV/w25q512_registers.h) |

## Radio reset and recovery

[The reset policy](Policy/radio_recovery.c) owns the retry limit and timing. The application drives PG6 and the [service](Services/radio_status_service.c) handles the SDIO exchange. The current unqualified power plan keeps the radio disabled. A qualified plan is required to exercise this path on hardware.

The initial targets are 20 ms low, 1 s for boot and 2 s for selection and heartbeat acquisition. During monitoring, 1.25 s without heartbeat progress requests reset. Three recovery attempts in a rolling minute are allowed. Lockout requires a new supervised retry after capacity returns. A debounced setup action can request that retry. Wired only suppresses heartbeat retries and keeps PG6 low. The [mode policy](Policy/control.c) accepts changes only from a current, paired Ethernet administrator with working management. A valid SW1 release clears the volatile setting while preserving power admission and reset limits. Both paths reject changes during a radio update. The application consumes these flags and SW1 events. The Ethernet command dispatcher, persistent storage, hotspot configuration and updater still need to supply their parts of this flow. The initial state has both flags clear.

Verify the actual EN waveform at U3 with R264 and C384, including before GPIO initialization. See the [ESP32-C5 reset timing guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c5/schematic-checklist.html). These intervals are proposed firmware values.

## Radio discovery

Once PG6 is released and the peripheral clock is available, the [driver](Drivers/ESP32C5/c5_sdio.c) starts SDMMC1 in one-bit mode at up to 400 kHz. CMD0, CMD5, CMD3 and CMD7 select the card. The supervisor requests the 3.3 V operating range and never requests a voltage switch. The [service](Services/radio_status_service.c) gives selection one second and function 1 readiness another 250 ms. Selection or enable failure stays latched until reset. Four data lines are routed for future bulk traffic. The current command-only mailbox uses CMD52.

The [SDMMC timeout override](Drivers/ESP32C5/sdmmc_timeout.h) applies only to the application low-level driver. It reduces the vendor polling limit from a nominal 5,000 ms to 1 ms. Measure elapsed time with the card absent, clock stopped and bus loaded before relying on the 4 ms supervisor interval. The generated clock setup can still enter the Cube error handler if peripheral clock configuration fails.

## STM32 device map

Keep the CubeMX vendor tree in BETTY/Drivers. The application owns Drivers alongside BETTY, Policy and tests. CubeMX regeneration must preserve BETTY/betty-sources.cmake and its application include. Transport code reports results. Only the supervisor decides when to release mute or enable a power path.

| Interface | Device and driver | Current scope |
| --- | --- | --- |
| I2C2 | [FX3 supervisor link](../../hardware/docs/USB-REVIEW.md#computer-supervisor-exchange) | PB10 and PB11 on J402.F10 and F9. The IOC and HAL initialization were edited together. Check address 0x32 and AF4 after CubeMX regeneration. The [I2C2 target](Drivers/FX3/fx_target.c) listens at startup. The driver receives requests and sends replies. The [supervisor service](Services/fx_supervisor_service.c) collects observations and encodes the reply. The [audio policy](Policy/computer_audio.c) decides whether to allow enumeration or streaming. Unqualified inputs keep permission disabled. |
| ADC1 | [PHONES LEVEL](Drivers/Level/level_adc.c) | PA0 on U2 M1, 12-bit single conversion every 20 ms. Debugger telemetry only. Invalid reads clear the value and validity flag. |
| TIM4, EXTI11, ADC2 | [Fan and inlet sensor](Drivers/Cooling/cooling_hal.c) | Counts tach edges, inverts PWM for U90 and samples the probe. [Cooling policy](Policy/cooling.c) evaluates faults and requests full speed during qualification. |
| SPI1 | [U1 FPGA](Drivers/FPGA/live_spi.c) | Eight-byte framed exchange and coherent register snapshot. [HAL adapter](Drivers/FPGA/fpga_hal.c) owns the transfer. |
| Via U1 | [U20 DP83867](Drivers/DP83867/phy.c) | MDIO over FPGA registers. Link supervision runs separately from network audio. |
| SPI2 | [Twelve PGA2500 preamps](Drivers/PGA2500/pga2500.c) | Two six-device chains. Each update sends 96 clocks twice and verifies the second response. Gain and GPO requests require a complete bank image. Caller must keep the external inhibit asserted on failure. No automatic writes at startup. |
| SPI4 | [U30/U31 CS5308P and U32/U33 CS4308P](Drivers/Cirrus/cirrus.c) | Single-register read, write and part identification. No reset, clock, gain or converter startup profile has been approved. |
| I2C1 | [U5 and U103 TPS25751](Drivers/TPS25751/tps25751.c) | Separate read transactions for COMPUTER and HOST. [Register snapshots](Drivers/TPS25751/snapshot.c) validate counted reads and boot mode. [Contract checks](Services/pd_monitor.c) remain independent of the bus. |
| I2C1 | [U82 TCA9535](Drivers/TCA9535/tca9535.c) | Read-only sensing. No output latch writes, phantom enable or HOST grant. |
| XSPI | U88 W25Q512JV | [Boot driver](Drivers/W25Q512JV/w25q512.c) checks identity, busy status and bounded reads. Debugger only. Programming, verification of signed images and recovery sequencing remain open. |
| SDMMC | U3 ESP32-C5 | [CMD52 adapter](Drivers/ESP32C5/c5_sdio.c) for SDMMC1 function 1 and [heartbeat and STATUS exchange](Services/radio_status_service.c). After card selection the driver enables function 1 and checks readiness. The service schedules a heartbeat exchange every 250 ms, one CMD52 per loop iteration. PG6 remains low under the current unqualified power plan. Discovery and reset recovery are host-tested. Control traffic and bench timing remain open. |
| USB HOST | Accessory port | Host controller initialization. Class enumeration, storage, MIDI and audio streaming remain open. |
| ADC, timer and GPIO | Fan, temperature, recovery and STATUS | HAL sampling and fan control are still in the application. Pixel transmission remains open. |

Register references are [TI PGA2500 figures 2 and 5](https://www.ti.com/lit/ds/symlink/pga2500.pdf), [CS5308P section 4.8](https://www.cirrus.com/docs/ds/cs5308p-datasheet.pdf) and [CS4308P section 4.8](https://www.cirrus.com/docs/ds/cs4308p-datasheet.pdf). The tests simulate transfer contents. Timing, reset sequencing, inhibit behavior and analog response require hardware checks.

Run native tests from the repository root with a host C compiler and Ninja.

```sh
cmake -S firmware/stm32/tests -B firmware/stm32/build/native -G Ninja
cmake --build firmware/stm32/build/native --parallel 1
ctest --test-dir firmware/stm32/build/native --output-on-failure
```

## Front Ethernet management

The [PHY service](Drivers/DP83867/phy.c) replaces the single-byte diagnostic probe with the shared eight-byte SPI protocol. It is linked into Appli and starts disabled. MAIN U20 pins 33 and 35 have 10 kΩ pull-downs R609 and R610 in the [saved netlist](../../hardware/studio/MAIN/netlist.xml). Expect address zero on this private MDIO bus. Read STRAP_STS1 at 0x006E to confirm the RGZ address, RGMII mode, duplex and auto-negotiation before touching the delay configuration. See [TI table 8-38](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=85). The physical strap voltages still require measurement. Reset, address change, failed turnaround, controller errors or bad register readback require a new qualification cycle. The host test in [tests/phy.c](tests/phy.c) exercises those status and configuration checks.

See the [MDIO interface](../../fpga/rtl/ethernet/README.md) for the clock assumptions and register sequence. This build can observe negotiation through the new RTL. On SPI failure, shutdown retries are spaced by at least 50 ms. FPGA loopback covers the management mailbox and independent audio grant. The [wired service](Services/wired.c) exchanges up to four body bytes per main-loop pass. It handles ARP and unicast ICMP echo on the isolated FPGA reset address 192.0.2.1. A lost SPI acknowledgement or a 100 ms stall forces PHY requalification. The [host test](tests/wired.c) checks the pipelined exchange and frame handling. Production addressing, authenticated wired recovery, serving the console and DAW session setup remain open.

## CORE watchdog

The foreground loop samples the inlet, fan and AC detector every 100 ms. The [supervisor loop](BETTY/Appli/Src/main.c) separately targets a 4 ms interval. It snapshots the last complete FX3 request with interrupts briefly masked. The [USB observation service](Services/fx_supervisor_service.c) clears COMPUTER enumeration and speed after 30 ms without a fresh request. USB configuration supplies no evidence of PD, AC or rail health. HOST observations stay independent. The current board inputs remain unqualified and USB permission stays off. Measure worst-case scheduling with SPI, Ethernet and diagnostics active before enabling grants.

The watchdog check runs on the supervisor schedule and spaces output edges at least 100 ms apart. Before changing PG7 it requires a nonzero power decision and matching FPGA lease readback within two tick milliseconds. A limited grant requires both lease words. Once service begins, a failed check or a gap over 250 ms freezes PG7 until supervisor restart. Either edge would service U75. A frozen output lets the external timer expire and cannot guarantee immediate mute.

The current build supplies unqualified limits and no live power grant, so PG7 stays low. Check reset release, timeout, and loss of HOST permission with hardware before enabling loads. The [policy tests](tests/power.c) exercise software timing and lease rejection only.

## USB / PD diagnostics

The application includes a debugger-triggered, read-only [TPS25751 monitor](Services/pd_monitor.c) for MAIN U5 on I2C1 at seven-bit address `0x21`. An observation captures two complete sets of counted reads. At startup only register `0x03` is read until the controller reports application mode. No register is written. A baseline with both contract events low must precede a new observation with a fresh consumer contract event on COMPUTER. A pre-existing latched event is stale. The monitor does not clear interrupts or set the event mask.

The separate `host_pd_probe_requested` debugger flag reads U103 at `0x20` through U106. It checks the source configuration, one 5 V / 3 A offer, PP5V status, VIN supply and faults. Read-only diagnostics cannot authorize output. U82 moved to `0x24`. Check the A2 strap before using this build. The application does not drive P17. See the [HOST sequence](../../docs/architecture/USB-POWER.md#host-detector-and-accessory-supply).

The [register fixture](tests/pd_monitor.c) rejects source events, role swaps, unexpected U98 configuration, active PP5V and path faults. It checks the PP3 input, both target sink contracts, interrupted exchanges, incorrect event masks, role changes, invalid positions and current mismatch. The monitor can miss a transition between reads and has no authority to enable power. The application keeps the qualification limits at zero. Independent hardware must qualify cold start, protect the power path and cut it off on a fault. See the [C3 power review](../../hardware/docs/MAIN-POWER-REVIEW.md#i2c1-addresses-and-usb-startup).

[System behaviour and USB roles](../README.md) · [ESP32 radio](../esp32/README.md) · [Windows software](../../software/README.md)

## Boot storage probe

Use the Boot image with U88 in standard SPI mode. Set `u88_probe_address` to the byte offset and then set `u88_probe_requested` in the debugger. Wait for the loop to complete before checking `u88_probe_valid`. Ignore old bytes on failure. Successful reads put 16 bytes in `u88_probe_bytes`. The application image has no access through this driver.

The [Winbond W25Q512JV datasheet](https://www.mouser.com/datasheet/2/949/W25Q512JV_SPI_RevB_06252019_KMS-2487502.pdf) identifies the IQ variant in section 8.1.1. The driver requires EF 40 20, rejects a busy device and uses 0Ch with a four-byte address and eight dummy clocks per section 8.2.13. The [host fixture](tests/storage.c) checks command fields and error handling. Check CS timing, clock rate, actual bytes and recovery from warm reset on hardware. No mode changes, erases or writes are issued.

## PHONES LEVEL verification

The HP 10 kOhm linear RV1 wiper reaches MAIN J104.2 through W04. R229 (1 kOhm) feeds C345 (100 nF) and CORE J401.F10 via J301.F10. MAIN C3 source adds R704 (100 kOhm) from LEVEL_ADC to ground. Inspect the regenerated MAIN netlist before assembly. An unplugged W04 gives a nominal 10 ms discharge time constant with the MAIN and CORE connector seated. The 100 kOhm load reduces the ideal midpoint to 48.31% of reference and the high endpoint to 99.01%. These are circuit estimates before ADC loading, tolerances and leakage.

Check `level_valid` and `level_raw` together. A high reading cannot distinguish a broken ground wire from the knob at maximum. Verify the physical minimum direction, open wires, start-up transients and ADC reference before connecting a gain policy. No conversion controls live gain. The [test](tests/level.c) covers every 12-bit result, invalid data, calibration failure and conversion errors.
