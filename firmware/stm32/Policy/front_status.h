// SPDX-License-Identifier: MIT
// Supervisor -> radio indication only. Never an input to the power or audio policy.
#ifndef BETTY_FRONT_STATUS_H
#define BETTY_FRONT_STATUS_H
#include <stdbool.h>
#include <stdint.h>

enum betty_lamp {
    BTY_UNKNOWN, BTY_FAULT, BTY_UPDATING, BTY_WAITING, BTY_IDENTIFY,
    BTY_USB, BTY_NETWORK=7, BTY_LOCAL
};

struct betty_indications {
    bool fresh, fault, updating, restricted, identifying, usb, network, ready;
};

enum betty_lamp betty_front_status(const struct betty_indications *in);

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
