// SPDX-License-Identifier: MIT
// Applied only when compiling the SDMMC LL unit for the STM32 application.
// SDMMC1 is dedicated to the radio. Revisit before sharing with storage.
#pragma once
#include "stm32h7rsxx_hal.h"
#ifndef SDMMC_CMDTIMEOUT
#error "Review the SDMMC command timeout after changing the Cube package"
#endif
_Static_assert(SDMMC_CMDTIMEOUT == 5000u, "Recheck the vendor polling loop");
#undef SDMMC_CMDTIMEOUT
// Vendor software loop estimate, not a measured wall-clock guarantee.
#define SDMMC_CMDTIMEOUT 1u
