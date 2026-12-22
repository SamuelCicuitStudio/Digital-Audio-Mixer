// SPDX-License-Identifier: MIT
#include "level_adc.h"
#include "adc.h"

static bool calibrated;

bool level_adc_start(void)
{
    calibrated = HAL_ADCEx_Calibration_Start(&hadc1, ADC_SINGLE_ENDED) == HAL_OK;
    return calibrated;
}

bool level_adc_read(uint16_t *raw)
{
    if (!raw) return false;
    *raw = 0;
    if (!calibrated || HAL_ADC_Start(&hadc1) != HAL_OK) return false;
    bool ready = HAL_ADC_PollForConversion(&hadc1, 1) == HAL_OK;
    uint32_t value = ready ? HAL_ADC_GetValue(&hadc1) : 0;
    if (HAL_ADC_Stop(&hadc1) != HAL_OK || !ready || value > 4095u) return false;
    *raw = (uint16_t)value;
    return true;
}
