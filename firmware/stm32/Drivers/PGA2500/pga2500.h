// SPDX-License-Identifier: MIT
#pragma once
#include <stdbool.h>
#include <stdint.h>

enum pga2500_bank { PGA_FLEX_01_06, PGA_FLEX_07_12 };
enum pga2500_result { PGA_OK, PGA_INVALID, PGA_TRANSFER_FAILED, PGA_READBACK_FAILED };
enum { PGA_COUNT = 6, PGA_BYTES = 2 * PGA_COUNT };
struct pga2500_channel {
    uint8_t gain_db;    // 0 or 10 through 65
    uint8_t gpo;        // D1 through D4, bit zero first in the mask
    bool disable_dc_servo, common_mode_servo, lower_overload_threshold;
};
// Each exchange owns one complete CS-low interval. The caller serializes SPI2.
typedef bool (*pga2500_exchange)(void *, enum pga2500_bank,
                                 uint8_t tx[PGA_BYTES], uint8_t rx[PGA_BYTES]);
// Caller must hold external mute and output inhibit until all required banks verify.
// A failed transfer can latch partial data. Never infer a safe state from failure.
enum pga2500_result pga2500_write_verified(enum pga2500_bank bank,
        const struct pga2500_channel channels[PGA_COUNT], pga2500_exchange io, void *context);
