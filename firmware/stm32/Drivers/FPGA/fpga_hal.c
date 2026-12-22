// SPDX-License-Identifier: MIT
#include "fpga_hal.h"
#include "spi.h"

bool live_exchange(void *context, uint8_t tx[8], uint8_t rx[8])
{
  if (context != &hspi1 || !tx || !rx || HAL_SPI_GetState(&hspi1) != HAL_SPI_STATE_READY) return false;
  return HAL_SPI_TransmitReceive((SPI_HandleTypeDef *)context, tx, rx,
                                 BETTY_LIVE_BYTES, 3) == HAL_OK;
}
