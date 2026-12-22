// SPDX-License-Identifier: MIT
#include <assert.h>
#include <string.h>
#include "i2c.h"
#include "../Drivers/FX3/fx_target.h"
I2C_HandleTypeDef hi2c2;
static unsigned listens,now,responses;
static uint8_t *input,output[FX_REPLY];
void HAL_NVIC_SetPriority(unsigned irq,unsigned p,unsigned sub)
{ assert((irq==78 || irq==79) && p==9 && !sub); }
void HAL_NVIC_EnableIRQ(unsigned irq) { assert(irq==78 || irq==79); }
void HAL_I2C_EV_IRQHandler(I2C_HandleTypeDef *h) { assert(h==&hi2c2); }
void HAL_I2C_ER_IRQHandler(I2C_HandleTypeDef *h) { assert(h==&hi2c2); }
unsigned HAL_I2C_GetState(I2C_HandleTypeDef *h) { assert(h==&hi2c2); return HAL_I2C_STATE_READY; }
unsigned HAL_GetTick(void) { return now; }
unsigned HAL_I2C_EnableListen_IT(I2C_HandleTypeDef *h)
{ assert(h==&hi2c2); ++listens; return HAL_OK; }
unsigned HAL_I2C_Slave_Seq_Receive_IT(I2C_HandleTypeDef *h,uint8_t *p,unsigned n,unsigned opt)
{
    assert(h==&hi2c2 && n==8 && opt==I2C_FIRST_AND_LAST_FRAME);
    input=p;
    return HAL_OK;
}
unsigned HAL_I2C_Slave_Seq_Transmit_IT(I2C_HandleTypeDef *h,uint8_t *p,unsigned n,unsigned opt)
{
    assert(h==&hi2c2 && n==10 && opt==I2C_FIRST_AND_LAST_FRAME);
    memcpy(output,p,n);
    return HAL_OK;
}
static bool answer(const uint8_t *p,uint8_t *out,uint32_t tick)
{
    assert(tick==19 && p[0]==3);
    ++responses;
    memset(out,9,FX_REPLY);
    return p[1]==0;
}
int main(void)
{
    assert(!fx_target_start(answer));
    hi2c2.Init.OwnAddress1=0x64;
    assert(fx_target_start(answer) && listens==1);
    for (unsigned i=0;i<5;i++) {
        now=1;
        HAL_I2C_AddrCallback(&hi2c2,0,0x64);
        input[0]=3;
        input[1]=i==4;
        hi2c2.XferCount=i==1;
        hi2c2.ErrorCode=i==2;
        HAL_I2C_SlaveRxCpltCallback(&hi2c2);
        if (i==3) HAL_I2C_ErrorCallback(&hi2c2);
        HAL_I2C_ListenCpltCallback(&hi2c2);
        now=19;
        HAL_I2C_AddrCallback(&hi2c2,1,0x64);
        for (unsigned j=0;j<FX_REPLY;j++) assert(output[j]==(i ? 0 : 9));
        HAL_I2C_AddrCallback(&hi2c2,1,0x64);
        for (unsigned j=0;j<FX_REPLY;j++) assert(!output[j]);
    }
    assert(responses==2 && listens==7);
}
