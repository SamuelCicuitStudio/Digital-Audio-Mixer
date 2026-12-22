# STM32 · Mixer supervisor

**Planned session library.** U2 validates the active user, mixer IDs, patch, power exclusions and expected revision. Use [U88 user storage](../../docs/architecture/SESSIONS.md#proposed-storage-on-main) independently of firmware A/B and boot metadata. Confirm a save only after verification and maintain a recoverable previous generation. Enforce the same permissions for the browser and installed app. Flash persistence, import validation, export and muted live recall are open.

**Supervisor firmware** · U2 on CORE, STM32H7S3L8H6. Open [BETTY.ioc](BETTY/BETTY.ioc) in STM32CubeMX. Keep the generated CMake project in `firmware/stm32/BETTY`. This folder owns the mixer’s decisions about power, control and USB.

| Start here | Responsibility |
| --- | --- |
| [Boot](BETTY/Boot/Src/main.c) | Boot image startup. The eventual recovery and verified handover still require integration. |
| [Appli](BETTY/Appli/Src/main.c) | Application startup, generated peripherals and the supervisor loop. |
| [Policy](Policy) | Handwritten power admission, cooling, access control, FPGA SPI, WAV and update rules. The [STATUS format](Policy/front_status.h) is also read by the ESP32. |
| [USB profiles](Policy/usb_audio.c) | Capture and playback maps, disabled slots, 24-bit packet budgets and explicit feedback requirements. Run the [Windows comparison](../../software/BETTY-Audio/README.md) after a change. |
| [Tests](tests) | Offline C tests of the policies. They run on a development computer. |
| [Pin review](pins/pin-evidence.csv) | Compare U2 and radio U3 with the IOC, board and source using [check_pins.py](../../scripts/firmware/stm32/pins/check_pins.py). |

**Supply configuration** · [MAIN sheet 35](../../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=35) uses U2’s internal LDO. Keep `RCC.SupplySource=PWR_LDO_SUPPLY` in the IOC and verify the [generated Boot initialization](BETTY/Boot/Src/stm32h7rsxx_hal_msp.c) after every CubeMX export. [Check the supply connections](../../hardware/docs/MAIN-POWER-REVIEW.md#stm32-supervisor-supply) alongside the pin list. The external SMPS inductor is absent.

## Verify from the repository root

```powershell
cmake -P firmware/stm32/verify-arm.cmake
python -B scripts/firmware/stm32/pins/check_pins.py
```

Use Arm GNU, CMake and Ninja. Boot and Appli are separate build targets and overlap in internal flash. Never flash them as a pair. Appli now links HAL_HCD_Init and excludes the STM32 device stack. PM5/PM6 serve HOST only. The current pin evidence covers 60 assigned signals including SWD. Retain STM32H7S3L8 while evaluating storage, DMA, audio and recovery. The host-mode Debug application uses 55,132 of 65,536 internal flash bytes, leaving 10,404 bytes. The linker reports 5,020 bytes of RAM and 1,536 bytes of DTCM allocated. These figures exclude runtime stack peaks and future class buffers. Repeat size and RAM high-water checks with the actual USB classes before considering a smaller device.

## Front Ethernet management

The [PHY service](Policy/phy.c) replaces the single-byte diagnostic probe with the shared eight-byte SPI protocol. It is linked into Appli and starts disabled. MAIN U20 pins 33 and 35 have 10 kΩ pull-downs R609 and R610 in the [saved netlist](../../hardware/studio/MAIN/netlist.xml). Expect address zero on this private MDIO bus. Read STRAP_STS1 at 0x006E to confirm the RGZ address, RGMII mode, duplex and auto-negotiation before touching the delay configuration. See [TI table 8-38](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf#page=85). The physical strap voltages still require measurement. Reset, address change, failed turnaround, controller errors or bad register readback require a new qualification cycle. The host test in [tests/phy.c](tests/phy.c) exercises those status and configuration checks.

See the [MDIO interface](../../fpga/rtl/ethernet/README.md) for the clock assumptions and register sequence. This build can observe negotiation through the new RTL. On SPI failure, shutdown retries are spaced by at least 50 ms. FPGA loopback covers the management mailbox and independent audio grant. The [wired service](Policy/wired.c) exchanges up to four body bytes per main-loop pass. It handles ARP and unicast ICMP echo on the isolated FPGA reset address 192.0.2.1. A lost SPI acknowledgement or a 100 ms stall forces PHY requalification. The [host test](tests/wired.c) checks the pipelined exchange and frame handling. Production addressing, authenticated wired recovery, serving the console and DAW session setup remain open.

## CORE watchdog

The foreground loop samples power and cooling every 100 ms. Before changing PG7 it requires a nonzero power decision and matching FPGA lease readback within two tick milliseconds. A limited grant requires both lease words. Once service begins, a failed check or a gap over 250 ms freezes PG7 until supervisor restart. Either edge would service U75. A frozen output lets the external timer expire and cannot guarantee immediate mute.

The current build supplies unqualified limits and no live power grant, so PG7 stays low. Check reset release, timeout, and loss of HOST permission with hardware before enabling loads. The [policy tests](tests/power.c) exercise software timing and lease rejection only.

## USB / PD diagnostics

The application includes a debugger-triggered, read-only [TPS25751 monitor](Policy/pd_monitor.c) for MAIN U5 on I2C1 at seven-bit address `0x21`. An observation captures two complete sets of counted reads. At startup only register `0x03` is read until the controller reports application mode. No register is written. A baseline with both contract events low must precede a new observation with a fresh consumer contract event on COMPUTER. A pre-existing latched event is stale. The monitor does not clear interrupts or set the event mask.

The separate `host_pd_probe_requested` debugger flag reads U103 at `0x20` through U106. It checks the source configuration, one 5 V / 3 A offer, PP5V status, VIN supply and faults. Read-only diagnostics cannot authorize output. U82 moved to `0x24`. Check the A2 strap before using this build. The application does not drive P17. See the [HOST sequence](../../docs/architecture/USB-POWER.md#host-detector-and-accessory-supply).

The [register fixture](tests/pd_monitor.c) rejects source events, role swaps, unexpected U98 configuration, active PP5V and path faults. It checks the PP3 input, both target sink contracts, interrupted exchanges, incorrect event masks, role changes, invalid positions and current mismatch. The monitor can miss a transition between reads and has no authority to enable power. The application keeps the qualification limits at zero. Independent hardware must qualify cold start, protect the power path and cut it off on a fault. See the [C3 power review](../../hardware/docs/MAIN-POWER-REVIEW.md#i2c1-addresses-and-usb-startup).

[System behaviour and USB roles](../README.md) · [ESP32 radio](../esp32/README.md) · [Windows software](../../software/README.md)
