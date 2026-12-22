// SPDX-License-Identifier: MIT
#pragma once

// U88 boot flash. These are serial opcodes and response fields.

// Read JEDEC manufacturer, memory type and capacity.
#define W25Q_READ_ID 0x9fu
// Read status register 1 without changing the write enable latch.
#define W25Q_READ_SR1 0x05u
// SR1 bit 0 is set while a program or erase is in progress.
#define W25Q_SR1_BUSY 0x01u
// Read using a four-byte address and eight dummy clocks.
#define W25Q_FAST_READ_4B 0x0cu
// First JEDEC response byte identifies Winbond.
#define W25Q_MANUFACTURER 0xefu
// Second JEDEC response byte identifies the expected memory type.
#define W25Q_MEMORY_TYPE 0x40u
// Third JEDEC response byte identifies the 512 Mbit device.
#define W25Q_CAPACITY_ID 0x20u
