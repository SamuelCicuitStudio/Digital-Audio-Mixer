// SPDX-License-Identifier: MIT
// Supervisor -> radio indication only. Never an input to the power or audio policy.
#ifndef BETTY_FRONT_STATUS_H
#define BETTY_FRONT_STATUS_H
#include "../../../protocol/radio_status.h"

struct betty_indications {
    bool fresh, fault, updating, restricted, identifying, usb, network, ready;
};

enum betty_lamp betty_front_status(const struct betty_indications *in);

#endif
