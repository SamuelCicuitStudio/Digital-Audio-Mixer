// SPDX-License-Identifier: MIT
#pragma once

// CS5308 and CS4308 SPI register interface. DS1314F2 and DS1317F1.
// Only device identification is currently selected by the driver.

// Read-only 16-bit device identity. Never write this address.
#define CIRRUS_DEVICE_ID 0x0000u
// Expected DEVICE_ID for either capture converter.
#define CIRRUS_ADC_ID 0x5308u
// Expected DEVICE_ID for either playback converter.
#define CIRRUS_DAC_ID 0x4308u
// Reject odd addresses and addresses using the command direction bit.
#define CIRRUS_INVALID_ADDRESS_BITS 0x8001u
// Set bit 7 of the first SPI byte for a register read.
#define CIRRUS_READ_BIT 0x80u
