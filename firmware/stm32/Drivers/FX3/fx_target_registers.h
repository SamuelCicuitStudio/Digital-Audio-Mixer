// SPDX-License-Identifier: MIT
#pragma once

// U96 acts as I2C master. STM32 I2C2 is the target. The mailbox uses
// fixed frames with no register index. Keep frame sizes in the shared protocol.
#include "../../../../protocol/fx_supervisor.h"
#include "i2c.h"

// I2C2 RXDR receives FX_QUERY bytes. TXDR returns FX_REPLY bytes through HAL.
#define FX_TARGET_BUS (&hi2c2)
// I2C2 OAR1 uses the seven-bit shared address in bits 7:1.
#define FX_TARGET_OAR1 (FX_TARGET << 1)
