// SPDX-License-Identifier: MIT
#include "control.h"

bool betty_allow_wired_only(const struct control_session *s) {
    return s && s->current && s->authenticated_admin && s->paired_unit &&
           s->management_ready && s->path == LINK_ETHERNET;
}

bool betty_set_wired_only(struct radio_mode *m, const struct control_session *s, bool off) {
    if (!m || m->updating || !betty_allow_wired_only(s)) return false;
    m->wired_only = off;
    return true;
}

bool betty_physical_recovery(struct radio_mode *m, enum setup_action action) {
    if (!m || m->updating ||
        (action != SETUP_HOTSPOT && action != SETUP_NETWORK_DEFAULTS)) return false;
    m->wired_only = false;
    return true;
}

// Poll PG10 active low. A held switch at boot must be released before arming.
// Debounce both edges. Classify the press once, on release, using edge times.
enum setup_action betty_setup_sample(struct setup_key *k, uint32_t ms, bool down) {
    if (!k->initialized || down != k->raw) {
        k->initialized = true;
        k->raw = down;
        k->changed = ms;
        return SETUP_NONE;
    }
    if (ms - k->changed < 30u) return SETUP_NONE;
    if (!k->armed) {
        if (!down) k->armed = true;
        return SETUP_NONE;
    }
    if (down == k->stable) return SETUP_NONE;
    k->stable = down;
    if (down) {
        k->pressed = k->changed;
        return SETUP_NONE;
    }
    uint32_t duration = k->changed - k->pressed;
    return duration >= 15000u ? SETUP_NETWORK_DEFAULTS :
           duration >= 5000u ? SETUP_HOTSPOT : SETUP_NONE;
}
