// SPDX-License-Identifier: MIT
#include "c5_sdio.h"
#include "sdmmc.h"

bool c5_cmd52(void *bus, bool write, uint8_t index, uint8_t *data)
{
    SDIO_HandleTypeDef *card = bus;
    // ESP-IDF 5.5.1 esp_sdio_slave_protocol, first contiguous shared bank.
    if (!card || !data || index >= 12 || card->Instance != SDMMC1 ||
        card->State != HAL_SDIO_STATE_READY) return false;
    const HAL_SDIO_DirectCmd_TypeDef cmd = {
        .Reg_Addr = 0x06cu + index, .IOFunctionNbr = 1
    };
    uint8_t received = 0;
    HAL_StatusTypeDef status = write ? HAL_SDIO_WriteDirect(card, &cmd, *data)
                                     : HAL_SDIO_ReadDirect(card, &cmd, &received);
    // STM32H7RS HAL can retain a combined CMD52 error when returning HAL_OK.
    if (status != HAL_OK || card->ErrorCode != HAL_SDIO_ERROR_NONE) return false;
    if (!write) *data = received;
    return true;
}
