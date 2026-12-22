// SPDX-License-Identifier: MIT
#include "../Drivers/PGA2500/pga2500.h"
#include <assert.h>
#include <string.h>

struct fixture {
    unsigned calls, fail_at;
    enum pga2500_bank bank;
    bool corrupt;
    uint8_t stored[PGA_BYTES];
};

static bool exchange(void *arg, enum pga2500_bank bank, uint8_t *tx, uint8_t *rx)
{
    struct fixture *f = arg;
    assert(bank == f->bank);
    if (++f->calls == f->fail_at) return false;
    memcpy(rx, f->stored, PGA_BYTES);
    memcpy(f->stored, tx, PGA_BYTES);
    if (f->corrupt) rx[11] ^= 1;
    return true;
}

int main(void)
{
    struct pga2500_channel input[PGA_COUNT] = {
        {.gain_db=0, .gpo=1}, {.gain_db=10, .gpo=2}, {.gain_db=11, .gpo=4},
        {.gain_db=32, .gpo=8}, {.gain_db=64, .common_mode_servo=true},
        {.gain_db=65, .gpo=15, .disable_dc_servo=true, .lower_overload_threshold=true}
    };
    const uint8_t expected[] = {0x9f,56, 0x40,55, 8,23, 4,2, 2,1, 1,0};
    for (unsigned bank=0; bank<2; ++bank) {
        struct fixture f = {.bank=bank};
        assert(pga2500_write_verified(bank,input,exchange,&f)==PGA_OK);
        assert(f.calls==2 && !memcmp(f.stored, expected, sizeof expected));
    }
    for (unsigned i=1; i<=2; ++i) {
        struct fixture f = {.fail_at=i};
        assert(pga2500_write_verified(0,input,exchange,&f)==PGA_TRANSFER_FAILED);
        assert(f.calls==i);
    }
    struct fixture f = {.corrupt=true};
    assert(pga2500_write_verified(0,input,exchange,&f)==PGA_READBACK_FAILED);
    f.calls=0;
    assert(pga2500_write_verified(2,input,exchange,&f)==PGA_INVALID);
    input[5].gpo=16;
    assert(pga2500_write_verified(0,input,exchange,&f)==PGA_INVALID);
    input[5].gpo=0;
    for (unsigned i=0; i<=255; ++i) {
        if (i==0 || (i>=10 && i<=65)) continue;
        input[5].gain_db=(uint8_t)i;
        assert(pga2500_write_verified(0,input,exchange,&f)==PGA_INVALID);
    }
    assert(f.calls==0);
    return 0;
}
