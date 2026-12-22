// SPDX-License-Identifier: MIT
#include "adc.h"
#include "../Drivers/Level/level_adc.h"
#include <assert.h>

unsigned hadc1;
static unsigned fail, stops, result;
HAL_StatusTypeDef HAL_ADCEx_Calibration_Start(unsigned *adc, unsigned mode)
{
    assert(adc == &hadc1 && mode == ADC_SINGLE_ENDED);
    return fail == 1 ? HAL_TIMEOUT : HAL_OK;
}
HAL_StatusTypeDef HAL_ADC_Start(unsigned *adc)
{
    assert(adc == &hadc1);
    return fail == 2 ? HAL_TIMEOUT : HAL_OK;
}
HAL_StatusTypeDef HAL_ADC_PollForConversion(unsigned *adc, unsigned timeout)
{
    assert(adc == &hadc1 && timeout == 1);
    return fail == 3 ? HAL_TIMEOUT : HAL_OK;
}
unsigned HAL_ADC_GetValue(unsigned *adc)
{
    assert(adc == &hadc1 && fail != 3);
    return result;
}
HAL_StatusTypeDef HAL_ADC_Stop(unsigned *adc)
{
    assert(adc == &hadc1);
    ++stops;
    return fail == 4 ? HAL_TIMEOUT : HAL_OK;
}
int main(void)
{
    uint16_t raw = 4095;
    assert(!level_adc_read(&raw) && !raw);
    assert(level_adc_start() && !level_adc_read(0));
    for (result = 0; result < 4096; ++result)
        assert(level_adc_read(&raw) && raw == result);
    assert(!level_adc_read(&raw) && !raw);
    stops = 0;
    result = 4095;
    for (fail = 1; fail <= 4; ++fail) {
        raw = 4095;
        assert(level_adc_start() == (fail != 1));
        assert(!level_adc_read(&raw) && !raw);
    }
    assert(stops == 2);
}
