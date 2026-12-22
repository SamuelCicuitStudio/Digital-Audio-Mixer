// SPDX-License-Identifier: MIT
#pragma once
#include <stdint.h>
typedef enum {HAL_OK, HAL_TIMEOUT} HAL_StatusTypeDef;
typedef unsigned GPIO_TypeDef;
typedef unsigned SPI_HandleTypeDef;
extern SPI_HandleTypeDef hspi1,hspi2,hspi4;
extern GPIO_TypeDef selects;
enum { GPIO_PIN_RESET, GPIO_PIN_SET, HAL_SPI_STATE_READY };
unsigned HAL_SPI_GetState(SPI_HandleTypeDef *);
unsigned HAL_GPIO_ReadPin(GPIO_TypeDef *, uint16_t);
void HAL_GPIO_WritePin(GPIO_TypeDef *, uint16_t, unsigned);
HAL_StatusTypeDef HAL_SPI_TransmitReceive(SPI_HandleTypeDef *, uint8_t *, uint8_t *, uint16_t, uint32_t);
#define AFE_L_CS_N_GPIO_Port (&selects)
#define AFE_L_CS_N_Pin 1u
#define AFE_R_CS_N_GPIO_Port (&selects)
#define AFE_R_CS_N_Pin 2u
#define ADC0_CS_N_GPIO_Port (&selects)
#define ADC0_CS_N_Pin 4u
#define ADC1_CS_N_GPIO_Port (&selects)
#define ADC1_CS_N_Pin 8u
#define DAC0_CS_N_GPIO_Port (&selects)
#define DAC0_CS_N_Pin 16u
#define DAC1_CS_N_GPIO_Port (&selects)
#define DAC1_CS_N_Pin 32u
