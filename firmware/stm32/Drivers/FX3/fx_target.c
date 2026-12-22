// SPDX-License-Identifier: MIT
#include "fx_target.h"
#include "i2c.h"
#include <string.h>

static uint8_t query[FX_QUERY],reply[FX_REPLY];
static bool pending;
static fx_respond respond;

void I2C2_EV_IRQHandler(void) { HAL_I2C_EV_IRQHandler(&hi2c2); }
void I2C2_ER_IRQHandler(void) { HAL_I2C_ER_IRQHandler(&hi2c2); }

bool fx_target_start(fx_respond handler)
{
    if (!handler || hi2c2.Init.OwnAddress1!=(FX_TARGET<<1)) return false;
    respond=handler;
    pending=false;
    HAL_NVIC_SetPriority(I2C2_EV_IRQn,9,0);
    HAL_NVIC_SetPriority(I2C2_ER_IRQn,9,0);
    HAL_NVIC_EnableIRQ(I2C2_EV_IRQn);
    HAL_NVIC_EnableIRQ(I2C2_ER_IRQn);
    return HAL_I2C_EnableListen_IT(&hi2c2)==HAL_OK;
}

void fx_target_rearm(void)
{
    if (respond && HAL_I2C_GetState(&hi2c2)==HAL_I2C_STATE_READY)
        (void)HAL_I2C_EnableListen_IT(&hi2c2);
}

void HAL_I2C_AddrCallback(I2C_HandleTypeDef *h,uint8_t direction,uint16_t match)
{
    (void)match;
    if (h!=&hi2c2 || !respond) return;
    if (direction==I2C_DIRECTION_TRANSMIT) {
        pending=false;
        memset(query,0,sizeof query);
        (void)HAL_I2C_Slave_Seq_Receive_IT(h,query,sizeof query,I2C_FIRST_AND_LAST_FRAME);
    } else {
        // Build at read time so delay between STOP and the read ages the decision.
        if (!pending || !respond(query,reply,HAL_GetTick())) memset(reply,0,sizeof reply);
        pending=false;
        (void)HAL_I2C_Slave_Seq_Transmit_IT(h,reply,sizeof reply,I2C_FIRST_AND_LAST_FRAME);
    }
}
void HAL_I2C_SlaveRxCpltCallback(I2C_HandleTypeDef *h)
{
    if (h==&hi2c2) pending=h->XferCount==0 && h->ErrorCode==HAL_I2C_ERROR_NONE;
}
void HAL_I2C_ListenCpltCallback(I2C_HandleTypeDef *h)
{
    if (h==&hi2c2) fx_target_rearm();
}
void HAL_I2C_ErrorCallback(I2C_HandleTypeDef *h)
{
    if (h==&hi2c2) {
        pending=false;
        fx_target_rearm();
    }
}
