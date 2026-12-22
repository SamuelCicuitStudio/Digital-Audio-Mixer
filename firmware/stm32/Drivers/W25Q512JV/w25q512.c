// SPDX-License-Identifier: MIT
#include "w25q512.h"
#include "xspi.h"

// W25Q512JV-IQ, sections 8.1.1 and 8.2.13. Standard SPI only.
static bool receive(uint8_t opcode, uint32_t address, uint8_t *data, uint32_t length)
{
    XSPI_RegularCmdTypeDef command = {
        .OperationType = HAL_XSPI_OPTYPE_COMMON_CFG,
        .Instruction = opcode,
        .InstructionMode = HAL_XSPI_INSTRUCTION_1_LINE,
        .InstructionWidth = HAL_XSPI_INSTRUCTION_8_BITS,
        .AddressMode = opcode == 0x0c ? HAL_XSPI_ADDRESS_1_LINE : HAL_XSPI_ADDRESS_NONE,
        .AddressWidth = HAL_XSPI_ADDRESS_32_BITS,
        .Address = address,
        .DummyCycles = opcode == 0x0c ? 8u : 0u,
        .DataMode = HAL_XSPI_DATA_1_LINE,
        .DataLength = length
    };
    return HAL_XSPI_Command(&hxspi2, &command, 5) == HAL_OK &&
           HAL_XSPI_Receive(&hxspi2, data, 5) == HAL_OK;
}

bool u88_identify(void)
{
    uint8_t id[3];
    return receive(0x9f, 0, id, sizeof id) &&
           id[0] == 0xef && id[1] == 0x40 && id[2] == 0x20;
}

bool u88_read(uint32_t address, uint8_t *data, uint32_t length)
{
    if (!data || !length || length > U88_MAX_READ || address > U88_CAPACITY - length)
        return false;
    uint8_t status;
    return u88_identify() && receive(0x05, 0, &status, 1) && !(status & 1u) &&
           receive(0x0c, address, data, length);
}
