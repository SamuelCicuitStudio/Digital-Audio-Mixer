// SPDX-License-Identifier: MIT
#include "tca9535.h"
#include "tca9535_registers.h"
#include "i2c.h"

static bool u82_read(uint8_t reg, uint8_t *value)
{
  // HAL uses the shifted 7-bit address. Never write the shared request latches.
  return HAL_I2C_Mem_Read(&hi2c1, BETTY_U82_ADDR << 1, reg, I2C_MEMADD_SIZE_8BIT,
                          value, 1, 3) == HAL_OK;
}

bool u82_read_port1(struct u82_port1 *out)
{
  struct u82_port1 sample;
  if (!out || !u82_read(TCA9535_CONFIG_1, &sample.direction) ||
      !u82_read(TCA9535_POLARITY_1, &sample.polarity) || !u82_read(TCA9535_INPUT_1, &sample.input))
    return false;
  *out = sample;
  return true;
}
