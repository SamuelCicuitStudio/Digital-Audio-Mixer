// SPDX-License-Identifier: MIT
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "../stm32/Policy/wav.h"

static struct wav_queue q;
int main(void)
{
    uint8_t h[WAV_HEADER], f[6];
    uint32_t frames,l,r;
    assert(!wav_header(h,UINT32_MAX));
    assert(wav_header(h,48000));
    assert(wav_parse(h,288044,&frames) && frames==48000);
    assert(!wav_parse(h,288043,&frames));
    assert(!wav_parse(h,288038,&frames));
    for (int i=0;i<WAV_HEADER;i++) {
        h[i]^=1; assert(!wav_parse(h,288044,&frames)); h[i]^=1;
    }
    wav_pack(f,0x80000000,0x7fffff00);
    assert(!memcmp(f,(uint8_t[]){0,0,128,255,255,127},6));
    wav_init(&q);
    FILE *disk=tmpfile();
    assert(disk);
    assert(fwrite(h,1,sizeof h,disk)==sizeof h);
    for (int pass=0;pass<4;pass++) {
        int blocks=pass<3?48:44;
        for (int j=0;j<blocks;j++) {
            uint8_t *p=wav_reserve(&q);
            assert(p);
            for (int i=0;i<BLOCK_FRAMES;i++) {
                uint32_t n=(unsigned)(pass*48+j)*256+i;
                wav_pack(p+6*i,n<<8,(0u-n)<<8);
            }
            wav_publish(&q);
        }
        if (blocks==48) assert(wav_reserve(&q)==NULL);
        for (int j=0;j<blocks;j++) {
            const uint8_t *p=wav_peek(&q);
            size_t size=(pass==3 && j==43)?768:BLOCK_BYTES;
            assert(p && fwrite(p,1,size,disk)==size);
            wav_release(&q);
        }
        assert(!wav_peek(&q));
    }
    assert(ftell(disk)==288044);
    rewind(disk);
    assert(fread(h,1,WAV_HEADER,disk)==WAV_HEADER && wav_parse(h,288044,&frames));
    for (uint32_t n=0;n<frames;n++) {
        assert(fread(f,1,6,disk)==6);
        wav_unpack(f,&l,&r);
        assert(l==n<<8 && r==(0u-n)<<8);
    }
    assert(fclose(disk)==0);
    puts("PASS stereo WAV 48000 frames to temporary file and back, queue wrap and bad headers");
    return 0;
}
