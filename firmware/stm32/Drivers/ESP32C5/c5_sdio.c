// SPDX-License-Identifier: MIT
#include "c5_sdio.h"
#include "sdmmc.h"
#include "c5_registers.h"

enum c5_card_phase c5_card_step(struct c5_card *card, void *bus, uint32_t now)
{
    SDIO_HandleTypeDef *host = bus;
    uint32_t ocr = 0;
    const uint32_t supply = C5_OCR_SUPPLY; // 3.2-3.3 V, never request S18R.
    if (!card) return C5_CARD_FAILED;
    if (!host || host->Instance != SDMMC1) return card->phase = C5_CARD_FAILED;
    switch (card->phase) {
    case C5_POWER: {
        uint32_t hz = HAL_RCCEx_GetPeriphCLKFreq(RCC_PERIPHCLK_SDMMC12);
        if (hz < 800000u || hz > 400000000u) break;
        host->Init.ClockEdge = SDMMC_CLOCK_EDGE_RISING;
        host->Init.ClockPowerSave = SDMMC_CLOCK_POWER_SAVE_DISABLE;
        host->Init.BusWide = SDMMC_BUS_WIDE_1B;
        host->Init.HardwareFlowControl = SDMMC_HARDWARE_FLOW_CONTROL_DISABLE;
        host->Init.ClockDiv = (hz + 799999u) / 800000u;
        host->State = HAL_SDIO_STATE_BUSY;
        if (SDMMC_Init(SDMMC1, host->Init) != HAL_OK ||
            SDMMC_PowerState_ON(SDMMC1) != HAL_OK) break;
        card->powered_ms = now;
        return card->phase = C5_IDLE;
    }
    case C5_IDLE:
        if (now - card->powered_ms < 2u) return C5_IDLE;
        if (SDMMC_CmdGoIdleState(SDMMC1)) break;
        return card->phase = C5_QUERY;
    case C5_QUERY:
    case C5_NEGOTIATE:
        if (SDMMC_CmdSendOperationcondition(SDMMC1, card->phase == C5_QUERY ? 0 : supply, &ocr)
            || !(ocr & C5_OCR_FUNCTIONS) || !(ocr & supply)) break;
        if (card->phase == C5_QUERY || !(ocr & C5_OCR_READY))
            return card->phase = C5_NEGOTIATE;
        return card->phase = C5_ADDRESS;
    case C5_ADDRESS:
        if (SDMMC_CmdSetRelAdd(SDMMC1, &card->rca) || !card->rca) break;
        return card->phase = C5_SELECT;
    case C5_SELECT:
        if (SDMMC_CmdSelDesel(SDMMC1, (uint32_t)card->rca << 16)) break;
        host->Context = SDIO_CONTEXT_NONE;
        host->ErrorCode = HAL_SDIO_ERROR_NONE;
        host->State = HAL_SDIO_STATE_READY;
        return card->phase = C5_SELECTED;
    case C5_SELECTED:
        return C5_SELECTED;
    default:
        return C5_CARD_FAILED;
    }
    host->State = HAL_SDIO_STATE_RESET;
    return card->phase = C5_CARD_FAILED;
}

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
    const uint8_t bit = C5_FUNCTION_BIT;
    uint8_t ready;
    if (!f) return C5_FAILED;
    switch (f->phase) {
    case C5_READ_ENABLE:
        if (!direct(bus, false, 0, C5_IO_ENABLE, &f->enable)) break;
        return f->phase = (f->enable & bit) ? C5_WAIT_READY : C5_SET_ENABLE;
    case C5_SET_ENABLE:
        f->enable |= bit;
        if (!direct(bus, true, 0, C5_IO_ENABLE, &f->enable)) break;
        return f->phase = C5_WAIT_READY;
    case C5_WAIT_READY:
        if (!direct(bus, false, 0, C5_IO_READY, &ready)) break;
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
    return index < C5_SHARED_SIZE && direct(bus, write, 1, C5_SHARED_BASE + index, data);
}
