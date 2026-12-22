// SPDX-License-Identifier: MIT
#pragma once
#include <stdbool.h>
#include <stdint.h>

enum cirrus_device { CS5308_ADC0, CS5308_ADC1, CS4308_DAC0, CS4308_DAC1, CIRRUS_COUNT };
enum { CIRRUS_BYTES = 6 };
typedef bool (*cirrus_exchange)(void *, enum cirrus_device, uint8_t *, uint8_t *);
struct cirrus_bus { cirrus_exchange transfer; void *context; };
bool cirrus_read(const struct cirrus_bus *, enum cirrus_device, uint16_t reg, uint16_t *value);
bool cirrus_write(const struct cirrus_bus *, enum cirrus_device, uint16_t reg, uint16_t value);
bool cirrus_identify(const struct cirrus_bus *, enum cirrus_device);
bool cirrus_spi4(void *, enum cirrus_device, uint8_t *tx, uint8_t *rx);
