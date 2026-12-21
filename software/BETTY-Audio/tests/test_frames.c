// SPDX-License-Identifier: MIT
#include "../src/pcie/betty_pcie.h"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    uint8_t packet[BETTY_PERIOD_BYTES];
    int32_t pcm[BETTY_CHANNELS]={-8388608,-1,0,1,8388607,123,456,-20,25,27,35,-71};
    int32_t copy[BETTY_CHANNELS];
    uint32_t position;
    for (unsigned rate=48000;rate<=96000;rate*=2) {
        const uint32_t token=(rate==48000 ? 0xb1000000u : 0xb1010000u) | 42u;
        for (unsigned flags=0;flags<256;++flags) {
            const bool ok=flags==3u || flags==7u || flags==23u;
            assert(betty_driver_reply(BETTY_ABI_V1,token,flags,token,token,rate,
                true,true,true)==(ok?token:0));
        }
        assert(!betty_driver_reply(0,token,3,token,token,rate,true,true,true));
        assert(!betty_driver_reply(BETTY_ABI_V1,token,3,token+1,token,rate,true,true,true));
        assert(!betty_driver_reply(BETTY_ABI_V1,token,3,token,token+1,rate,true,true,true));
        assert(!betty_driver_reply(BETTY_ABI_V1,token,3,token,token,rate,false,true,true));
        assert(!betty_driver_reply(BETTY_ABI_V1,token,3,token,token,rate,true,false,true));
        assert(!betty_driver_reply(BETTY_ABI_V1,token,3,token,token,rate,true,true,false));
        for (unsigned i=0;i<BETTY_PERIOD;++i) {
            uint8_t *p=packet+i*64;
            const uint32_t seq=0xfffffff0u+i;
            assert(betty_play_frame(p,pcm,token,seq,rate));
            assert(p[0]==42 && p[3]==0xb1 && p[11]==0x80 && p[15]==0xff);
            assert(!betty_get32(p+56) && !betty_get32(p+60));
            betty_put32(p+56,100+i);
            assert(betty_capture_frame(p,copy,&position,token,seq,rate));
            assert(!memcmp(pcm,copy,sizeof(pcm)) && position==100+i);
            assert(!betty_capture_frame(p,copy,&position,token-1,seq,rate));
            assert(!betty_capture_frame(p,copy,&position,token,seq+1,rate));
            p[8]=1;
            assert(!betty_capture_frame(p,copy,&position,token,seq,rate));
        }
    }
    assert(!betty_play_frame(packet,pcm,0xb1010000u,0,96000));
    assert(!betty_play_frame(packet,pcm,0xb1010001u,0,48000));
    pcm[11]=8388608;
    assert(!betty_play_frame(packet,pcm,0xb1010001u,0,96000));
    puts("PASS host ABI v1, 512 state checks, 48/96 kHz, both 2048-byte periods, signed PCM and rejection");
}
