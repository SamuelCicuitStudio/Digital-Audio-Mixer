// SPDX-License-Identifier: MIT
#include "period.h"
#include <stdio.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr,"line %d: %s\n",__LINE__,#x); return 1; } } while(0)

static int exercise(unsigned rate,unsigned channels)
{
    struct fx_audio a;
    struct fx_period state={0};
    struct fx_result result;
    uint8_t in[FX_MAX_PACKET]={0}, out[FX_MAX_PACKET], play[FX_MAX_PACKET], cap[FX_MAX_PACKET];
    memset(play,0x55,sizeof play);
    unsigned nominal=rate/8000;
    struct fx_buffers io={in,play,0,0,out,cap,sizeof out,sizeof cap};
    CHECK(fx_uac_init(&a,channels,rate,true));
    CHECK(fx_uac_alt(&a,FX_PLAY_IF,1) && fx_uac_alt(&a,FX_CAPTURE_IF,1));
    uint32_t id=UINT32_MAX-64;
    for (unsigned t=0;t<272;t++) {
        if (t==136) CHECK(fx_uac_alt(&a,FX_CAPTURE_IF,0));
        if (t==160) CHECK(fx_uac_alt(&a,FX_CAPTURE_IF,1));
        if (t==192) CHECK(fx_uac_alt(&a,FX_PLAY_IF,0));
        if (t==208) CHECK(fx_uac_alt(&a,FX_PLAY_IF,1));
        const unsigned frames=nominal+(t==63);
        for (unsigned f=0;f<frames;f++,id++) {
            uint8_t *p=in+f*FX_FRAME_BYTES;
            for (unsigned k=0;k<4;k++) p[4*k]=(uint8_t)(id>>(8*k));
            p[20]=0xb3;
            p[1]=0x33;
            p[24]=0x77;
        }
        io.fpga_bytes=frames*FX_FRAME_BYTES;
        io.pc_bytes=(t==3 || !a.pcm.playback_mask) ? 0 : nominal*channels*4;
        CHECK(fx_period_service(&state,&a,UINT32_MAX-99+t,&io,&result));
        CHECK(result.send_feedback==(t%8==0 && a.pcm.playback_mask));
        if (result.send_feedback) {
            CHECK(result.feedback[2]==nominal && result.feedback[3]==0);
            CHECK(result.feedback[0]==0 && result.feedback[1]==((t>=128 && t<192)?2:0));
        }
        CHECK(result.capture_bytes==(a.pcm.capture_mask ? frames*channels*4 : 0));
        if (result.capture_bytes) CHECK(!cap[0] && cap[1]==(channels==2?0x77:0x33));
        CHECK(result.playback_bytes==(a.pcm.playback_mask ? nominal*FX_FRAME_BYTES : 0));
        CHECK(result.inserted_silence==(t==3));
        if (t==3) {
            for (size_t i=0;i<result.playback_bytes;i++) CHECK(!out[i]);
        } else if (result.playback_bytes) CHECK(out[1]==0x55 && !out[0]);
    }
    CHECK(state.underruns==1);
    CHECK(!fx_period_service(&state,&a,999,&io,&result));
    CHECK(!a.locked && !state.playing && !result.playback_bytes && !result.capture_bytes);
    for (unsigned test=0;test<3;test++) {
        CHECK(fx_uac_init(&a,channels,rate,true));
        CHECK(fx_uac_alt(&a,FX_PLAY_IF,1) && fx_uac_alt(&a,FX_CAPTURE_IF,1));
        struct fx_buffers bad=io;
        if (test==0) --bad.pc_bytes;
        if (test==1) bad.pc_capacity=0;
        if (test==2) bad.fpga_capacity=0;
        CHECK(!fx_period_service(&state,&a,0,&bad,&result));
        CHECK(!a.locked && !result.send_feedback && !result.capture_bytes && !result.playback_bytes);
    }
    return 0;
}

int main(void)
{
    for (unsigned rate=48000;rate<=96000;rate*=2)
        for (unsigned n=2;n<=12;n+=10) CHECK(!exercise(rate,n));
    puts("PASS 1088 intervals, measured feedback, duplex, one-way, silence and fault disarm");
    return 0;
}
