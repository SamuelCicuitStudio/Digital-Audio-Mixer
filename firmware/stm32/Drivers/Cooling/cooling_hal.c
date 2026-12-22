// SPDX-License-Identifier: MIT
#include "cooling_hal.h"
#include "adc.h"
#include "tim.h"

static volatile uint32_t tach_edges;
static bool ready;

void cooling_tach_edge(uint16_t pin)
{
    if (pin == FAN_TACH_Pin) ++tach_edges;
}

uint32_t cooling_tach_count(void)
{
    return tach_edges;
}

void cooling_set_fan(uint8_t duty_pct)
{
    // U90 inverts PWM1. Zero compare requests maximum airflow.
    unsigned inverse = ready && duty_pct <= 100u ? 100u - duty_pct : 0u;
    __HAL_TIM_SET_COMPARE(&htim4, TIM_CHANNEL_1,
                          ((htim4.Init.Period + 1u) * inverse) / 100u);
}

bool cooling_hw_start(void)
{
    ready = false;
    cooling_set_fan(100);
    ready = HAL_TIM_PWM_Start(&htim4, TIM_CHANNEL_1) == HAL_OK &&
            HAL_ADCEx_Calibration_Start(&hadc2, ADC_SINGLE_ENDED) == HAL_OK;
    return ready;
}

bool cooling_read_inlet(uint16_t *sample)
{
    if (!ready || !sample || HAL_ADC_Start(&hadc2) != HAL_OK) return false;
    bool ok = HAL_ADC_PollForConversion(&hadc2, 2) == HAL_OK;
    uint16_t value = ok ? (uint16_t)HAL_ADC_GetValue(&hadc2) : 0;
    if (HAL_ADC_Stop(&hadc2) != HAL_OK || !ok) return false;
    *sample = value;
    return true;
}
