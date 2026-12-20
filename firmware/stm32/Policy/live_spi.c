// SPDX-License-Identifier: MIT
#include "live_spi.h"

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
