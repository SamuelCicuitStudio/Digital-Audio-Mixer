// SPDX-License-Identifier: MIT
#include "w25q512.h"
#include "w25q512_registers.h"
#include "xspi.h"

// W25Q512JV-IQ, sections 8.1.1 and 8.2.13. Standard SPI only.
static bool receive(uint8_t opcode, uint32_t address, uint8_t *data, uint32_t length)
{
    XSPI_RegularCmdTypeDef command = {
        .OperationType = HAL_XSPI_OPTYPE_COMMON_CFG,
        .Instruction = opcode,
        .InstructionMode = HAL_XSPI_INSTRUCTION_1_LINE,
        .InstructionWidth = HAL_XSPI_INSTRUCTION_8_BITS,
        .AddressMode = opcode == W25Q_FAST_READ_4B ? HAL_XSPI_ADDRESS_1_LINE : HAL_XSPI_ADDRESS_NONE,
        .AddressWidth = HAL_XSPI_ADDRESS_32_BITS,
        .Address = address,
        .DummyCycles = opcode == W25Q_FAST_READ_4B ? 8u : 0u,
        .DataMode = HAL_XSPI_DATA_1_LINE,
        .DataLength = length
    };
    return HAL_XSPI_Command(&hxspi2, &command, 5) == HAL_OK &&
           HAL_XSPI_Receive(&hxspi2, data, 5) == HAL_OK;
}

bool u88_identify(void)
{
    uint8_t id[3];
    return receive(W25Q_READ_ID, 0, id, sizeof id) &&
           id[0] == W25Q_MANUFACTURER && id[1] == W25Q_MEMORY_TYPE && id[2] == W25Q_CAPACITY_ID;
}

bool u88_read(uint32_t address, uint8_t *data, uint32_t length)
{
    if (!data || !length || length > U88_MAX_READ || address > U88_CAPACITY - length)
        return false;
    uint8_t status;
    return u88_identify() && receive(W25Q_READ_SR1, 0, &status, 1) && !(status & W25Q_SR1_BUSY) &&
           receive(W25Q_FAST_READ_4B, address, data, length);
}
