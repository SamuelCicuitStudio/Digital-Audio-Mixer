// SPDX-License-Identifier: MIT
#include "control.h"

// USB network readiness requires separate confirmation from the device stack.
// Never infer a management session from a cable, audio endpoints or PD alone.
bool betty_usb_management(const struct plan *power, bool network_ready) {
    return power && power->mode == COMPUTER_AUDIO && power->want_data == UFP &&
           (power->limited ? (power->fpga >> 24)==0xb9u :
            (power->fpga & (UAC_DEVICE | POWER_ONLY)) == UAC_DEVICE) && network_ready;
}

bool betty_allow_wired_only(const struct control_session *s) {
    return s && s->current && s->authenticated_admin && s->paired_unit &&
           s->management_ready && (s->path == LINK_ETHERNET || s->path == LINK_USB_NET);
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
