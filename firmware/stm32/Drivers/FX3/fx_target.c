// SPDX-License-Identifier: MIT
#include "fx_target.h"
#include "fx_target_registers.h"
#include <string.h>

static uint8_t query[FX_QUERY],reply[FX_REPLY];
static bool pending;
static fx_respond respond;

void I2C2_EV_IRQHandler(void) { HAL_I2C_EV_IRQHandler(FX_TARGET_BUS); }
void I2C2_ER_IRQHandler(void) { HAL_I2C_ER_IRQHandler(FX_TARGET_BUS); }

bool fx_target_start(fx_respond handler)
{
    if (!handler || FX_TARGET_BUS->Init.OwnAddress1!=FX_TARGET_OAR1) return false;
    respond=handler;
    pending=false;
    HAL_NVIC_SetPriority(I2C2_EV_IRQn,9,0);
    HAL_NVIC_SetPriority(I2C2_ER_IRQn,9,0);
    HAL_NVIC_EnableIRQ(I2C2_EV_IRQn);
    HAL_NVIC_EnableIRQ(I2C2_ER_IRQn);
    return HAL_I2C_EnableListen_IT(FX_TARGET_BUS)==HAL_OK;
}

void fx_target_rearm(void)
{
    if (respond && HAL_I2C_GetState(FX_TARGET_BUS)==HAL_I2C_STATE_READY)
        (void)HAL_I2C_EnableListen_IT(FX_TARGET_BUS);
}

void HAL_I2C_AddrCallback(I2C_HandleTypeDef *h,uint8_t direction,uint16_t match)
{
    (void)match;
    if (h!=FX_TARGET_BUS || !respond) return;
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
    if (h==FX_TARGET_BUS) pending=h->XferCount==0 && h->ErrorCode==HAL_I2C_ERROR_NONE;
}
void HAL_I2C_ListenCpltCallback(I2C_HandleTypeDef *h)
{
    if (h==FX_TARGET_BUS) fx_target_rearm();
}
void HAL_I2C_ErrorCallback(I2C_HandleTypeDef *h)
{
    if (h==FX_TARGET_BUS) {
        pending=false;
        fx_target_rearm();
    }
}
