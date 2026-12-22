// SPDX-License-Identifier: MIT
#include "cirrus.h"
#include "cirrus_registers.h"

// DS1314F2 figs 4-38/39 and DS1317F1 figs 4-46/47.
// R/W, 15 address bits, 16 padding clocks, then a 16-bit register.
static bool exchange(const struct cirrus_bus *bus, enum cirrus_device device,
                     uint16_t reg, uint16_t data, uint16_t *result)
{
    if (!bus || !bus->transfer || (unsigned)device >= CIRRUS_COUNT || (reg & CIRRUS_INVALID_ADDRESS_BITS))
        return false;
    uint8_t tx[CIRRUS_BYTES] = {
        (uint8_t)((result ? CIRRUS_READ_BIT : 0u) | (reg >> 8)), (uint8_t)reg,
        0, 0, (uint8_t)(data >> 8), (uint8_t)data
    };
    uint8_t rx[CIRRUS_BYTES] = {0};
    if (!bus->transfer(bus->context, device, tx, rx)) return false;
    if (result) *result = (uint16_t)((rx[4] << 8) | rx[5]);
    return true;
}

bool cirrus_read(const struct cirrus_bus *bus, enum cirrus_device device,
                 uint16_t reg, uint16_t *value)
{
    return value && exchange(bus, device, reg, 0, value);
}

bool cirrus_write(const struct cirrus_bus *bus, enum cirrus_device device,
                  uint16_t reg, uint16_t value)
{
    return reg != CIRRUS_DEVICE_ID && exchange(bus, device, reg, value, 0);
}

bool cirrus_identify(const struct cirrus_bus *bus, enum cirrus_device device)
{
    uint16_t id;
    return cirrus_read(bus, device, CIRRUS_DEVICE_ID, &id) &&
           id == (device <= CS5308_ADC1 ? CIRRUS_ADC_ID : CIRRUS_DAC_ID);
}
