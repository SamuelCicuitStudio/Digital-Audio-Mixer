// SPDX-License-Identifier: MIT
#include "../Services/radio_status_service.h"
#include "sdmmc.h"
#include <assert.h>
#include <string.h>

struct mock {
    SDIO_HandleTypeDef card;
    uint8_t reg[10];
    unsigned count, fail;
};

static HAL_StatusTypeDef transact(SDIO_HandleTypeDef *card, const HAL_SDIO_DirectCmd_TypeDef *cmd,
                                  bool write, uint8_t *value)
{
    struct mock *m = (struct mock *)card;
    assert(cmd->IOFunctionNbr == 1 && cmd->ReadAfterWrite == 0);
    unsigned index = cmd->Reg_Addr - 0x06c;
    assert(index < sizeof m->reg);
    assert(write == (index >= BTY_SEQUENCE));
    card->ErrorCode = 0;
    if (++m->count == m->fail) {
        if (m->fail % 2) return HAL_TIMEOUT;
        card->ErrorCode = 15;
        *value = 255;
        return HAL_OK;
    }
    if (write) {
        if (index != BTY_SEQUENCE) assert(!m->reg[BTY_SEQUENCE]);
        m->reg[index] = *value;
    } else *value = m->reg[index];
    return HAL_OK;
}

HAL_StatusTypeDef HAL_SDIO_ReadDirect(SDIO_HandleTypeDef *card, const HAL_SDIO_DirectCmd_TypeDef *cmd,
                                      uint8_t *value)
{
    return transact(card, cmd, false, value);
}

HAL_StatusTypeDef HAL_SDIO_WriteDirect(SDIO_HandleTypeDef *card, const HAL_SDIO_DirectCmd_TypeDef *cmd,
                                       uint8_t value)
{
    return transact(card, cmd, true, &value);
}

int main(void)
{
    const uint8_t ident[] = BTY_RADIO_IDENT;
    struct mock m = {.card = {.Instance = SDMMC1}};
    uint8_t data = 42;
    assert(!c5_cmd52(&m.card, false, 0, &data));
    m.card.State = HAL_SDIO_STATE_READY;
    assert(!c5_cmd52(&m.card, false, 12, &data));
    assert(m.count == 0);
    m.count = 1;
    m.fail = 2;
    assert(!c5_cmd52(&m.card, false, 0, &data) && data == 42);
    m.fail = 0;
    memcpy(m.reg, ident, sizeof ident);
    struct radio_link link = {.sequence=255};
    struct betty_lamp_reader reader = {0};
    uint8_t *packet = m.reg + BTY_SEQUENCE;
    m.reg[BTY_BEAT] = 255;
    assert(!radio_poll(&link, c5_cmd52, &m.card, UINT32_MAX-249, BTY_USB));
    m.reg[BTY_BEAT] = 0;
    assert(radio_poll(&link, c5_cmd52, &m.card, 0, BTY_USB));
    assert(packet[0] == 1 && betty_lamp_poll(&reader, packet, packet[0]) == BTY_UNKNOWN);
    assert(radio_poll(&link, c5_cmd52, &m.card, 250, BTY_NETWORK));
    assert(betty_lamp_poll(&reader, packet, packet[0]) == BTY_NETWORK);
    assert(!radio_poll(&link, c5_cmd52, &m.card, 750, BTY_USB));
    assert(!link.present);
    for (unsigned i = 0; i < sizeof ident; ++i) {
        m.reg[i] ^= 1;
        ++m.reg[BTY_BEAT];
        assert(!radio_poll(&link, c5_cmd52, &m.card, 1000, BTY_USB));
        assert(!link.sampled);
        m.reg[i] ^= 1;
    }
    for (unsigned i = 1; i <= 11; ++i) {
        m.fail = 0;
        assert(!radio_poll(&link, c5_cmd52, &m.card, 1100, BTY_USB));
        ++m.reg[BTY_BEAT];
        m.count = 0;
        m.fail = i;
        assert(!radio_poll(&link, c5_cmd52, &m.card, 1350, BTY_USB));
        assert(!link.present && !link.sampled);
        if (i > 7) assert(!packet[0]);
    }
}
