// SPDX-License-Identifier: MIT
#pragma once

// PHONES LEVEL is an analog potentiometer. CubeMX owns ADC1 setup.
#include "adc.h"

// ADC1 DR read returns the PA0 conversion through HAL_ADC_GetValue.
#define LEVEL_ADC (&hadc1)
// The configured 12-bit result must fit bits 11:0. Reject out-of-range samples.
#define LEVEL_ADC_MAX 0x0fffu
