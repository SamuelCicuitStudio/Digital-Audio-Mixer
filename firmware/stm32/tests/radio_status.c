// SPDX-License-Identifier: MIT
#include "../Services/radio_status_service.h"
#include <assert.h>
#include <string.h>

struct mock {
    uint8_t reg[10];
    unsigned count, fail;
};

static bool transfer(void *ctx, bool write, uint8_t index, uint8_t *value)
{
    struct mock *m = ctx;
    assert(index < sizeof m->reg);
    assert(write == (index >= BTY_SEQUENCE));
    if (++m->count == m->fail) return false;
    if (write) {
        if (index != BTY_SEQUENCE) assert(!m->reg[BTY_SEQUENCE]);
        m->reg[index] = *value;
    } else *value = m->reg[index];
    return true;
}

int main(void)
{
    const uint8_t ident[] = BTY_RADIO_IDENT;
    struct mock m = {0};
    memcpy(m.reg, ident, sizeof ident);
    struct radio_link link = {.sequence=255};
    struct betty_lamp_reader reader = {0};
    uint8_t *packet = m.reg + BTY_SEQUENCE;
    m.reg[BTY_BEAT] = 255;
    assert(!radio_poll(&link, transfer, &m, UINT32_MAX-249, BTY_USB));
    m.reg[BTY_BEAT] = 0;
    assert(radio_poll(&link, transfer, &m, 0, BTY_USB));
    assert(packet[0] == 1 && betty_lamp_poll(&reader, packet, packet[0]) == BTY_UNKNOWN);
    assert(radio_poll(&link, transfer, &m, 250, BTY_NETWORK));
    assert(betty_lamp_poll(&reader, packet, packet[0]) == BTY_NETWORK);
    assert(!radio_poll(&link, transfer, &m, 750, BTY_USB));
    assert(!link.present);
    for (unsigned i = 0; i < sizeof ident; ++i) {
        m.reg[i] ^= 1;
        ++m.reg[BTY_BEAT];
        assert(!radio_poll(&link, transfer, &m, 1000, BTY_USB));
        assert(!link.sampled);
        m.reg[i] ^= 1;
    }
    for (unsigned i = 1; i <= 11; ++i) {
        m.fail = 0;
        assert(!radio_poll(&link, transfer, &m, 1100, BTY_USB));
        ++m.reg[BTY_BEAT];
        m.count = 0;
        m.fail = i;
        assert(!radio_poll(&link, transfer, &m, 1350, BTY_USB));
        assert(!link.present && !link.sampled);
        if (i > 7) assert(!packet[0]);
    }
}
