// SPDX-License-Identifier: MIT
#include "../Drivers/W25Q512JV/w25q512.h"
#include "xspi.h"
#include <assert.h>
#include <string.h>

unsigned hxspi2;
static unsigned calls, fail, expected, size;
static uint8_t id[] = {0xef, 0x40, 0x20}, status;

HAL_StatusTypeDef HAL_XSPI_Command(unsigned *h, const XSPI_RegularCmdTypeDef *c, uint32_t timeout)
{
    const unsigned op[] = {0x9f, 0x05, 0x0c};
    assert(h == &hxspi2 && timeout == 5 && calls < 6 && !(calls & 1));
    assert(c->Instruction == op[calls/2] && c->InstructionWidth == HAL_XSPI_INSTRUCTION_8_BITS);
    assert(c->InstructionMode == HAL_XSPI_INSTRUCTION_1_LINE && c->DataMode == HAL_XSPI_DATA_1_LINE);
    if (calls == 4) {
        assert(c->AddressMode == HAL_XSPI_ADDRESS_1_LINE && c->AddressWidth == HAL_XSPI_ADDRESS_32_BITS);
        assert(c->Address == expected && c->DataLength == size && c->DummyCycles == 8);
    } else {
        assert(c->AddressMode == HAL_XSPI_ADDRESS_NONE && !c->DummyCycles);
        assert(c->DataLength == (calls ? 1 : 3));
    }
    return ++calls == fail ? HAL_TIMEOUT : HAL_OK;
}

HAL_StatusTypeDef HAL_XSPI_Receive(unsigned *h, uint8_t *data, uint32_t timeout)
{
    assert(h == &hxspi2 && timeout == 5 && (calls & 1));
    if (++calls == fail) return HAL_TIMEOUT;
    if (calls == 2) memcpy(data, id, sizeof id);
    else if (calls == 4) *data = status;
    else memset(data, 0x42, size);
    return HAL_OK;
}

int main(void)
{
    uint8_t data[256];
    assert(!u88_read(0, NULL, 1) && !u88_read(0, data, 0) && !u88_read(0, data, 257));
    assert(!u88_read(UINT32_MAX, data, 2) && !u88_read(0x03ffffff, data, 2) && !calls);
    expected = 0x00ffff80;
    size = sizeof data;
    for (fail = 1; fail <= 6; ++fail) {
        calls = 0;
        assert(!u88_read(expected, data, size) && calls == fail);
    }
    fail = calls = 0;
    id[2] ^= 1;
    assert(!u88_read(expected, data, size) && calls == 2);
    id[2] ^= 1;
    calls = 0;
    status = 1;
    assert(!u88_read(expected, data, size) && calls == 4);
    status = calls = 0;
    assert(u88_read(expected, data, size) && data[255] == 0x42);
    expected = 0x03ffffff;
    size = 1;
    calls = 0;
    assert(u88_read(expected, data, size) && calls == 6);
}
