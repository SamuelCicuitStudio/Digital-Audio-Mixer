// SPDX-License-Identifier: MIT
#pragma once

// U3 SDIO. Function 0 common register addresses come from the STM32 LL header.
// Shared mailbox offsets are defined once in protocol/radio_status.h.

// CMD5 OCR bit 20 requests 3.2 to 3.3 V operation. Keep S18R clear.
#define C5_OCR_SUPPLY (1u << 20)
// Read R4 bits 30:28 for the number of I/O functions.
#define C5_OCR_FUNCTIONS 0x70000000u
// Read R4 bit 31 to detect completion of card initialization.
#define C5_OCR_READY 0x80000000u
// Read and update CCCR IOEx in function 0. Preserve other function enables.
#define C5_IO_ENABLE SDMMC_SDIO_CCCR0_SD_BYTE2
// Read CCCR IORx in function 0 to confirm function readiness.
#define C5_IO_READY SDMMC_SDIO_CCCR0_SD_BYTE3
// Bit 1 selects the ESP32 mailbox function in IOEx and IORx.
#define C5_FUNCTION_BIT (1u << 1)
// Function 1 CMD52 base of the first shared byte bank.
#define C5_SHARED_BASE 0x06cu
// Contiguous byte count starting at C5_SHARED_BASE.
#define C5_SHARED_SIZE 12u
