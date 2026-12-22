// SPDX-License-Identifier: MIT
#pragma once
#include "../../../../protocol/fx_supervisor.h"
typedef bool (*fx_respond)(const uint8_t *,uint8_t *,uint32_t);
bool fx_target_start(fx_respond respond);
void fx_target_rearm(void);
