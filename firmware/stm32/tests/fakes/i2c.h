// SPDX-License-Identifier: MIT
#pragma once
#include "spi.h"
extern unsigned hi2c1;
enum { I2C_MEMADD_SIZE_8BIT=1 };
HAL_StatusTypeDef HAL_I2C_Mem_Read(void *, uint16_t, uint16_t, uint16_t, uint8_t *, uint16_t, uint32_t);
typedef struct {
    struct { unsigned OwnAddress1; } Init;
    unsigned XferCount, ErrorCode;
} I2C_HandleTypeDef;
extern I2C_HandleTypeDef hi2c2;
enum { I2C2_EV_IRQn=78, I2C2_ER_IRQn, HAL_I2C_STATE_READY, I2C_FIRST_AND_LAST_FRAME,
       HAL_I2C_ERROR_NONE=0, I2C_DIRECTION_TRANSMIT=0 };
void HAL_NVIC_SetPriority(unsigned,unsigned,unsigned);
void HAL_NVIC_EnableIRQ(unsigned);
void HAL_I2C_EV_IRQHandler(I2C_HandleTypeDef *);
void HAL_I2C_ER_IRQHandler(I2C_HandleTypeDef *);
unsigned HAL_I2C_GetState(I2C_HandleTypeDef *);
unsigned HAL_GetTick(void);
unsigned HAL_I2C_EnableListen_IT(I2C_HandleTypeDef *);
unsigned HAL_I2C_Slave_Seq_Receive_IT(I2C_HandleTypeDef *,uint8_t *,unsigned,unsigned);
unsigned HAL_I2C_Slave_Seq_Transmit_IT(I2C_HandleTypeDef *,uint8_t *,unsigned,unsigned);
void HAL_I2C_AddrCallback(I2C_HandleTypeDef *,uint8_t,uint16_t);
void HAL_I2C_SlaveRxCpltCallback(I2C_HandleTypeDef *);
void HAL_I2C_ErrorCallback(I2C_HandleTypeDef *);
void HAL_I2C_ListenCpltCallback(I2C_HandleTypeDef *);
