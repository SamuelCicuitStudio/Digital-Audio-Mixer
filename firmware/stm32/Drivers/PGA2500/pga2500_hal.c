// SPDX-License-Identifier: MIT
#include "pga2500_hal.h"
#include "spi.h"

bool pga2500_spi2(void *context, enum pga2500_bank bank,
                  uint8_t tx[PGA_BYTES], uint8_t rx[PGA_BYTES])
{
    if (context != &hspi2 || !tx || !rx || (unsigned)bank > PGA_FLEX_07_12 ||
        HAL_SPI_GetState(&hspi2) != HAL_SPI_STATE_READY) return false;
    GPIO_TypeDef *port = bank == PGA_FLEX_01_06 ? AFE_L_CS_N_GPIO_Port : AFE_R_CS_N_GPIO_Port;
    uint16_t pin = bank == PGA_FLEX_01_06 ? AFE_L_CS_N_Pin : AFE_R_CS_N_Pin;
    // Both selects also gate U76. Refuse to take over an active chain.
    if (HAL_GPIO_ReadPin(AFE_L_CS_N_GPIO_Port, AFE_L_CS_N_Pin) != GPIO_PIN_SET ||
        HAL_GPIO_ReadPin(AFE_R_CS_N_GPIO_Port, AFE_R_CS_N_Pin) != GPIO_PIN_SET) return false;
    HAL_GPIO_WritePin(port, pin, GPIO_PIN_RESET);
    HAL_StatusTypeDef status = HAL_SPI_TransmitReceive(&hspi2, tx, rx, PGA_BYTES, 3);
    HAL_GPIO_WritePin(port, pin, GPIO_PIN_SET);
    return status == HAL_OK;
}
