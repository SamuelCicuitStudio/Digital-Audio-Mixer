/* USER CODE BEGIN Header */
/**
  ******************************************************************************
  * @file           : main.c
  * @brief          : Main program body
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
#include "main.h"
#include "adc.h"
#include "flash.h"
#include "i2c.h"
#include "sai.h"
#include "sdmmc.h"
#include "spi.h"
#include "tim.h"
#include "usb_otg.h"
#include "gpio.h"

/* Private includes ----------------------------------------------------------*/
/* USER CODE BEGIN Includes */
#include "control.h"
#include "cooling.h"
#include "live_spi.h"

/* USER CODE END Includes */

/* Private typedef -----------------------------------------------------------*/
/* USER CODE BEGIN PTD */

/* USER CODE END PTD */

/* Private define ------------------------------------------------------------*/
/* USER CODE BEGIN PD */

/* USER CODE END PD */

/* Private macro -------------------------------------------------------------*/
/* USER CODE BEGIN PM */

/* USER CODE END PM */

/* Private variables ---------------------------------------------------------*/

/* USER CODE BEGIN PV */
static struct setup_key wifi_key;
/* One-shot debugger request. No automatic SPI traffic or output permission. */
static volatile bool c1_probe_requested;
static volatile bool c1_probe_valid;
static volatile uint8_t c1_sample[8];
static volatile bool live_probe_requested, live_probe_valid;
static volatile uint32_t live_probe_status, live_probe_native;
/* Inspection only until the supervised radio command service is integrated. */
static volatile enum setup_action last_setup_action;

static volatile uint32_t tach_edges;
static struct cooling fan;
static bool cooling_hw;
static volatile struct cooling fan_telemetry;
static volatile struct plan load_request;
static volatile struct dc_monitor dc_telemetry;
/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
/* USER CODE BEGIN PFP */

/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */

static bool c1_read_byte(uint8_t command, uint8_t *value)
{
  // One byte per NSS pulse. A second transaction clocks out the pending reply.
  uint8_t discard, dummy = 0;
  return HAL_SPI_TransmitReceive(&hspi1, &command, &discard, 1, 3) == HAL_OK &&
         HAL_SPI_TransmitReceive(&hspi1, &dummy, value, 1, 3) == HAL_OK;
}

void betty_c1_probe(void)
{
  // This is a diagnostic image ID, never a power or audio authorization.
  uint8_t id = 0, pending[8];
  c1_probe_valid = false;
  if (!c1_read_byte(0xa5, &id) || id != 0xc1) return;
  for (unsigned i = 0; i < sizeof pending; ++i)
    if (!c1_read_byte((uint8_t)(0x10u+i), &pending[i])) return;
  for (unsigned i = 0; i < sizeof pending; ++i) c1_sample[i] = pending[i];
  c1_probe_valid = true;
}

/* Read-only inspection. Discard the first pipelined reply and check both
   addresses and CRCs. A snapshot is never permission to start streaming. */
void betty_live_probe(void)
{
  uint8_t tx[BETTY_LIVE_BYTES], rx[BETTY_LIVE_BYTES];
  uint32_t run, native;
  live_probe_valid = false;
  live_probe_status = live_probe_native = 0;
  betty_live_frame(tx, false, BETTY_LIVE_RUN, 0);
  if (HAL_SPI_TransmitReceive(&hspi1, tx, rx, BETTY_LIVE_BYTES, 3) != HAL_OK) return;
  betty_live_frame(tx, false, BETTY_LIVE_NATIVE, 0);
  if (HAL_SPI_TransmitReceive(&hspi1, tx, rx, BETTY_LIVE_BYTES, 3) != HAL_OK ||
      !betty_live_reply(rx, BETTY_LIVE_RUN, &run)) return;
  if (HAL_SPI_TransmitReceive(&hspi1, tx, rx, BETTY_LIVE_BYTES, 3) != HAL_OK ||
      !betty_live_reply(rx, BETTY_LIVE_NATIVE, &native)) return;
  live_probe_status = run;
  live_probe_native = native;
  live_probe_valid = true;
}

void HAL_GPIO_EXTI_Callback(uint16_t pin)
{
  if (pin == FAN_TACH_Pin) ++tach_edges;
}

static bool u82_read(uint8_t reg, uint8_t *value)
{
  // HAL uses the shifted 7-bit address. Never write the shared request latches.
  return HAL_I2C_Mem_Read(&hi2c1, 0x20u << 1, reg, I2C_MEMADD_SIZE_8BIT,
                          value, 1, 3) == HAL_OK;
}

static void sample_bay(uint32_t now)
{
  if (fan.started && now - fan.sampled_ms < 100u) return;
  uint16_t adc = 0;
  bool ok = cooling_hw && HAL_ADC_Start(&hadc2) == HAL_OK;
  if (ok) {
    ok = HAL_ADC_PollForConversion(&hadc2, 2) == HAL_OK;
    if (ok) adc = (uint16_t)HAL_ADC_GetValue(&hadc2);
    if (HAL_ADC_Stop(&hadc2) != HAL_OK) ok = false;
  }
  betty_cooling_sample(&fan, now, tach_edges, adc, ok, false);
  // U90 inverts PWM1. CCR1=0 holds the fan at its maximum command.
  __HAL_TIM_SET_COMPARE(&htim4, TIM_CHANNEL_1,
      ((htim4.Init.Period + 1u) * (100u - fan.duty_pct)) / 100u);
  fan_telemetry = fan;
  static struct dc_monitor dc;
  uint8_t direction=0, polarity=0, input=0;
  // TCA9535 port 1 configuration, polarity and input registers. P14 is AC_SENSE.
  bool read_ok = u82_read(0x07,&direction) && u82_read(0x05,&polarity) &&
                 u82_read(0x01,&input);
  betty_dc_sample(&dc, now, read_ok, direction, polarity, input);
  dc_telemetry = dc;
  // Deliberately no live PD snapshot or board qualification. Debugger only.
  static struct supervisor power;
  static const struct limits unqualified = {0};
  static const struct snapshot unavailable = {0};
  load_request = betty_supervise(&power, &unqualified, &unavailable, &fan, &dc, HAL_GetTick(), false);
}
/* USER CODE END 0 */

/**
  * @brief  The application entry point.
  * @retval int
  */
int main(void)
{

  /* USER CODE BEGIN 1 */

  /* USER CODE END 1 */

  /* MCU Configuration--------------------------------------------------------*/

  /* Update SystemCoreClock variable according to RCC registers values. */
  SystemCoreClockUpdate();

  /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
  HAL_Init();

  /* USER CODE BEGIN Init */

  /* USER CODE END Init */

  /* USER CODE BEGIN SysInit */

  /* USER CODE END SysInit */

  /* Initialize all configured peripherals */
  MX_GPIO_Init();
  MX_SAI1_Init();
  MX_SAI2_Init();
  MX_SDMMC1_SDIO_Init();
  MX_SPI1_Init();
  MX_SPI2_Init();
  MX_SPI4_Init();
  MX_USB_OTG_HS_PCD_Init();
  MX_ADC1_Init();
  MX_I2C1_Init();
  MX_FLASH_Init();
  MX_ADC2_Init();
  MX_TIM4_Init();
  /* USER CODE BEGIN 2 */
  cooling_hw = HAL_TIM_PWM_Start(&htim4, TIM_CHANNEL_1) == HAL_OK &&
      HAL_ADCEx_Calibration_Start(&hadc2, ADC_SINGLE_ENDED) == HAL_OK;

  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
    sample_bay(HAL_GetTick());
    if (c1_probe_requested) {
      c1_probe_requested = false;
      betty_c1_probe();
    }
    if (live_probe_requested) {
      live_probe_requested = false;
      betty_live_probe();
    }
    enum setup_action event = betty_setup_sample(&wifi_key, HAL_GetTick(),
        HAL_GPIO_ReadPin(WIFI_SETUP_N_GPIO_Port, WIFI_SETUP_N_Pin) == GPIO_PIN_RESET);
    if (event != SETUP_NONE) last_setup_action = event;
  }
  /* USER CODE END 3 */
}

/* USER CODE BEGIN 4 */

/* USER CODE END 4 */

/**
  * @brief  This function is executed in case of error occurrence.
  * @retval None
  */
void Error_Handler(void)
{
  /* USER CODE BEGIN Error_Handler_Debug */
  /* User can add his own implementation to report the HAL error return state */
  __disable_irq();
  while (1)
  {
  }
  /* USER CODE END Error_Handler_Debug */
}
#ifdef USE_FULL_ASSERT
/**
  * @brief  Reports the name of the source file and the source line number
  *         where the assert_param error has occurred.
  * @param  file: pointer to the source file name
  * @param  line: assert_param error line source number
  * @retval None
  */
void assert_failed(uint8_t *file, uint32_t line)
{
  /* USER CODE BEGIN 6 */
  /* User can add his own implementation to report the file name and line number,
     ex: printf("Wrong parameters value: file %s on line %d\r\n", file, line) */
  /* USER CODE END 6 */
}
#endif /* USE_FULL_ASSERT */
