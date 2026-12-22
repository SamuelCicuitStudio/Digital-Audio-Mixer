// SPDX-License-Identifier: MIT
#pragma once
#include "spi.h"
enum { SDMMC_SDIO_CCCR0_SD_BYTE2 = 2, SDMMC_SDIO_CCCR0_SD_BYTE3 = 3 };
enum { SDMMC1 = 1, HAL_SDIO_STATE_READY = 2, HAL_SDIO_ERROR_NONE = 0 };
enum { HAL_SDIO_STATE_RESET, HAL_SDIO_STATE_BUSY, SDIO_CONTEXT_NONE = 0,
       RCC_PERIPHCLK_SDMMC12, SDMMC_CLOCK_EDGE_RISING, SDMMC_CLOCK_POWER_SAVE_DISABLE,
       SDMMC_BUS_WIDE_1B, SDMMC_HARDWARE_FLOW_CONTROL_DISABLE };
typedef struct { unsigned ClockEdge, ClockPowerSave, BusWide, HardwareFlowControl, ClockDiv; } SDMMC_InitTypeDef;
typedef struct { unsigned Instance, State, ErrorCode, Context; SDMMC_InitTypeDef Init; } SDIO_HandleTypeDef;
uint32_t HAL_RCCEx_GetPeriphCLKFreq(unsigned clock);
HAL_StatusTypeDef SDMMC_Init(unsigned bus, SDMMC_InitTypeDef init);
HAL_StatusTypeDef SDMMC_PowerState_ON(unsigned bus);
uint32_t SDMMC_CmdGoIdleState(unsigned bus);
uint32_t SDMMC_CmdSendOperationcondition(unsigned bus, uint32_t arg, uint32_t *ocr);
uint32_t SDMMC_CmdSetRelAdd(unsigned bus, uint16_t *rca);
uint32_t SDMMC_CmdSelDesel(unsigned bus, uint32_t address);
typedef struct {
    uint32_t Reg_Addr;
    uint8_t ReadAfterWrite, IOFunctionNbr;
} HAL_SDIO_DirectCmd_TypeDef;
HAL_StatusTypeDef HAL_SDIO_ReadDirect(SDIO_HandleTypeDef *, const HAL_SDIO_DirectCmd_TypeDef *, uint8_t *);
HAL_StatusTypeDef HAL_SDIO_WriteDirect(SDIO_HandleTypeDef *, const HAL_SDIO_DirectCmd_TypeDef *, uint8_t);
