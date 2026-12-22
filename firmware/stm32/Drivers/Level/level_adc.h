// SPDX-License-Identifier: MIT
#pragma once
#include <stdbool.h>
#include <stdint.h>

bool level_adc_start(void);
bool level_adc_read(uint16_t *raw);
