// SPDX-License-Identifier: MIT
#pragma once
#include "../../../protocol/radio_status.h"

// The worker publishes a terminal result after AP startup or failure.
bool recovery_start(void);
uint8_t recovery_poll(uint8_t request);
