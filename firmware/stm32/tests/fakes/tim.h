// SPDX-License-Identifier: MIT
#pragma once
#include "spi.h"
typedef struct { struct { unsigned Period; } Init; unsigned compare; } FakeTimer;
extern FakeTimer htim4;
enum { TIM_CHANNEL_1=0 };
#define __HAL_TIM_SET_COMPARE(timer,ch,value) ((timer)->compare=(value))
HAL_StatusTypeDef HAL_TIM_PWM_Start(FakeTimer *, unsigned);
