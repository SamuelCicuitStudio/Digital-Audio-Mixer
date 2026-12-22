// SPDX-License-Identifier: MIT
#include "cirrus.h"
#include "spi.h"

bool cirrus_spi4(void *context, enum cirrus_device device, uint8_t *tx, uint8_t *rx)
{
    static const struct { GPIO_TypeDef *port; uint16_t pin; } cs[CIRRUS_COUNT] = {
        [CS5308_ADC0] = {ADC0_CS_N_GPIO_Port, ADC0_CS_N_Pin},
        [CS5308_ADC1] = {ADC1_CS_N_GPIO_Port, ADC1_CS_N_Pin},
        [CS4308_DAC0] = {DAC0_CS_N_GPIO_Port, DAC0_CS_N_Pin},
        [CS4308_DAC1] = {DAC1_CS_N_GPIO_Port, DAC1_CS_N_Pin}
    };
    if (context != &hspi4 || !tx || !rx || (unsigned)device >= CIRRUS_COUNT ||
        HAL_SPI_GetState(&hspi4) != HAL_SPI_STATE_READY) return false;
    for (unsigned i=0; i<CIRRUS_COUNT; ++i)
        if (HAL_GPIO_ReadPin(cs[i].port, cs[i].pin) != GPIO_PIN_SET) return false;
    HAL_GPIO_WritePin(cs[device].port, cs[device].pin, GPIO_PIN_RESET);
    HAL_StatusTypeDef status = HAL_SPI_TransmitReceive(&hspi4, tx, rx, CIRRUS_BYTES, 3);
    HAL_GPIO_WritePin(cs[device].port, cs[device].pin, GPIO_PIN_SET);
    return status == HAL_OK;
}
