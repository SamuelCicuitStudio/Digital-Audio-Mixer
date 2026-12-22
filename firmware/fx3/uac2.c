// SPDX-License-Identifier: MIT
#include "uac2.h"
#include <string.h>

static bool valid_rate(unsigned rate) { return rate==48000 || rate==96000; }
static bool valid_width(unsigned n) { return n==2 || n==FX_CHANNELS; }
static void put32(uint8_t *p,uint32_t v)
{
    for (unsigned i=0;i<4;i++) p[i]=(uint8_t)(v>>(8*i));
}

size_t fx_uac_config(uint8_t *dst,size_t capacity,unsigned channels,
                     bool ss,bool self_powered,unsigned bus_ma)
{
    const unsigned total=ss ? FX_SS_CONFIG : FX_HS_CONFIG;
    const unsigned units=ss ? 8 : 2;
    if (!dst || capacity<total || !valid_width(channels) ||
        bus_ma>(ss ? 896u : 500u) || (!self_powered && !bus_ma)) return 0;
    const uint8_t n=(uint8_t)channels, map=n==2 ? 3 : 0;
    const unsigned packet=13u*4u*n;
    size_t off=0;
    // Keep output bounded even if a future descriptor changes size.
#define APPEND(...) do { const uint8_t part[]={__VA_ARGS__}; \
    if (sizeof part>total-off || part[0]!=sizeof part) return 0; \
    memcpy(dst+off,part,sizeof part); off+=sizeof part; } while(0)
    APPEND(9,2,total&255,total>>8,3,1,0,self_powered?0xc0:0x80,(bus_ma+units-1)/units);
    APPEND(8,11,0,3,1,0,0x20,0);  // Audio function
    APPEND(9,4,0,0,0,1,1,0x20,0);
    // AudioControl header plus one clock, two input and two output terminals.
    APPEND(9,0x24,1,0,2,8,75,0,0);
    // Internal fixed clock. Read-only frequency and clock validity.
    APPEND(8,0x24,10,FX_CLOCK,1,5,0,0);
    for (unsigned dir=0;dir<2;dir++) {
        const uint8_t input=dir?3:1, output=input+1;
        // Playback from USB to the line path, capture from line to USB.
        APPEND(17,0x24,2,input,dir?3:1,dir?6:1,0,FX_CLOCK,n,map,0,0,0,0,0,0,0);
        APPEND(12,0x24,3,output,dir?1:3,dir?1:6,0,input,FX_CLOCK,0,0,0);
    }
    for (unsigned dir=0;dir<2;dir++) {
        const uint8_t iface=dir ? FX_CAPTURE_IF : FX_PLAY_IF;
        APPEND(9,4,iface,0,0,1,2,0x20,0);
        APPEND(9,4,iface,1,dir?1:2,1,2,0x20,0);
        APPEND(16,0x24,1,dir?4:1,0,1,1,0,0,0,n,map,0,0,0,0);
        APPEND(6,0x24,2,1,4,24);
        APPEND(7,5,dir?FX_CAPTURE_EP:FX_PLAY_EP,5,packet&255,packet>>8,1);
        if (ss) APPEND(6,0x30,0,0,packet&255,packet>>8);
        APPEND(8,0x25,1,0,0,0,0,0);
        if (!dir) {
            APPEND(7,5,FX_FEEDBACK_EP,0x11,4,0,4);
            if (ss) APPEND(6,0x30,0,0,4,0);
        }
    }
#undef APPEND
    return off==total ? off : 0;
}

bool fx_uac_init(struct fx_audio *a,unsigned channels,unsigned rate,bool locked)
{
    if (!a || !valid_width(channels) || !valid_rate(rate)) return false;
    *a=(struct fx_audio){.channels=channels,.rate=rate,.locked=locked};
    return true;
}

void fx_uac_lost_clock(struct fx_audio *a)
{
    if (a) {
        a->locked=false;
        a->tracking=false;
        a->playback_level=0;
        fx_stop(&a->pcm);
    }
}

bool fx_uac_alt(struct fx_audio *a,unsigned iface,unsigned alt)
{
    if (!a || (iface!=FX_PLAY_IF && iface!=FX_CAPTURE_IF) || alt>1 ||
        !valid_width(a->channels) || (alt && !a->locked)) return false;
    uint16_t mask=alt ? (uint16_t)((1u<<a->channels)-1) : 0;
    uint16_t cap=iface==FX_CAPTURE_IF ? mask : a->pcm.capture_mask;
    uint16_t play=iface==FX_PLAY_IF ? mask : a->pcm.playback_mask;
    struct fx_stream next={0};
    if ((cap||play) && !fx_open(&next,a->rate,a->channels,cap,play)) return false;
    if (!cap && !play) { a->tracking=false; a->playback_level=0; }
    a->pcm=next;
    return true;
}

int fx_uac_control(struct fx_audio *a,const uint8_t s[8],uint8_t *data,
                   size_t n,fx_rate_apply apply,void *context)
{
    if (!a || !s || !data || s[2] || s[4] || s[5]!=FX_CLOCK) return -1;
    unsigned len=s[6]+256u*s[7];
    if (s[0]==0x21 && s[1]==1 && s[3]==1 && len==4 && n==4) {
        uint32_t rate=0;
        for (unsigned i=0;i<4;i++) rate|=(uint32_t)data[i]<<(8*i);
        if (!apply || !valid_rate(rate)) return -1;
        if (a->locked && a->rate==rate) return 0;
        if (a->pcm.rate) return -1;
        a->locked=apply(context,rate);
        if (!a->locked) return -1;
        a->rate=rate;
        return 0;
    }
    if (s[0]!=0xa1 || !len) return -1;
    uint8_t reply[26]={0};
    unsigned count;
    if (s[3]==1 && s[1]==2) {
        reply[0]=apply ? 2 : 1;
        put32(reply+2,apply ? 48000 : a->rate);
        put32(reply+6,apply ? 48000 : a->rate);
        if (apply) {
            put32(reply+14,96000); put32(reply+18,96000);
        }
        count=apply ? 26 : 14;
    } else if (s[3]==1 && s[1]==1) {
        put32(reply,a->rate); count=4;
    } else if (s[3]==2 && s[1]==1) {
        reply[0]=a->locked; count=1;
    } else return -1;
    if (count>len) count=len;
    if (count>n) return -1;
    memcpy(data,reply,count);
    return (int)count;
}

int fx_clock_setup(struct fx_audio *a,uint32_t lo,uint32_t hi,uint8_t *data,size_t n)
{
    // Reject OUT requests before the FX3 driver can ACK the data stage.
    if ((uint8_t)lo!=0xa1) return -1;
    uint8_t setup[8];
    put32(setup,lo);
    put32(setup+4,hi);
    return fx_uac_control(a,setup,data,n,NULL,NULL);
}

bool fx_uac_feedback(const struct fx_audio *a,uint32_t frames,
                     uint32_t intervals,uint8_t out[4])
{
    if (!a || !out || !a->locked || !a->pcm.playback_mask || !intervals) return false;
    uint64_t fixed=(((uint64_t)frames<<16)+intervals/2)/intervals;
    uint32_t nominal=(a->rate/8000u)<<16;
    if (fixed<nominal-65536u || fixed>nominal+65536u) return false;
    put32(out,(uint32_t)fixed);
    return true;
}

enum fx_observation fx_uac_observe(struct fx_audio *a,uint32_t microframe,
                                   const uint8_t *gpif,size_t bytes,uint8_t out[4])
{
    if (!a || !gpif || !out || !a->locked || !a->pcm.rate ||
        bytes%FX_FRAME_BYTES || bytes>FX_MAX_PACKET) goto fault;
    unsigned frames=(unsigned)(bytes/FX_FRAME_BYTES);
    unsigned nominal=a->rate/8000;
    if (frames+1<nominal || frames>nominal+1 ||
        (a->tracking && microframe-a->last_interval!=1)) goto fault;
    for (unsigned i=0;i<frames;i++) {
        const uint8_t *p=gpif+i*FX_FRAME_BYTES;
        uint32_t id=p[0]|((uint32_t)p[4]<<8)|((uint32_t)p[8]<<16)|((uint32_t)p[12]<<24);
        if (p[20]!=0xb3 || p[16]>32 || (a->tracking && id!=a->next_frame)) goto fault;
        if (!a->tracking) {
            a->tracking=true;
            a->window_start=id;
            a->intervals=0;
        }
        a->next_frame=id+1;
        a->playback_level=p[16];
    }
    a->last_interval=microframe;
    if (++a->intervals==128) {
        uint32_t ticks=a->next_frame-a->window_start;
        a->window_start=a->next_frame;
        a->intervals=0;
        // More than two extra or missing samples in 16 ms indicates
        // an unqualified service window. Never send it as a clock rate.
        if (ticks+2<128*nominal || ticks>128*nominal+2) goto fault;
        if (a->pcm.playback_mask) {
            if (!fx_uac_feedback(a,ticks,128,out)) goto fault;
            return FX_FEEDBACK_READY;
        }
    }
    return FX_ACCUMULATING;
fault:
    fx_uac_lost_clock(a);
    return FX_DISCONTINUITY;
}
