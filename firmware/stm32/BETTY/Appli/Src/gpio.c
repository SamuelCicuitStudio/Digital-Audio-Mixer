/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file    gpio.c
  * @brief   This file provides code for the configuration
  *          of all used GPIO pins.
  ******************************************************************************
  * @attention
  *
  * Copyright (c) 2026 STMicroelectronics.
  * All rights reserved.
  *
  * This software is licensed under terms that can be found in the LICENSE file
  * in the root directory of this software component.
  * If no LICENSE file comes with this software, it is provided AS-IS.
  *
  ******************************************************************************
  */
/* USER CODE END Header */

/* Includes ------------------------------------------------------------------*/
#include "gpio.h"

/* USER CODE BEGIN 0 */

/* USER CODE END 0 */

/*----------------------------------------------------------------------------*/
/* Configure GPIO                                                             */
/*----------------------------------------------------------------------------*/
/* USER CODE BEGIN 1 */

/* USER CODE END 1 */

/** Configure pins
*/
void MX_GPIO_Init(void)
{

  GPIO_InitTypeDef GPIO_InitStruct = {0};

  /* GPIO Ports Clock Enable */
  __HAL_RCC_GPIOF_CLK_ENABLE();
  __HAL_RCC_GPIOG_CLK_ENABLE();
  __HAL_RCC_GPIOM_CLK_ENABLE();
  __HAL_RCC_GPIOE_CLK_ENABLE();
  __HAL_RCC_GPIOD_CLK_ENABLE();
  __HAL_RCC_GPIOB_CLK_ENABLE();
  __HAL_RCC_GPIOC_CLK_ENABLE();
  __HAL_RCC_GPIOA_CLK_ENABLE();

  /* W14 data idles low. Keep TIM1 disconnected until the pixel is qualified. */
  HAL_GPIO_WritePin(STATUS_DATA_GPIO_Port, STATUS_DATA_Pin, GPIO_PIN_RESET);
  GPIO_InitStruct.Pin = STATUS_DATA_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(STATUS_DATA_GPIO_Port, &GPIO_InitStruct);

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(GPIOF, ADC0_CS_N_Pin|AFE_L_CS_N_Pin|AFE_R_CS_N_Pin|ADC1_CS_N_Pin
                          |DAC1_CS_N_Pin|DAC0_CS_N_Pin, GPIO_PIN_SET);

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(GPIOG, LOAD_TCK_Pin|LOAD_TDI_Pin|RADIO_EN_Pin|CTRL_READY_Pin
                          |MCU_WDI_Pin|HOST_ALIVE_Pin, GPIO_PIN_RESET);

  /*Configure GPIO pin Output Level */
  HAL_GPIO_WritePin(GPIOG, LOAD_TMS_Pin|LOAD_OE_N_Pin, GPIO_PIN_SET);

  /*Configure GPIO pins : AFE_R_FAULT_N_Pin AFE_L_FAULT_N_Pin */
  GPIO_InitStruct.Pin = AFE_R_FAULT_N_Pin|AFE_L_FAULT_N_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_INPUT;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  HAL_GPIO_Init(GPIOF, &GPIO_InitStruct);

  /*Configure GPIO pins : SUP_IRQ_N_Pin LOAD_TDO_Pin WIFI_SETUP_N_Pin */
  GPIO_InitStruct.Pin = SUP_IRQ_N_Pin|LOAD_TDO_Pin|WIFI_SETUP_N_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_INPUT;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  HAL_GPIO_Init(GPIOG, &GPIO_InitStruct);

  /*Configure GPIO pins : ADC0_CS_N_Pin AFE_L_CS_N_Pin AFE_R_CS_N_Pin ADC1_CS_N_Pin
                           DAC1_CS_N_Pin DAC0_CS_N_Pin */
  GPIO_InitStruct.Pin = ADC0_CS_N_Pin|AFE_L_CS_N_Pin|AFE_R_CS_N_Pin|ADC1_CS_N_Pin
                          |DAC1_CS_N_Pin|DAC0_CS_N_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(GPIOF, &GPIO_InitStruct);

  /*Configure GPIO pins : LOAD_TCK_Pin LOAD_TDI_Pin LOAD_TMS_Pin RADIO_EN_Pin
                           CTRL_READY_Pin MCU_WDI_Pin HOST_ALIVE_Pin LOAD_OE_N_Pin */
  GPIO_InitStruct.Pin = LOAD_TCK_Pin|LOAD_TDI_Pin|LOAD_TMS_Pin|RADIO_EN_Pin
                          |CTRL_READY_Pin|MCU_WDI_Pin|HOST_ALIVE_Pin|LOAD_OE_N_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_OUTPUT_PP;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
  HAL_GPIO_Init(GPIOG, &GPIO_InitStruct);

  /*Configure GPIO pin : FAN_TACH_Pin */
  GPIO_InitStruct.Pin = FAN_TACH_Pin;
  GPIO_InitStruct.Mode = GPIO_MODE_IT_FALLING;
  GPIO_InitStruct.Pull = GPIO_NOPULL;
  HAL_GPIO_Init(FAN_TACH_GPIO_Port, &GPIO_InitStruct);

  /* EXTI interrupt init*/
  HAL_NVIC_SetPriority(EXTI11_IRQn, 10, 0);
  HAL_NVIC_EnableIRQ(EXTI11_IRQn);

}

/* USER CODE BEGIN 2 */

/* USER CODE END 2 */
