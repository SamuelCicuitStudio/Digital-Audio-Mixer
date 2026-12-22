// SPDX-License-Identifier: MIT
#include "tps25751.h"
#include "i2c.h"

unsigned u5_read(void *bus, uint8_t reg, uint8_t *data, unsigned size)
{
  if (bus != &hi2c1 || !data || !size || size > UINT16_MAX) return 0;
  return HAL_I2C_Mem_Read(bus, BETTY_U5_ADDR << 1, reg, I2C_MEMADD_SIZE_8BIT,
                          data, (uint16_t)size, 10) == HAL_OK ? size : 0;
}

unsigned u103_read(void *bus, uint8_t reg, uint8_t *data, unsigned size)
{
  if (bus != &hi2c1 || !data || !size || size > UINT16_MAX) return 0;
  return HAL_I2C_Mem_Read(bus, BETTY_U103_ADDR << 1, reg, I2C_MEMADD_SIZE_8BIT,
                          data, (uint16_t)size, 10) == HAL_OK ? size : 0;
}
