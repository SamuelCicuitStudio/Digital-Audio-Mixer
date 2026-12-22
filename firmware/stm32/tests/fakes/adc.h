// SPDX-License-Identifier: MIT
#pragma once
#include "spi.h"
extern unsigned hadc1, hadc2;
enum { ADC_SINGLE_ENDED=0, FAN_TACH_Pin=1<<11 };
HAL_StatusTypeDef HAL_ADCEx_Calibration_Start(unsigned *, unsigned);
HAL_StatusTypeDef HAL_ADC_Start(unsigned *);
HAL_StatusTypeDef HAL_ADC_PollForConversion(unsigned *, unsigned);
unsigned HAL_ADC_GetValue(unsigned *);
HAL_StatusTypeDef HAL_ADC_Stop(unsigned *);
