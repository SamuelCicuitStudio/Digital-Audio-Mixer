// SPDX-License-Identifier: MIT
#include "radio_recovery.h"

static enum radio_phase enter(struct radio_recovery *r, uint32_t now, enum radio_phase phase)
{
    r->since = now;
    return r->phase = phase;
}

enum radio_phase radio_decide(struct radio_recovery *r, uint32_t now, struct radio_inputs in)
{
    while (r->count && now - r->retries[0] >= 60000u) {
        --r->count;
        for (unsigned i = 0; i < r->count; ++i) r->retries[i] = r->retries[i+1];
    }
    if (r->phase == RADIO_LOCKOUT) {
        if (!in.retry || !in.admitted || in.updating || in.wired_only || r->count == 3)
            return RADIO_LOCKOUT;
        r->retries[r->count++] = now;
        return enter(r, now, RADIO_RESET);
    }
    if (!in.admitted || in.wired_only) return enter(r, now, RADIO_OFF);
    if (in.updating) {
        r->last_progress = r->since = now;
        return r->phase;
    }
    switch (r->phase) {
    case RADIO_OFF:
        return enter(r, now, RADIO_RESET);
    case RADIO_RESET:
        if (now - r->since >= 20u && !in.en_high) return enter(r, now, RADIO_BOOT);
        if (now - r->since < 100u) return RADIO_RESET;
        return enter(r, now, RADIO_LOCKOUT);
    case RADIO_BOOT:
        if (in.en_high && now - r->since >= 1000u) {
            r->last_progress = now;
            r->waiting = true;
            return enter(r, now, RADIO_MONITOR);
        }
        if (now - r->since < 1500u) return RADIO_BOOT;
        break;
    case RADIO_MONITOR:
        if (in.heartbeat_seen && now - in.heartbeat_ms < now - r->last_progress) {
            r->last_progress = in.heartbeat_ms;
            r->waiting = false;
        }
        // Allow selection, function enable and the first heartbeat pair.
        if (in.en_high && now - r->last_progress < (r->waiting ? 2000u : 1250u))
            return RADIO_MONITOR;
        break;
    default:
        return enter(r, now, RADIO_LOCKOUT);
    }
    if (r->count == 3) return enter(r, now, RADIO_LOCKOUT);
    r->retries[r->count++] = now;
    return enter(r, now, RADIO_RESET);
}
