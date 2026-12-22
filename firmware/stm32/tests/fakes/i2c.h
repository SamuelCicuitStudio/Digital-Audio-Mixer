// SPDX-License-Identifier: MIT
#pragma once
#include "spi.h"
extern unsigned hi2c1;
enum { I2C_MEMADD_SIZE_8BIT=1 };
HAL_StatusTypeDef HAL_I2C_Mem_Read(void *, uint16_t, uint16_t, uint16_t, uint8_t *, uint16_t, uint32_t);
