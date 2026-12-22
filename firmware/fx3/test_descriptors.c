// SPDX-License-Identifier: MIT
#include "descriptors.h"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <string.h>

struct capture { unsigned count,fail; uint8_t *table[FX_DESC_COUNT]; };
static bool save(enum fx_descriptor k,uint8_t *d,void *ctx)
{
    struct capture *c=ctx;
    assert((unsigned)k==c->count && ((uintptr_t)d&31)==0);
    c->table[c->count++]=d;
    return (unsigned)k!=c->fail;
}
int main(void)
{
    struct fx_descriptors d;
    struct capture c={0};
    struct fx_identity id={0x1234,0x5678,0x0102,0x0123456789abcdefULL};
    for (unsigned i=0;i<FX_DESC_COUNT;i++) {
        c=(struct capture){.fail=i};
        assert(!fx_describe(&d,&id,2,true,0,save,&c) && c.count==i+1);
    }
    for (unsigned n=2;n<=12;n+=10) for (int ac=0;ac<=1;ac++) {
        c=(struct capture){.fail=FX_DESC_COUNT};
        assert(fx_describe(&d,&id,n,ac,ac?0:496,save,&c));
        assert(c.count==FX_DESC_COUNT && c.table[FX_CFG_SS]==d.ss);
        assert(d.device_ss[7]==9 && d.device_hs[7]==64);
        assert(!memcmp(d.device_hs+8,d.device_ss+8,10));
        assert(!memcmp(d.device_ss+8,"\x34\x12\x78\x56\x02\x01\x01\x02\x03\x01",10));
        assert(d.qualifier[7]==64 && d.fs[2]==18 && !d.fs[13]);
        assert(d.bos[2]==5+7+10 && d.bos[4]==2 && d.bos[16]==14 && d.bos[18]==2);
        assert(d.hs[2]==FX_HS_CONFIG && d.ss[2]==FX_SS_CONFIG);
        assert(d.hs[7]==(ac?192:128) && d.ss[7]==d.hs[7]);
        assert(d.hs[8]==(ac?0:248) && d.ss[8]==(ac?0:62));
        assert(d.serial[0]==34 && d.serial[1]==3);
        for (unsigned i=0;i<16;i++) {
            assert(d.serial[2+i*2]=="0123456789ABCDEF"[i]);
            assert(!d.serial[3+i*2]);
        }
    }
    c=(struct capture){0};
    assert(!fx_describe(&d,&id,1,true,0,save,&c));
    assert(!fx_describe(&d,&id,12,false,501,save,&c));
    id.revision_bcd=0x012a;
    assert(!fx_describe(&d,&id,2,true,0,save,&c));
    id.revision_bcd=1;
    id.serial=UINT64_MAX;
    assert(!fx_describe(&d,&id,2,true,0,save,&c));
    id.serial=0;
    assert(!fx_describe(&d,&id,2,true,0,save,&c));
    id.serial=1;
    id.vendor=0;
    assert(!fx_describe(&d,&id,2,true,0,save,&c));
    assert(c.count==0);
}
