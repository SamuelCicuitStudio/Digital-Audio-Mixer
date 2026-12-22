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
#include "front_status.h"
#include "cooling.h"
#include "cooling_hal.h"
#include "FX3/fx_target.h"
#include "Level/level_adc.h"
#include "fx_supervisor_service.h"
#include "radio_status_service.h"
#include "radio_recovery.h"
#include "live_spi.h"
#include "fpga_hal.h"
#include "tps25751.h"
#include "tca9535.h"
#include "phy.h"
#include "wired.h"
#include "pd_monitor.h"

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
static struct radio_mode wifi_mode;
/* Bench request only. Verify latched straps via MDIO before use. */
static volatile bool phy_requested;
static struct betty_phy front_phy;
static struct wired_port front_mailbox;
/* Match the FPGA reset identity on an isolated test cable only. */
static struct wired_address front_address = {{2,0,0,0,0,1},{192,0,2,1}};
static volatile bool live_probe_requested, live_probe_valid;
static volatile uint32_t live_probe_status, live_probe_usb;
static volatile uint32_t live_probe_power, live_probe_limited;
/* Inspection only until the supervised radio command service is integrated. */
static volatile enum setup_action last_setup_action;

static struct cooling fan;
// Debug only. A valid conversion cannot prove that W04 is connected.
static volatile uint16_t level_raw;
static volatile bool level_valid;
static volatile struct cooling fan_telemetry;
static volatile struct plan load_request;
static volatile struct dc_monitor dc_telemetry;
static volatile bool pd_probe_requested;
static struct betty_pd_monitor pd_monitor;
static volatile struct betty_pd_observation pd_telemetry;
static volatile bool host_pd_probe_requested;
static volatile enum betty_host_pd_result host_pd_telemetry;
/* USER CODE END PV */

/* Private function prototypes -----------------------------------------------*/
/* USER CODE BEGIN PFP */

/* USER CODE END PFP */

/* Private user code ---------------------------------------------------------*/
/* USER CODE BEGIN 0 */

/* Diagnostic only. USB FIFO status cannot grant power. */
void betty_live_probe(void)
{
  struct betty_live_snapshot snapshot;
  live_probe_valid = false;
  live_probe_status = live_probe_usb = 0;
  live_probe_power = live_probe_limited = 0;
  const uint32_t start = HAL_GetTick();
  if (!betty_live_read_snapshot(&snapshot, live_exchange, &hspi1) ||
      HAL_GetTick() - start > 2u) return;
  live_probe_status = snapshot.run;
  live_probe_usb = snapshot.usb;
  live_probe_power = snapshot.power_lease;
  live_probe_limited = snapshot.limited_lease;
  live_probe_valid = true;
}

void HAL_GPIO_EXTI_Callback(uint16_t pin)
{
  cooling_tach_edge(pin);
}

// Interrupt reads the published slot only. The main loop owns updates.
static struct fx_decision fx_slots[2];
static volatile unsigned fx_slot;
static volatile struct fx_usb_observation fx_request_seen;
static bool supervisor_response(const uint8_t *query,uint8_t *reply,uint32_t now)
{
  struct fx_request q;
  if (!fx_parse_query(query,FX_QUERY,&q)) return false;
  fx_request_seen=(struct fx_usb_observation){.request=q,.received_ms=now};
  return fx_answer(&fx_slots[fx_slot],now,query,FX_QUERY,reply);
}

static struct dc_monitor dc;
static void sample_bay(uint32_t now)
{
  if (fan.started && now - fan.sampled_ms < 100u) return;
  uint16_t adc = 0;
  bool ok = cooling_read_inlet(&adc);
  betty_cooling_sample(&fan, now, cooling_tach_count(), adc, ok, false);
  cooling_set_fan(fan.duty_pct);
  fan_telemetry = fan;
  struct u82_port1 port = {0};
  bool read_ok = u82_read_port1(&port);
  betty_dc_sample(&dc, now, read_ok, port.direction, port.polarity, port.input);
  dc_telemetry = dc;
}

// Independent of the 100 ms cooling sample. This is a polling target, not a
// guarantee when other blocking diagnostics run. Old decisions expire in ISR.
static void service_supervisor(void)
{
  static uint32_t previous;
  static bool started;
  if (started && HAL_GetTick() - previous < 4u) return;
  started = true;
  uint32_t mask = __get_PRIMASK();
  __disable_irq();
  struct fx_usb_observation last = fx_request_seen;
  uint32_t now = HAL_GetTick();
  if (now - last.received_ms >= FX_LEASE_MS) fx_request_seen.request.sequence = 0;
  __set_PRIMASK(mask);
  previous = now;
  // Deliberately no live PD snapshot or board qualification. Debugger only.
  static struct supervisor power;
  static const struct limits unqualified = {0};
  struct snapshot inputs = {0};
  struct fx_request observed = fx_observe_computer(&inputs, &last, now);
  struct plan requested = betty_supervise(&power, &unqualified, &inputs, &fan, &dc, now, false);
  load_request = requested;
  static struct betty_watchdog watchdog;
  struct betty_live_snapshot status = {0};
  const uint32_t start = HAL_GetTick();
  bool fresh = requested.fpga && !watchdog.tripped &&
               betty_live_read_snapshot(&status, live_exchange, &hspi1);
  // Qualification stays false until real board evidence is available.
  unsigned next = fx_slot ^ 1u;
  fx_slots[next]=(struct fx_decision){.plan=requested,.fpga=status,.sampled_ms=start,
                                     .observed=observed,.ac=inputs.ac_good,.qualified=false};
  __DMB();
  fx_slot=next;
  bool level = betty_watchdog_level(&watchdog, &requested, status.power_lease,
      status.limited_lease, start, HAL_GetTick(), fresh);
  HAL_GPIO_WritePin(MCU_WDI_GPIO_Port, MCU_WDI_Pin, level ? GPIO_PIN_SET : GPIO_PIN_RESET);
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
  MX_USB_OTG_HS_HCD_Init();
  MX_ADC1_Init();
  MX_I2C1_Init();
  MX_FLASH_Init();
  MX_ADC2_Init();
  MX_TIM4_Init();
  MX_I2C2_Init();
  /* USER CODE BEGIN 2 */
  (void)cooling_hw_start();
  (void)level_adc_start();
  (void)fx_target_start(supervisor_response);

  /* USER CODE END 2 */

  /* Infinite loop */
  /* USER CODE BEGIN WHILE */
  while (1)
  {
    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
    fx_target_rearm();
    sample_bay(HAL_GetTick());
    service_supervisor();
    static struct radio_service radio;
    static struct radio_recovery recovery;
    static bool retry_radio;
    uint32_t radio_now = HAL_GetTick();
    const struct radio_inputs health = {
      .admitted = load_request.fpga != 0,
      .wired_only = wifi_mode.wired_only,
      .updating = wifi_mode.updating,
      .retry = retry_radio,
      .en_high = HAL_GPIO_ReadPin(RADIO_EN_GPIO_Port, RADIO_EN_Pin) == GPIO_PIN_SET,
      .heartbeat_seen = radio.link.present,
      .heartbeat_ms = radio.link.changed_ms
    };
    retry_radio = false;
    enum radio_phase phase = radio_decide(&recovery, radio_now, health);
    bool enabled = phase == RADIO_MONITOR;
    if (enabled && radio.card.phase == C5_POWER) {
      hsdio1.Instance = SDMMC1;
      HAL_SDIO_MspInit(&hsdio1);
    } else if (!enabled && radio.card.phase != C5_POWER) {
      HAL_SDIO_DeInit(&hsdio1);
    }
    HAL_GPIO_WritePin(RADIO_EN_GPIO_Port, RADIO_EN_Pin,
                      enabled || phase == RADIO_BOOT ? GPIO_PIN_SET : GPIO_PIN_RESET);
    const struct betty_indications indications = {
      .fresh = fan.started && radio_now - fan.sampled_ms < 250u,
      .fault = fan.status == PROBE_FAULT || fan.status == FAN_FAULT || fan.status == OVER_TEMP,
      .restricted = !load_request.fpga || load_request.limited
    };
    radio_service_tick(&radio, &hsdio1, enabled, radio_now, betty_front_status(&indications));
    static uint32_t setup_ms;
    if (last_setup_action != SETUP_NONE &&
        (radio_now - setup_ms >= 5000u || wifi_mode.updating || wifi_mode.wired_only ||
         (enabled && radio.link.present && radio_queue_sw1(&radio,
           last_setup_action == SETUP_HOTSPOT ? BTY_HOTSPOT : BTY_DEFAULTS, radio_now))))
      last_setup_action = SETUP_NONE;
    static uint32_t last_level;
    uint32_t level_now = HAL_GetTick();
    if (level_now - last_level >= 20u) {
      last_level = level_now;
      uint16_t raw;
      level_valid = false;
      bool valid = level_adc_read(&raw);
      level_raw = raw;
      level_valid = valid;
    }
    if (pd_probe_requested) {
      pd_probe_requested = false;
      pd_telemetry = betty_pd_observe(&pd_monitor, u5_read, &hi2c1);
    }
    if (host_pd_probe_requested) {
      host_pd_probe_requested = false;
      host_pd_telemetry = betty_host_pd_observe(u103_read, &hi2c1);
    }
    betty_phy_service(&front_phy, phy_requested, BETTY_NET_PHY_ADDRESS, HAL_GetTick(),
                      live_exchange, &hspi1);
    if (!betty_wired_service(&front_mailbox, front_phy.gigabit, HAL_GetTick(),
                             live_exchange, &hspi1, betty_wired_ipv4, &front_address)) {
      phy_requested = false;
      betty_phy_service(&front_phy, false, BETTY_NET_PHY_ADDRESS, HAL_GetTick(),
                        live_exchange, &hspi1);
    }
    if (live_probe_requested) {
      live_probe_requested = false;
      betty_live_probe();
    }
    enum setup_action event = betty_setup_sample(&wifi_key, HAL_GetTick(),
        HAL_GPIO_ReadPin(WIFI_SETUP_N_GPIO_Port, WIFI_SETUP_N_Pin) == GPIO_PIN_RESET);
    if (betty_physical_recovery(&wifi_mode, event)) {
      last_setup_action = event;
      setup_ms = HAL_GetTick();
      retry_radio = true;
    }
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
