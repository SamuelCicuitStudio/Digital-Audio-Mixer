// SPDX-License-Identifier: MIT
#ifndef BETTY_CONTROL_H
#define BETTY_CONTROL_H
#include "power_policy.h"

// Supervisor observations only. Never copy these flags from a client command.
enum ingress { LINK_NONE, LINK_AP, LINK_STA, LINK_ETHERNET, LINK_USB_NET, LINK_RACK };
struct control_session {
    enum ingress path;
    bool current, authenticated_admin, paired_unit, management_ready;
};
enum setup_action { SETUP_NONE, SETUP_HOTSPOT, SETUP_NETWORK_DEFAULTS };
struct setup_key {
    uint32_t changed, pressed;
    bool initialized, raw, stable, armed;
};
bool betty_usb_management(const struct plan *power, bool network_ready);
bool betty_allow_wired_only(const struct control_session *session);
enum setup_action betty_setup_sample(struct setup_key *key, uint32_t ms, bool down);
#endif
