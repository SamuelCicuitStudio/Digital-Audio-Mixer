// SPDX-License-Identifier: MIT
// Supervisor indication and local SW1 delivery. Never audio or power permission.
#ifndef BETTY_RADIO_STATUS_H
#define BETTY_RADIO_STATUS_H
#include <stdbool.h>
#include <stdint.h>

enum betty_lamp {
    BTY_UNKNOWN, BTY_FAULT, BTY_UPDATING, BTY_WAITING, BTY_IDENTIFY,
    BTY_USB, BTY_NETWORK=7, BTY_LOCAL
};

#define BTY_RADIO_IDENT {'B','T','Y',1,3}
// Register 10 belongs to the supervisor. Register 11 echoes the request
// while pending, then reports the result until the supervisor clears 10.
// Assigned wire codes differ by at least four bits.
enum { BTY_SW1_REQUEST=10, BTY_SW1_RECEIPT=11 };
enum betty_sw1 { BTY_IDLE=0, BTY_HOTSPOT=0x5a, BTY_DEFAULTS=0xa5 };
enum { BTY_AP_STARTED=0x33, BTY_DEFAULTS_APPLIED=0xcc, BTY_SW1_FAILED=0x0f };

static inline bool betty_sw1_valid(uint8_t value)
{
    return value == BTY_HOTSPOT || value == BTY_DEFAULTS;
}

static inline bool betty_sw1_finished(uint8_t request, uint8_t response)
{
    return (request == BTY_HOTSPOT && response == BTY_AP_STARTED) ||
           (request == BTY_DEFAULTS && response == BTY_DEFAULTS_APPLIED) ||
           (betty_sw1_valid(request) && response == BTY_SW1_FAILED);
}
enum { BTY_BEAT=5 };
enum { BTY_SEQUENCE=6, BTY_STATUS=7, BTY_INVERSE=8, BTY_COMMIT=9 };

struct betty_lamp_reader {
    uint8_t last;
    unsigned missed;
    enum betty_lamp value;
};

/* Zero sequence disarms the reader. A writer clears 6, writes 7 through
   9 then publishes the new nonzero sequence at 6. Send even if unchanged. */
static inline bool betty_lamp_packet(uint8_t out[4], uint8_t sequence, enum betty_lamp value)
{
    if (!out || !sequence || (unsigned)value > BTY_LOCAL || (value > BTY_USB && value < BTY_NETWORK)) return false;
    out[0] = out[3] = sequence;
    out[1] = (uint8_t)value;
    out[2] = (uint8_t)~out[1];
    return true;
}

/* One poll per 250 ms. Discard a torn read, a bad inverse or an old value.
   Two distinct observations are required after boot or a broken transfer. */
static inline enum betty_lamp betty_lamp_poll(struct betty_lamp_reader *r,
    const uint8_t in[4], uint8_t reread)
{
    if (!in || !reread || reread != in[0] || reread != in[3] ||
        in[1] > BTY_LOCAL || (in[1] > BTY_USB && in[1] < BTY_NETWORK) || (in[1] ^ in[2]) != 255u) {
        r->last = 0;
        r->value = BTY_UNKNOWN;
    } else if (r->last == reread) {
        if (r->missed < 2) ++r->missed;
        if (r->missed == 2) r->value = BTY_UNKNOWN;
    } else {
        r->value = r->last ? (enum betty_lamp)in[1] : BTY_UNKNOWN;
        r->last = reread;
        r->missed = 0;
    }
    return r->value;
}
#endif
