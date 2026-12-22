// SPDX-License-Identifier: MIT
#include "live_spi.h"
#include "power_policy.h"

static uint8_t crc(const uint8_t *bytes) {
    uint8_t state = 0;
    for (unsigned i = 0; i < 7; ++i) {
        state ^= bytes[i];
        for (unsigned bit = 0; bit < 8; ++bit)
            state = (uint8_t)((state << 1) ^ ((state & 128u) ? 7u : 0u));
    }
    return state;
}

void betty_live_frame(uint8_t out[8], bool write, uint16_t address, uint32_t value) {
    out[0] = write ? 0xa2 : 0x51;
    out[1] = (uint8_t)(address >> 8);
    out[2] = (uint8_t)address;
    for (unsigned i = 0; i < 4; ++i)
        out[i + 3] = (uint8_t)(value >> (24u - 8u*i));
    out[7] = crc(out);
}

bool betty_live_reply(const uint8_t in[8], uint16_t previous, uint32_t *value) {
    if (!in || !value || in[0] != 0xc1 || in[1] != previous >> 8 ||
        in[2] != (uint8_t)previous || in[7] != crc(in)) return false;
    *value = ((uint32_t)in[3] << 24) | ((uint32_t)in[4] << 16) |
             ((uint32_t)in[5] << 8) | in[6];
    return true;
}

bool betty_live_read_snapshot(struct betty_live_snapshot *out,
                             betty_live_exchange exchange, void *context) {
    static const uint16_t addr[] = {
        BETTY_LIVE_RUN, BETTY_POLICY_ADDR, BETTY_LIMITED_ACK, BETTY_LIVE_USB,
        BETTY_LIMITED_ACK, BETTY_POLICY_ADDR, BETTY_LIVE_RUN
    };
    uint8_t tx[BETTY_LIVE_BYTES], rx[BETTY_LIVE_BYTES];
    uint32_t words[6];
    if (!out) return false;
    *out = (struct betty_live_snapshot){0};
    if (!exchange) return false;
    for (unsigned i=0; i<sizeof addr/sizeof addr[0]; ++i) {
        betty_live_frame(tx, false, addr[i], 0);
        if (!exchange(context, tx, rx)) return false;
        /* The reply belongs to the preceding request. The final RUN read
           flushes the last power response without acquiring a lease. */
        if (i && !betty_live_reply(rx, addr[i-1], &words[i-1])) return false;
    }
    if (words[1]!=words[5] || words[2]!=words[4]) return false;
    *out = (struct betty_live_snapshot){words[0],words[3],words[1],words[2]};
    return true;
}

bool betty_live_cue(enum betty_listen mode, uint8_t source, uint16_t q15,
                    uint32_t *word) {
    static const uint8_t count[] = {1, 12, 14, 1};
    if (!word || (unsigned)mode > BETTY_STEREO || source >= count[mode] ||
        q15 > 32768) return false;
    *word = ((uint32_t)q15 << 16) | ((uint32_t)mode << 4) | source;
    return true;
}

bool betty_live_suggestion(uint32_t rate, uint8_t bus, uint32_t status,
                           uint32_t *hz) {
    const uint32_t span = status & 65535u;
    if (!hz || (rate != 48000 && rate != 96000) || bus >= 14 ||
        (status >> 28) != bus || span < 48) return false;
    uint32_t f = (rate * 16u + span/2u) / span;
    if (f < 20 || f > 20000) return false;
    *hz = f;
    return true;
}

enum betty_lamp betty_front_status(const struct betty_indications *in)
{
    if (!in || !in->fresh) return BTY_UNKNOWN;
    if (in->fault) return BTY_FAULT;
    if (in->updating) return BTY_UPDATING;
    if (in->restricted) return BTY_WAITING;
    if (in->identifying) return BTY_IDENTIFY;
    if (in->usb) return BTY_USB;
    if (in->network) return BTY_NETWORK;
    return in->ready ? BTY_LOCAL : BTY_UNKNOWN;
}
