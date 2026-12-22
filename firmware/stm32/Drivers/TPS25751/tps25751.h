// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>
#include <stdbool.h>
#define BETTY_U5_ADDR 0x21u
#define BETTY_U103_ADDR 0x20u

unsigned u5_read(void *bus, uint8_t reg, uint8_t *data, unsigned size);
unsigned u103_read(void *bus, uint8_t reg, uint8_t *data, unsigned size);
