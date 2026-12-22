/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.h
  * @brief          : Header for main.c file.
  *                   This file contains the common defines of the application.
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

/* Define to prevent recursive inclusion -------------------------------------*/
#ifndef __MAIN_H
#define __MAIN_H

#ifdef __cplusplus
extern "C" {
#endif

/* Includes ------------------------------------------------------------------*/
#include "stm32h7rsxx_hal.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */

/* USER CODE END Includes */

/* Exported types ------------------------------------------------------------*/
/* USER CODE BEGIN ET */

/* USER CODE END ET */

/* Exported constants --------------------------------------------------------*/
/* USER CODE BEGIN EC */

/* USER CODE END EC */

/* Exported macro ------------------------------------------------------------*/
/* USER CODE BEGIN EM */

/* USER CODE END EM */

/* Exported functions prototypes ---------------------------------------------*/
void Error_Handler(void);

/* USER CODE BEGIN EFP */

/* USER CODE END EFP */

/* Private defines -----------------------------------------------------------*/
#define AFE_R_FAULT_N_Pin GPIO_PIN_3
#define AFE_R_FAULT_N_GPIO_Port GPIOF
#define AFE_L_FAULT_N_Pin GPIO_PIN_2
#define AFE_L_FAULT_N_GPIO_Port GPIOF
#define SUP_IRQ_N_Pin GPIO_PIN_3
#define SUP_IRQ_N_GPIO_Port GPIOG
#define HOST_DP_Pin GPIO_PIN_6
#define HOST_DP_GPIO_Port GPIOM
#define CODEC_MOSI_Pin GPIO_PIN_14
#define CODEC_MOSI_GPIO_Port GPIOE
#define SD_CMD_Pin GPIO_PIN_2
#define SD_CMD_GPIO_Port GPIOD
#define J402_STM71_Pin GPIO_PIN_10
#define J402_STM71_GPIO_Port GPIOB
#define J402_STM70_Pin GPIO_PIN_11
#define J402_STM70_GPIO_Port GPIOB
#define PD_SCL_Pin GPIO_PIN_8
#define PD_SCL_GPIO_Port GPIOB
#define ADC0_CS_N_Pin GPIO_PIN_4
#define ADC0_CS_N_GPIO_Port GPIOF
#define AFE_L_CS_N_Pin GPIO_PIN_0
#define AFE_L_CS_N_GPIO_Port GPIOF
#define HOST_DM_Pin GPIO_PIN_5
#define HOST_DM_GPIO_Port GPIOM
#define LOAD_TCK_Pin GPIO_PIN_0
#define LOAD_TCK_GPIO_Port GPIOG
#define CODEC_MISO_Pin GPIO_PIN_13
#define CODEC_MISO_GPIO_Port GPIOE
#define SD_D2_Pin GPIO_PIN_10
#define SD_D2_GPIO_Port GPIOC
#define SD_D3_Pin GPIO_PIN_11
#define SD_D3_GPIO_Port GPIOC
#define PD_SDA_Pin GPIO_PIN_9
#define PD_SDA_GPIO_Port GPIOB
#define AFE_R_CS_N_Pin GPIO_PIN_1
#define AFE_R_CS_N_GPIO_Port GPIOF
#define LOAD_TDI_Pin GPIO_PIN_2
#define LOAD_TDI_GPIO_Port GPIOG
#define SD_CK_Pin GPIO_PIN_12
#define SD_CK_GPIO_Port GPIOC
#define SD_D0_Pin GPIO_PIN_8
#define SD_D0_GPIO_Port GPIOC
#define USB_REC0_Pin GPIO_PIN_6
#define USB_REC0_GPIO_Port GPIOE
#define USB_FS_SAI1_Pin GPIO_PIN_4
#define USB_FS_SAI1_GPIO_Port GPIOE
#define FAN_PWM_N_Pin GPIO_PIN_6
#define FAN_PWM_N_GPIO_Port GPIOB
#define LOAD_TMS_Pin GPIO_PIN_1
#define LOAD_TMS_GPIO_Port GPIOG
#define CODEC_SCK_Pin GPIO_PIN_12
#define CODEC_SCK_GPIO_Port GPIOE
#define SD_D1_Pin GPIO_PIN_9
#define SD_D1_GPIO_Port GPIOC
#define FAN_TACH_Pin GPIO_PIN_11
#define FAN_TACH_GPIO_Port GPIOG
#define FAN_TACH_EXTI_IRQn EXTI11_IRQn
#define USB_BCLK_SAI1_Pin GPIO_PIN_5
#define USB_BCLK_SAI1_GPIO_Port GPIOE
#define USB_REC1_Pin GPIO_PIN_3
#define USB_REC1_GPIO_Port GPIOE
#define STORE_CS_N_Pin GPIO_PIN_1
#define STORE_CS_N_GPIO_Port GPION
#define ADC1_CS_N_Pin GPIO_PIN_5
#define ADC1_CS_N_GPIO_Port GPIOF
#define STORE_IO1_Pin GPIO_PIN_3
#define STORE_IO1_GPIO_Port GPION
#define DAC1_CS_N_Pin GPIO_PIN_7
#define DAC1_CS_N_GPIO_Port GPIOF
#define DAC0_CS_N_Pin GPIO_PIN_6
#define DAC0_CS_N_GPIO_Port GPIOF
#define STORE_IO0_Pin GPIO_PIN_2
#define STORE_IO0_GPIO_Port GPION
#define STORE_CLK_Pin GPIO_PIN_6
#define STORE_CLK_GPIO_Port GPION
#define STORE_IO2_Pin GPIO_PIN_4
#define STORE_IO2_GPIO_Port GPION
#define STORE_IO3_Pin GPIO_PIN_5
#define STORE_IO3_GPIO_Port GPION
#define LEVEL_ADC_Pin GPIO_PIN_0
#define LEVEL_ADC_GPIO_Port GPIOA
#define BAY_NTC_Pin GPIO_PIN_1
#define BAY_NTC_GPIO_Port GPIOA
#define SUP_CS_N_Pin GPIO_PIN_4
#define SUP_CS_N_GPIO_Port GPIOA
#define SUP_MOSI_Pin GPIO_PIN_7
#define SUP_MOSI_GPIO_Port GPIOA
#define USB_PLAY1_Pin GPIO_PIN_7
#define USB_PLAY1_GPIO_Port GPIOE
#define RADIO_EN_Pin GPIO_PIN_6
#define RADIO_EN_GPIO_Port GPIOG
#define USB_PLAY0_Pin GPIO_PIN_11
#define USB_PLAY0_GPIO_Port GPIOD
#define AFE_MISO_Pin GPIO_PIN_14
#define AFE_MISO_GPIO_Port GPIOB
#define AFE_MOSI_Pin GPIO_PIN_15
#define AFE_MOSI_GPIO_Port GPIOB
#define SUP_SCK_Pin GPIO_PIN_5
#define SUP_SCK_GPIO_Port GPIOA
#define CTRL_READY_Pin GPIO_PIN_4
#define CTRL_READY_GPIO_Port GPIOG
#define MCU_WDI_Pin GPIO_PIN_7
#define MCU_WDI_GPIO_Port GPIOG
#define USB_FS_SAI2_Pin GPIO_PIN_12
#define USB_FS_SAI2_GPIO_Port GPIOD
#define AFE_SCK_Pin GPIO_PIN_13
#define AFE_SCK_GPIO_Port GPIOB
#define SUP_MISO_Pin GPIO_PIN_6
#define SUP_MISO_GPIO_Port GPIOA
#define HOST_ALIVE_Pin GPIO_PIN_5
#define HOST_ALIVE_GPIO_Port GPIOG
#define LOAD_TDO_Pin GPIO_PIN_8
#define LOAD_TDO_GPIO_Port GPIOG
#define USB_BCLK_SAI2_Pin GPIO_PIN_13
#define USB_BCLK_SAI2_GPIO_Port GPIOD
#define LOAD_OE_N_Pin GPIO_PIN_9
#define LOAD_OE_N_GPIO_Port GPIOG
#define WIFI_SETUP_N_Pin GPIO_PIN_10
#define WIFI_SETUP_N_GPIO_Port GPIOG
#define STATUS_DATA_Pin GPIO_PIN_8
#define STATUS_DATA_GPIO_Port GPIOA

/* USER CODE BEGIN Private defines */

/* USER CODE END Private defines */

#ifdef __cplusplus
}
#endif

#endif /* __MAIN_H */
