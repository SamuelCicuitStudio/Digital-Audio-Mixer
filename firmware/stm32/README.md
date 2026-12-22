# STM32 · Mixer supervisor

**Planned session library.** U2 validates the active user, mixer IDs, patch, power exclusions and expected revision. Use [U88 user storage](../../docs/architecture/SESSIONS.md#proposed-storage-on-main) independently of firmware A/B and boot metadata. Confirm a save only after verification and maintain a recoverable previous generation. Enforce the same permissions for the browser and installed app. Flash persistence, import validation, export and muted live recall are open.

**Firmware 1 of 2** · U2 on CORE in the redesign, MAIN U2 in C1, STM32H7S3L8H6. Open [BETTY.ioc](BETTY/BETTY.ioc) in STM32CubeMX. Keep the generated CMake project in `firmware/stm32/BETTY`. This folder owns the mixer’s decisions about power, control and USB.

| Start here | Responsibility |
| --- | --- |
| [Boot](BETTY/Boot/Src/main.c) | Boot image startup. The eventual recovery and verified handover still require integration. |
| [Appli](BETTY/Appli/Src/main.c) | Application startup, generated peripherals and the supervisor loop. |
| [Policy](Policy) | Handwritten power admission, cooling, access control, FPGA SPI, WAV and update rules. The [STATUS format](Policy/front_status.h) is also read by the ESP32. |
| [USB profiles](Policy/usb_audio.c) | Capture and playback maps, disabled slots, 24-bit packet budgets and explicit feedback requirements. Run the [Windows comparison](../../software/BETTY-Audio/README.md) after a change. |
| [Tests](tests) | Offline C tests of the policies. They run on a development computer. |
| [Pin review](pins/pin-evidence.csv) | Compare U2 and radio U3 with the IOC, board and source using [check_pins.py](pins/check_pins.py). |

**Supply configuration** · [MAIN sheet 35](../../hardware/studio/MAIN/handoff/BETTY-MAIN.pdf#page=35) uses U2’s internal LDO. Keep `RCC.SupplySource=PWR_LDO_SUPPLY` in the IOC and verify the [generated Boot initialization](BETTY/Boot/Src/stm32h7rsxx_hal_msp.c) after every CubeMX export. [Check the supply connections](../../hardware/MAIN-POWER-REVIEW.md#stm32-supervisor-supply) alongside the pin list. The external SMPS inductor is absent.

## Verify from the repository root

```powershell
cmake -P firmware/stm32/verify-arm.cmake
python -B firmware/stm32/pins/check_pins.py
```

Use Arm GNU, CMake and Ninja. The default outputs stay under `firmware/stm32/build/Boot` and `firmware/stm32/build/Appli`. Boot and Appli are two build targets of this firmware. They currently overlap in internal flash. Never flash the pair. The STM32 owns USB descriptors, PD policy, audio transport selection and communication with both the FPGA and radio. The build checks symbols and pin assignments. UAC2 streaming, actual power switching, boot recovery and live board operation require separate proof.

[System behaviour and USB roles](../README.md) · [ESP32 radio](../esp32/README.md) · [Windows software](../../software/README.md)
