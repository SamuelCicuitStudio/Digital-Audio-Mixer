// SPDX-License-Identifier: MIT
#include "c5_sdio.h"
#include "sdmmc.h"

static bool direct(void *bus, bool write, uint8_t fn, uint32_t address, uint8_t *data)
{
    SDIO_HandleTypeDef *card = bus;
    if (!card || !data || card->Instance != SDMMC1 ||
        card->State != HAL_SDIO_STATE_READY) return false;
    const HAL_SDIO_DirectCmd_TypeDef cmd = {
        .Reg_Addr = address, .IOFunctionNbr = fn
    };
    uint8_t received = 0;
    HAL_StatusTypeDef status = write ? HAL_SDIO_WriteDirect(card, &cmd, *data)
                                     : HAL_SDIO_ReadDirect(card, &cmd, &received);
    // STM32H7RS HAL can retain a combined CMD52 error when returning HAL_OK.
    if (status != HAL_OK || card->ErrorCode != HAL_SDIO_ERROR_NONE) return false;
    if (!write) *data = received;
    return true;
}

enum c5_phase c5_enable_step(struct c5_function *f, void *bus)
{
    const uint8_t bit = 1u << 1;
    uint8_t ready;
    if (!f) return C5_FAILED;
    switch (f->phase) {
    case C5_READ_ENABLE:
        if (!direct(bus, false, 0, SDMMC_SDIO_CCCR0_SD_BYTE2, &f->enable)) break;
        return f->phase = (f->enable & bit) ? C5_WAIT_READY : C5_SET_ENABLE;
    case C5_SET_ENABLE:
        f->enable |= bit;
        if (!direct(bus, true, 0, SDMMC_SDIO_CCCR0_SD_BYTE2, &f->enable)) break;
        return f->phase = C5_WAIT_READY;
    case C5_WAIT_READY:
        if (!direct(bus, false, 0, SDMMC_SDIO_CCCR0_SD_BYTE3, &ready)) break;
        return f->phase = (ready & bit) ? C5_READY : C5_WAIT_READY;
    case C5_READY:
        return C5_READY;
    default:
        break;
    }
    return f->phase = C5_FAILED;
}

bool c5_cmd52(void *bus, bool write, uint8_t index, uint8_t *data)
{
    // ESP-IDF 5.5.1 esp_sdio_slave_protocol, first contiguous shared bank.
    return index < 12 && direct(bus, write, 1, 0x06cu + index, data);
}
