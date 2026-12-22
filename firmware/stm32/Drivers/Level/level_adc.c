// SPDX-License-Identifier: MIT
#include "level_adc.h"
#include "level_registers.h"

static bool calibrated;

bool level_adc_start(void)
{
    calibrated = HAL_ADCEx_Calibration_Start(LEVEL_ADC, ADC_SINGLE_ENDED) == HAL_OK;
    return calibrated;
}

bool level_adc_read(uint16_t *raw)
{
    if (!raw) return false;
    *raw = 0;
    if (!calibrated || HAL_ADC_Start(LEVEL_ADC) != HAL_OK) return false;
    bool ready = HAL_ADC_PollForConversion(LEVEL_ADC, 1) == HAL_OK;
    uint32_t value = ready ? HAL_ADC_GetValue(LEVEL_ADC) : 0;
    if (HAL_ADC_Stop(LEVEL_ADC) != HAL_OK || !ready || value > LEVEL_ADC_MAX) return false;
    *raw = (uint16_t)value;
    return true;
}
