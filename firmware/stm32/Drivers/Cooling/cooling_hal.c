// SPDX-License-Identifier: MIT
#include "cooling_hal.h"
#include "cooling_registers.h"

static volatile uint32_t tach_edges;
static bool ready;

void cooling_tach_edge(uint16_t pin)
{
    if (pin == COOLING_TACH_LINE) ++tach_edges;
}

uint32_t cooling_tach_count(void)
{
    return tach_edges;
}

void cooling_set_fan(uint8_t duty_pct)
{
    // U90 inverts PWM1. Zero compare requests maximum airflow.
    unsigned inverse = ready && duty_pct <= 100u ? 100u - duty_pct : 0u;
    __HAL_TIM_SET_COMPARE(COOLING_FAN_TIMER, COOLING_PWM_CHANNEL,
                          ((COOLING_FAN_TIMER->Init.Period + 1u) * inverse) / 100u);
}

bool cooling_hw_start(void)
{
    ready = false;
    cooling_set_fan(100);
    ready = HAL_TIM_PWM_Start(COOLING_FAN_TIMER, COOLING_PWM_CHANNEL) == HAL_OK &&
            HAL_ADCEx_Calibration_Start(COOLING_INLET_ADC, ADC_SINGLE_ENDED) == HAL_OK;
    return ready;
}

bool cooling_read_inlet(uint16_t *sample)
{
    if (!ready || !sample || HAL_ADC_Start(COOLING_INLET_ADC) != HAL_OK) return false;
    bool ok = HAL_ADC_PollForConversion(COOLING_INLET_ADC, 2) == HAL_OK;
    uint16_t value = ok ? (uint16_t)HAL_ADC_GetValue(COOLING_INLET_ADC) : 0;
    if (HAL_ADC_Stop(COOLING_INLET_ADC) != HAL_OK || !ok) return false;
    *sample = value;
    return true;
}
