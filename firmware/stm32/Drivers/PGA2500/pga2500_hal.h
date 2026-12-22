// SPDX-License-Identifier: MIT
#pragma once
#include "pga2500.h"

bool pga2500_spi2(void *context, enum pga2500_bank bank,
                  uint8_t tx[PGA_BYTES], uint8_t rx[PGA_BYTES]);
