// SPDX-License-Identifier: MIT
#include "stream.h"
#include <stdio.h>
#include <string.h>
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"failed line %d\n",__LINE__); return 1; } } while(0)
int main(void)
{
    struct fx_stream s={0};
    uint8_t a[FX_MAX_PACKET], b[FX_MAX_PACKET], c[FX_MAX_PACKET];
    for (unsigned i=0;i<sizeof a;i++) a[i]=(uint8_t)(i*79+31);
    CHECK(!fx_open(&s,192000,12,1,1) && !fx_open(&s,48000,2,4,1));
    for (unsigned r=48000;r<=96000;r*=2)
        for (unsigned n=2;n<=12;n+=10)
            for (unsigned frames=r/8000-1;frames<=r/8000+1;frames++) {
                unsigned mask=(1u<<n)-1, bytes=frames*n*4, wide=frames*48;
                CHECK(fx_open(&s,r,n,mask,mask));
                CHECK(!fx_open(&s,r,n,1,1));
                CHECK(!fx_play(&s,b,wide-1,a,bytes));
                CHECK(!fx_play(&s,b,sizeof b,a,bytes-1));
                CHECK(!fx_play(&s,b,sizeof b,a,SIZE_MAX));
                CHECK(fx_play(&s,b,sizeof b,a,bytes)==wide);
                for (unsigned i=0;i<wide;i++)
                    if (i%48>=n*4) CHECK(!b[i]);
                if (n==2) {
                    for (unsigned i=0;i<frames;i++)
                        for (unsigned j=0;j<6;j++)
                            b[i*48+(6+j)*4]=a[i*8+(j/3)*4+1+j%3];
                }
                CHECK(fx_capture(&s,c,sizeof c,b,wide)==bytes);
                for (unsigned i=0;i<bytes;i++) CHECK(c[i]==(i%4?a[i]:0));
                fx_stop(&s);
                CHECK(!fx_capture(&s,c,sizeof c,b,wide));
            }
    CHECK(fx_open(&s,48000,12,1,2));
    CHECK(fx_play(&s,b,sizeof b,a,288)==288);
    CHECK(fx_capture(&s,c,sizeof c,b,288)==288);
    for (unsigned i=0;i<288;i++) CHECK(!c[i]);
    puts("PASS FX3 HS/SS PCM sizes, padding, masks, stereo, pause and invalid packets");
    return 0;
}
