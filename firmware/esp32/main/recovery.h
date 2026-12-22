// SPDX-License-Identifier: MIT
#pragma once
#include "../../../protocol/radio_status.h"

// The mailbox acknowledges queue admission only. AP startup runs separately.
bool recovery_start(void);
bool recovery_submit(enum betty_sw1 event);
