// SPDX-License-Identifier: MIT
#pragma once
#include <stdbool.h>
#include <stdint.h>

enum { U88_CAPACITY = 64u * 1024u * 1024u, U88_MAX_READ = 256 };
bool u88_identify(void);
// Single indirect transfer. Discard the entire buffer on failure.
bool u88_read(uint32_t address, uint8_t *data, uint32_t length);
