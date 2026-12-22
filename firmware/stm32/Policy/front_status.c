// SPDX-License-Identifier: MIT
#include "front_status.h"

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
