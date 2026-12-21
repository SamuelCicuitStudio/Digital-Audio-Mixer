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

static bool native_budget(const struct betty_transport_sample *s) {
    if (!s->power_ok || !s->computer_full || !s->cable_data_ok ||
        !s->required_mw || s->available_mw < s->required_mw || s->exporting)
        return false;
    /* AC still requires an approved system budget. USB-only is local.
       An unapproved cable or sink path cannot be rescued by a bigger PDO. */
    if (s->ac) return true;
    if (s->linked || !s->contract_valid || s->contract_mv != 20000u ||
        s->contract_ma < 3000u || s->contract_ma > 5000u ||
        s->cable_ma < s->contract_ma || s->path_ma < s->contract_ma)
        return false;
    return s->available_mw <= (uint32_t)s->contract_mv * s->contract_ma / 1000u;
}

uint32_t betty_transport_step(struct betty_transport *ctx,
        const struct betty_transport_sample *s, uint16_t new_session) {
    if (!ctx) return 0;
    if (!s || !s->crc_valid || !s->attachment || !s->tunnel || !native_budget(s) ||
        !s->sai_stopped || !s->operator_request || s->now_ms - s->observed_ms > 2u ||
        !(s->fpga & 1u)) goto revoke;
    const uint16_t echo = (uint16_t)(s->fpga >> 16);
    const uint32_t bits = s->fpga & 255u;
    if (ctx->phase == BETTY_IDLE) {
        if (!new_session || new_session == ctx->session || new_session == echo ||
            (bits & 0x7eu)) goto revoke;
        ctx->attachment = s->attachment;
        ctx->session = new_session;
        ctx->phase = BETTY_OFFER;
        ctx->started_ms = s->now_ms;
    } else {
        if (new_session || s->attachment != ctx->attachment ||
            s->now_ms - ctx->previous_ms >= 8u ||
            (ctx->phase != BETTY_PCIE && s->now_ms - ctx->started_ms >= 2000u))
            goto revoke;
        if (echo != ctx->session || (bits & 0x80u) || !(bits & 2u)) goto revoke;
        if (ctx->phase == BETTY_OFFER && (bits & 4u)) ctx->phase = BETTY_PREFILL;
        if (ctx->phase >= BETTY_PREFILL && !(bits & 4u)) goto revoke;
        if (ctx->phase == BETTY_PREFILL && (bits & 0x18u) == 0x18u)
            ctx->phase = BETTY_COMMIT;
        if (ctx->phase >= BETTY_COMMIT && !(bits & 8u)) goto revoke;
        if (ctx->phase == BETTY_COMMIT && (bits & 0x60u) == 0x60u)
            ctx->phase = BETTY_PCIE;
        if (ctx->phase == BETTY_PCIE && (bits & 0x60u) != 0x60u) goto revoke;
    }
    ctx->previous_ms = s->now_ms;
    return (ctx->phase >= BETTY_COMMIT ? 0xb7030000u : 0xb7010000u) | ctx->session;
revoke:
    ctx->phase = BETTY_IDLE;
    return 0;
}

enum betty_lamp betty_front_status(const struct betty_transport *ctx,
    const struct betty_indications *in)
{
    if (!ctx || !in || !in->fresh) return BTY_UNKNOWN;
    if (in->fault || (unsigned)ctx->phase > BETTY_PCIE ||
        (ctx->phase == BETTY_PCIE && (in->usb || in->restricted)))
        return BTY_FAULT;
    if (in->updating) return BTY_UPDATING;
    if (in->restricted || (ctx->phase != BETTY_IDLE && ctx->phase != BETTY_PCIE))
        return BTY_WAITING;
    if (in->identifying) return BTY_IDENTIFY;
    if (in->usb) return BTY_USB;
    if (ctx->phase == BETTY_PCIE) return BTY_NATIVE;
    if (in->network) return BTY_NETWORK;
    return in->ready ? BTY_LOCAL : BTY_UNKNOWN;
}
