// SPDX-License-Identifier: MIT
#pragma once
#include "power_policy.h"

enum computer_permission { COMPUTER_DENY, COMPUTER_ENUMERATE, COMPUTER_STREAM };

struct computer_evidence {
    uint32_t core, limited;
    bool qualified, fresh, ac, mixer_ready, transport_requested, configuration_matches;
    unsigned channels;
};
enum computer_permission computer_admit(const struct plan *, const struct computer_evidence *);
