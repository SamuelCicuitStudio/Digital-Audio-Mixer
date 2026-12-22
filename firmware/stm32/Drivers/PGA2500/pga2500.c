// SPDX-License-Identifier: MIT
#include "pga2500.h"
#include "pga2500_registers.h"
#include <string.h>

// TI SBOS289A figures 2 and 5. Send the farthest part first, MSB first.
enum pga2500_result pga2500_write_verified(enum pga2500_bank bank,
        const struct pga2500_channel channels[PGA_COUNT], pga2500_exchange io, void *context)
{
    uint8_t frame[PGA_BYTES], tx[PGA_BYTES], rx[PGA_BYTES];
    if (!channels || !io || (unsigned)bank > PGA_FLEX_07_12) return PGA_INVALID;
    for (unsigned i = 0; i < PGA_COUNT; ++i) {
        const struct pga2500_channel *c = &channels[i];
        if (c->gpo > PGA2500_GPO_MASK || c->gain_db > 65 || (c->gain_db && c->gain_db < 10))
            return PGA_INVALID;
        unsigned offset = 2 * (PGA_COUNT - 1 - i);
        frame[offset] = (uint8_t)((c->disable_dc_servo << PGA2500_DC_DISABLE_SHIFT) | (c->common_mode_servo << PGA2500_CM_SERVO_SHIFT)
                          | (c->lower_overload_threshold << PGA2500_OVERLOAD_SHIFT) | c->gpo);
        frame[offset + 1] = c->gain_db ? (uint8_t)(c->gain_db - PGA2500_GAIN_OFFSET) : 0;
    }
    // SDO returns the preceding register contents. Reapply the same settings.
    for (unsigned pass = 0; pass < 2; ++pass) {
        memcpy(tx, frame, sizeof tx);
        memset(rx, 0xff, sizeof rx);
        if (!io(context, bank, tx, rx)) return PGA_TRANSFER_FAILED;
    }
    return memcmp(rx, frame, sizeof rx) ? PGA_READBACK_FAILED : PGA_OK;
}
