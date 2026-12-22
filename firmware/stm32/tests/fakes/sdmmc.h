// SPDX-License-Identifier: MIT
#pragma once
#include "spi.h"
enum { SDMMC_SDIO_CCCR0_SD_BYTE2 = 2, SDMMC_SDIO_CCCR0_SD_BYTE3 = 3 };
enum { SDMMC1 = 1, HAL_SDIO_STATE_READY = 2, HAL_SDIO_ERROR_NONE = 0 };
typedef struct { unsigned Instance, State, ErrorCode; } SDIO_HandleTypeDef;
typedef struct {
    uint32_t Reg_Addr;
    uint8_t ReadAfterWrite, IOFunctionNbr;
} HAL_SDIO_DirectCmd_TypeDef;
HAL_StatusTypeDef HAL_SDIO_ReadDirect(SDIO_HandleTypeDef *, const HAL_SDIO_DirectCmd_TypeDef *, uint8_t *);
HAL_StatusTypeDef HAL_SDIO_WriteDirect(SDIO_HandleTypeDef *, const HAL_SDIO_DirectCmd_TypeDef *, uint8_t);
