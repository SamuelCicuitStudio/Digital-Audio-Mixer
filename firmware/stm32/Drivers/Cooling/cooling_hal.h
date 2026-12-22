// SPDX-License-Identifier: MIT
#pragma once
#include <stdbool.h>
#include <stdint.h>

bool cooling_hw_start(void);
bool cooling_read_inlet(uint16_t *sample);
void cooling_set_fan(uint8_t duty_pct);
void cooling_tach_edge(uint16_t pin);
uint32_t cooling_tach_count(void);
