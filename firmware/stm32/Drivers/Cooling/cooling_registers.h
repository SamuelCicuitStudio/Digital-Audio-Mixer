// SPDX-License-Identifier: MIT
#pragma once

// STM32 peripherals used by the fan and inlet probe. CubeMX owns the
// addresses and initialization. Use HAL accessors for data and compare registers.
#include "adc.h"
#include "tim.h"

// ADC2 DR read returns the inlet probe sample after conversion.
#define COOLING_INLET_ADC (&hadc2)
// TIM4 ARR sets the PWM period. Use the configured period for duty scaling.
#define COOLING_FAN_TIMER (&htim4)
// TIM4 CCR1 controls fan PWM. U90 inverts the waveform.
#define COOLING_PWM_CHANNEL TIM_CHANNEL_1
// EXTI11 identifies a falling tach edge delivered by the GPIO IRQ handler.
#define COOLING_TACH_LINE FAN_TACH_Pin
