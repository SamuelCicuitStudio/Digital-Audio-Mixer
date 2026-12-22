// SPDX-License-Identifier: MIT
#include <assert.h>
#include "adc.h"
#include "tim.h"
#include "../Drivers/Cooling/cooling_hal.h"

unsigned hadc2;
FakeTimer htim4={{2559},99};
static unsigned fail, stops, reads;
HAL_StatusTypeDef HAL_TIM_PWM_Start(FakeTimer *timer, unsigned channel)
{
    assert(timer==&htim4 && channel==TIM_CHANNEL_1 && !timer->compare);
    return fail==1 ? HAL_TIMEOUT : HAL_OK;
}
HAL_StatusTypeDef HAL_ADCEx_Calibration_Start(unsigned *adc, unsigned mode)
{
    assert(adc==&hadc2 && mode==ADC_SINGLE_ENDED && fail!=1);
    return fail==2 ? HAL_TIMEOUT : HAL_OK;
}
HAL_StatusTypeDef HAL_ADC_Start(unsigned *adc)
{
    assert(adc==&hadc2 && fail>2);
    return fail==3 ? HAL_TIMEOUT : HAL_OK;
}
HAL_StatusTypeDef HAL_ADC_PollForConversion(unsigned *adc, unsigned timeout)
{
    assert(adc==&hadc2 && timeout==2 && fail>=4);
    return fail==4 ? HAL_TIMEOUT : HAL_OK;
}
unsigned HAL_ADC_GetValue(unsigned *adc)
{
    assert(adc==&hadc2 && fail>=5);
    ++reads;
    return 1234;
}
HAL_StatusTypeDef HAL_ADC_Stop(unsigned *adc)
{
    assert(adc==&hadc2 && fail>=4);
    ++stops;
    return fail==5 ? HAL_TIMEOUT : HAL_OK;
}
int main(void)
{
    uint16_t sample=77;
    assert(!cooling_read_inlet(&sample));
    for (fail=1;fail<=6;++fail) {
        assert(cooling_hw_start()==(fail>2));
        cooling_set_fan(25);
        assert(htim4.compare==(fail>2 ? 1920u : 0u));
        assert(!cooling_read_inlet(0));
        assert(cooling_read_inlet(&sample)==(fail==6));
        assert(sample==(fail==6 ? 1234 : 77));
    }
    assert(stops==3 && reads==2);
    cooling_set_fan(100);
    assert(htim4.compare==0);
    cooling_set_fan(101);
    assert(htim4.compare==0);
    cooling_tach_edge(1);
    cooling_tach_edge(FAN_TACH_Pin);
    cooling_tach_edge(FAN_TACH_Pin);
    assert(cooling_tach_count()==2);
}
