// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>
#include <stdbool.h>
#include "live_spi.h"

bool live_exchange(void *context, uint8_t tx[8], uint8_t rx[8]);
