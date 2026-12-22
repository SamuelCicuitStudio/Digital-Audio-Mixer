// SPDX-License-Identifier: MIT
#pragma once
#include "spi.h"
enum { HAL_XSPI_OPTYPE_COMMON_CFG, HAL_XSPI_INSTRUCTION_1_LINE,
       HAL_XSPI_INSTRUCTION_8_BITS, HAL_XSPI_ADDRESS_NONE, HAL_XSPI_ADDRESS_1_LINE,
       HAL_XSPI_ADDRESS_32_BITS, HAL_XSPI_DATA_1_LINE };
typedef struct {
    uint32_t OperationType, Instruction, InstructionMode, InstructionWidth,
             AddressMode, AddressWidth, Address, DummyCycles, DataMode, DataLength;
} XSPI_RegularCmdTypeDef;
extern unsigned hxspi2;
HAL_StatusTypeDef HAL_XSPI_Command(unsigned *, const XSPI_RegularCmdTypeDef *, uint32_t);
HAL_StatusTypeDef HAL_XSPI_Receive(unsigned *, uint8_t *, uint32_t);
