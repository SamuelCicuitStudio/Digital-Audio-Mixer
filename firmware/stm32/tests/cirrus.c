// SPDX-License-Identifier: MIT
#include "../Drivers/Cirrus/cirrus.h"
#include <assert.h>
#include <string.h>

struct mock { unsigned calls; enum cirrus_device target; uint8_t tx[6]; unsigned id; bool fail; };
static bool transfer(void *context, enum cirrus_device part, uint8_t *tx, uint8_t *rx)
{
    struct mock *m=context;
    m->calls++;
    assert(part==m->target && !memcmp(tx,m->tx,6));
    rx[4]=(uint8_t)(m->id >> 8);
    rx[5]=(uint8_t)m->id;
    return !m->fail;
}

int main(void)
{
    struct mock m={.tx={0x80}};
    const struct cirrus_bus bus={transfer,&m};
    for (unsigned i=0; i<4; ++i) {
        m.target=i;
        m.id=i<2 ? 0x5308 : 0x4308;
        assert(cirrus_identify(&bus,i));
        m.id ^= 0x1000;
        assert(!cirrus_identify(&bus,i));
    }
    uint16_t value=0xbeef;
    m.fail=true;
    assert(!cirrus_read(&bus,3,0,&value) && value==0xbeef);
    m.fail=false;
    memcpy(m.tx,(uint8_t[]){0x12,0x34,0,0,0xab,0xcd},6);
    assert(cirrus_write(&bus,3,0x1234,0xabcd));
    assert(!cirrus_write(&bus,3,0,1));
    assert(!cirrus_read(&bus,3,0x8000,&value));
    assert(!cirrus_read(&bus,3,1,&value));
    assert(!cirrus_read(&bus,4,0,&value));
    assert(m.calls==10);
    return 0;
}
