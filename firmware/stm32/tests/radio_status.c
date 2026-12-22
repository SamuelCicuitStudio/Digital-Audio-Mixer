// SPDX-License-Identifier: MIT
#include "../Services/radio_status_service.h"
#include "sdmmc.h"
#include <assert.h>
#include <string.h>

struct mock {
    SDIO_HandleTypeDef card;
    uint8_t reg[10];
    uint8_t enable, ready;
    unsigned count, fail;
};

static HAL_StatusTypeDef transact(SDIO_HandleTypeDef *card, const HAL_SDIO_DirectCmd_TypeDef *cmd,
                                  bool write, uint8_t *value)
{
    struct mock *m = (struct mock *)card;
    if (cmd->IOFunctionNbr == 0) {
        assert(!cmd->ReadAfterWrite && (cmd->Reg_Addr == 2 || cmd->Reg_Addr == 3));
        if (++m->count == m->fail) return HAL_TIMEOUT;
        if (write) {
            assert(cmd->Reg_Addr == 2 && *value == (m->enable | 2));
            m->enable = *value;
        } else *value = cmd->Reg_Addr == 2 ? m->enable : m->ready;
        return HAL_OK;
    }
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

static void startup(void)
{
    struct mock m = {.card = {.Instance = SDMMC1, .State = HAL_SDIO_STATE_READY},
                     .enable = 4, .ready = 4};
    struct radio_start s = {0};
    assert(radio_start_step(&s, &m, 0) == C5_SET_ENABLE && m.count == 1);
    assert(radio_start_step(&s, &m, 1) == C5_WAIT_READY && m.enable == 6);
    assert(radio_start_step(&s, &m, 2) == C5_WAIT_READY);
    m.ready |= 2;
    assert(radio_start_step(&s, &m, 3) == C5_READY && m.count == 4);
    assert(radio_start_step(&s, &m, 501) == C5_READY && m.count == 4);
    s = (struct radio_start){0};
    m.ready = 0;
    assert(radio_start_step(&s, &m, UINT32_MAX-99) == C5_WAIT_READY);
    assert(radio_start_step(&s, &m, 149) == C5_WAIT_READY);
    assert(radio_start_step(&s, &m, 150) == C5_FAILED && m.count == 6);
    for (unsigned fail = 1; fail <= 3; ++fail) {
        s = (struct radio_start){0};
        m.count = m.enable = 0;
        m.fail = fail;
        for (unsigned i = 0; i < fail; ++i) radio_start_step(&s, &m, i);
        assert(s.function.phase == C5_FAILED && m.count == fail);
        assert(radio_start_step(&s, &m, 50) == C5_FAILED && m.count == fail);
    }
}

static bool radio_poll(struct radio_link *link, c5_transfer transfer, void *bus,
                       uint32_t now, enum betty_lamp lamp)
{
    struct mock *m = bus;
    for (unsigned i = 0; i < 11; ++i) {
        unsigned before = m->count;
        enum radio_result result = radio_step(link, transfer, bus, now, lamp);
        assert(m->count - before <= 1);
        if (result != RADIO_PENDING) return result == RADIO_SENT;
    }
    assert(0);
    return false;
}

static void scheduling(void)
{
    struct mock m = {.card = {.Instance = SDMMC1, .State = HAL_SDIO_STATE_READY},
                     .enable = 2, .ready = 2, .reg = BTY_RADIO_IDENT};
    struct radio_service s = {0};
    radio_service_tick(&s, &m, false, 0, BTY_USB);
    assert(!m.count);
    for (unsigned i = 0; i < 252; ++i)
        radio_service_tick(&s, &m, true, i, BTY_USB);
    assert(m.count == 8 && s.link.sampled && !s.link.present);
    ++m.reg[BTY_BEAT];
    for (unsigned i = 252; i < 263; ++i) {
        radio_service_tick(&s, &m, true, i, BTY_WAITING);
        assert(m.count == 9 + i - 252);
    }
    assert(s.link.present && m.reg[BTY_SEQUENCE] && m.reg[BTY_STATUS] == BTY_WAITING);
    radio_service_tick(&s, &m, false, 263, BTY_USB);
    assert(!s.link.present && !s.polling && s.start.function.phase == C5_READ_ENABLE);
}

int main(void)
{
    startup();
    scheduling();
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
    m.fail = 0;
    for (unsigned i = 0; i < 2; ++i) {
        assert(!radio_poll(&link, c5_cmd52, &m, 1500, BTY_USB));
        ++m.reg[BTY_BEAT];
        for (unsigned j = 0; j < 10; ++j)
            assert(radio_step(&link, c5_cmd52, &m, 1750+j, BTY_USB) == RADIO_PENDING);
        assert(packet[0] == 0);
        unsigned before = m.count;
        assert(radio_step(&link, c5_cmd52, &m, i ? 2000 : 1760,
                          i ? BTY_USB : BTY_FAULT) == RADIO_INACTIVE);
        assert(!packet[0] && !link.present && !link.step && m.count == before);
    }
}
