// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>
#include <stdbool.h>
#define BETTY_U82_ADDR 0x24u

bool u82_read(uint8_t reg, uint8_t *value);
