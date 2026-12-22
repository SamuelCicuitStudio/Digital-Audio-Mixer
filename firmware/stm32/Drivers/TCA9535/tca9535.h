// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>
#include <stdbool.h>
#define BETTY_U82_ADDR 0x24u

struct u82_port1 { uint8_t direction, polarity, input; };
bool u82_read_port1(struct u82_port1 *out);
