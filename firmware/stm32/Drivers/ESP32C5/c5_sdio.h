// SPDX-License-Identifier: MIT
#pragma once
#include <stdbool.h>
#include <stdint.h>

// Adapter for an already enumerated SDIO function 1.
typedef bool (*c5_transfer)(void *bus, bool write, uint8_t index, uint8_t *data);
bool c5_cmd52(void *bus, bool write, uint8_t index, uint8_t *data);
