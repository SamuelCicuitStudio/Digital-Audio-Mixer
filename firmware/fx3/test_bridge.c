// SPDX-License-Identifier: MIT
#include "link.h"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <string.h>

static unsigned call,fail,owned,frame,tx_bytes;
static bool live,loaded,block_close;
static uint8_t packet[FX_FRAME_BYTES],tx[FX_MAX_PACKET];
static bool step(void) { return ++call!=fail; }
static bool load(void) { assert(!loaded); return loaded=step(); }
static bool create(enum fx_path p,unsigned size,unsigned count)
{
    assert(loaded && size==(p==FX_RX?48:624) && count==(p==FX_RX?32:4));
    if (!step()) return false;
    owned|=1u<<p;
    return true;
}
static bool arm(enum fx_path p) { assert(owned==3 && p<=FX_TX); return step(); }
static bool start(void) { assert(!live && owned==3); return live=step(); }
static bool buffer(enum fx_path p,uint8_t **data,unsigned *size)
{
    assert(live && owned==3);
    if (!step()) return false;
    if (p==FX_RX) {
        for (int i=0;i<4;i++) packet[4*i]=frame>>(8*i);
        packet[20]=0xb3;
        packet[1]=frame+1;
        packet[24]=frame+17;
        packet[36]=frame+31;
        *data=packet;
        *size=sizeof packet;
    } else {
        *data=tx;
        *size=sizeof tx;
    }
    return true;
}
static bool finish(enum fx_path p,unsigned bytes)
{
    assert(live && bytes && bytes%48==0);
    if (!step()) return false;
    if (p==FX_RX) ++frame;
    else tx_bytes=bytes;
    return true;
}
static void halt(void) { live=false; }
static bool close_channel(enum fx_path p)
{
    assert(!live && (owned&(1u<<p)));
    if (block_close && p==FX_TX) return false;
    owned&=~(1u<<p);
    return true;
}
static bool unload(void) { assert(loaded && !live && !owned); loaded=false; return true; }
static const struct fx_dma dma={load,create,arm,start,buffer,finish,halt,close_channel,unload};

static unsigned endpoints,max_packet[3],out_bytes,in_count,feedback_count,feedback_rate;
static unsigned usb_calls,usb_fail;
static bool usb_busy;
static bool enable(enum fx_endpoint ep,unsigned max)
{
    assert(!live && !(endpoints&(1u<<ep)));
    endpoints|=1u<<ep;
    max_packet[ep]=max;
    return ++usb_calls!=usb_fail;
}
static bool disable(enum fx_endpoint ep)
{
    assert(!live && endpoints&(1u<<ep));
    if (ep==FX_OUT && usb_busy) return false;
    endpoints&=~(1u<<ep);
    return true;
}
static bool receive(uint8_t *data,unsigned capacity,unsigned *size)
{
    assert(live && (endpoints&1) && out_bytes<=capacity);
    memset(data,0x47,out_bytes);
    *size=out_bytes;
    return ++usb_calls!=usb_fail;
}
static bool send_packet(enum fx_endpoint ep,const uint8_t *data,unsigned bytes)
{
    assert(live && (endpoints&(1u<<ep)) && bytes<=max_packet[ep]);
    if (ep==FX_FB) {
        assert(bytes==4 && data[2]==feedback_rate/8000);
        ++feedback_count;
    } else {
        assert(ep==FX_IN && bytes==out_bytes && data[0]==0);
        ++in_count;
    }
    return ++usb_calls!=usb_fail;
}
static const struct fx_usb_io usb_io={enable,disable,receive,send_packet};

static void test_boundaries(void)
{
    struct fx_link l={0};
    struct fx_audio a;
    for (unsigned fault=0;fault<5;fault++) {
        frame=in_count=feedback_count=0;
        feedback_rate=48000;
        out_bytes=48;
        struct fx_boundary c={0};
        assert(fx_uac_init(&a,2,48000,true));
        assert(fx_uac_alt(&a,FX_CAPTURE_IF,1) && fx_uac_alt(&a,FX_PLAY_IF,1));
        assert(fx_link_start(&l,&a,&dma,&usb_io));
        if (fault==4) {
            assert(!fx_link_boundary(&l,&c,1,8*48));
        } else {
            // Drop only the leading partial interval.
            assert(fx_link_boundary(&l,&c,1,3*48));
            assert(frame==3 && !in_count && !feedback_count);
            assert(fx_link_boundary(&l,&c,2,9*48));
            assert(frame==9 && in_count==1 && feedback_count==1);
            // Both counter wraps must preserve frame continuity.
            c.interval=UINT32_MAX;
            a.last_interval=UINT32_MAX;
            c.bytes=UINT32_MAX-95u;
            assert(fx_link_boundary(&l,&c,0,192));
            assert(frame==15 && in_count==2);
            uint32_t bytes[]={480,481,192,192+48*8};
            assert(!fx_link_boundary(&l,&c,fault?1:2,bytes[fault]));
        }
        assert(!live && !owned && !a.locked && !endpoints);
    }
}

static void test_events(void)
{
    struct fx_session s={0};
    struct fx_audio a;
    frame=0;
    feedback_rate=48000;
    out_bytes=48;
    assert(fx_uac_init(&a,2,48000,true));
    uint32_t event=fx_select(0,FX_INTERFACE,0x0101);
#define SYNC(grant) fx_reconcile(&s,&a,event,grant,&dma,&usb_io)
    assert(!SYNC(true) && !live);
    event=fx_select(event,FX_CONFIGURE,1);
    assert(!SYNC(true) && !live);
    event=fx_select(event,FX_INTERFACE,0x0101);
    assert(!SYNC(false) && !live);
    assert(SYNC(true) && endpoints==5);
    assert(fx_link_period(&s.link,0,6));
    unsigned calls=usb_calls;
    assert(SYNC(true) && usb_calls==calls);
    event=fx_select(event,FX_INTERFACE,0x0201);
    assert(SYNC(true) && endpoints==7);
    event=fx_select(event,FX_SUSPEND,0);
    assert(!SYNC(true) && !live && !endpoints);
    event=fx_select(event,FX_RESUME,0);
    assert(SYNC(true) && endpoints==7);
    event=fx_select(event,FX_INTERFACE,0x0100);
    assert(SYNC(true) && endpoints==2);
    event=fx_select(event,FX_INTERFACE,0x0200);
    assert(!SYNC(true) && !live && a.locked);
    assert(!SYNC(false) && !a.locked);
    assert(!SYNC(true) && a.locked);
    event=fx_select(event,FX_INTERFACE,0x0201);
    usb_fail=usb_calls+1;
    assert(!SYNC(true) && s.fault && !live);
    usb_fail=0;
    assert(!SYNC(true) && s.fault && !live);
    event=fx_select(event,FX_INTERFACE,0x0201);
    assert(SYNC(true) && !s.fault && endpoints==2);
    calls=usb_calls;
    // A reset followed by the same configuration between worker polls
    // must discard every previous buffer and rearm the channels.
    event=fx_select(event,FX_RESET,0);
    event=fx_select(event,FX_CONFIGURE,1);
    event=fx_select(event,FX_INTERFACE,0x0201);
    assert(SYNC(true) && usb_calls>calls);
    event=fx_select(event,FX_INTERFACE,0x0102);
    assert(!SYNC(true) && !live && !endpoints);
    event=fx_select(event,FX_CONFIGURE,1);
    event=fx_select(event,FX_INTERFACE,0x0101);
    assert(SYNC(true));
    for (unsigned i=0;i<4;i++) {
        struct fx_audio replacement=a;
        struct fx_audio *context=i==0 ? NULL : i==1 ? &replacement : &a;
        assert(!fx_reconcile(&s,context,event,true,i==2 ? NULL : &dma,i==3 ? NULL : &usb_io));
        assert(s.fault && !live && !endpoints && !owned && !a.locked);
        if (context) assert(!context->locked);
        assert(!SYNC(true) && !live);
        event=fx_select(event,FX_INTERFACE,0x0101);
        assert(SYNC(true) && !s.fault && live);
    }
    event=fx_select(event,FX_RESET,0);
    assert(!SYNC(true) && !live && !endpoints && !owned);
#undef SYNC
}

static void test_endpoints(void)
{
    struct fx_link link={0};
    struct fx_audio a;
    // Fail each endpoint setup and both packet directions, including feedback.
    feedback_rate=48000;
    for (usb_fail=1;usb_fail<=6;usb_fail++) {
        usb_calls=frame=0;
        out_bytes=48;
        assert(fx_uac_init(&a,2,48000,true));
        assert(fx_uac_alt(&a,FX_CAPTURE_IF,1) && fx_uac_alt(&a,FX_PLAY_IF,1));
        if (fx_link_start(&link,&a,&dma,&usb_io)) {
            assert(usb_fail>3);
            assert(!fx_link_period(&link,0,6));
        }
        assert(usb_fail==usb_calls && !live && !owned && !endpoints && !a.locked);
    }
    usb_fail=0;
    for (unsigned hz=48000;hz<=96000;hz*=2)
    for (unsigned width=2;width<=12;width+=10)
    for (unsigned mode=1;mode<=3;mode++) {
        frame=in_count=feedback_count=0;
        feedback_rate=hz;
        out_bytes=hz/8000*width*4;
        assert(fx_uac_init(&a,width,hz,true));
        assert(fx_uac_alt(&a,FX_CAPTURE_IF,mode&1) && fx_uac_alt(&a,FX_PLAY_IF,mode>>1));
        assert(fx_link_start(&link,&a,&dma,&usb_io));
        assert(endpoints==(mode==1?2u:mode==2?5u:7u));
        if (mode&1) assert(max_packet[FX_IN]==52*width);
        if (mode&2) assert(max_packet[FX_OUT]==52*width && max_packet[FX_FB]==4);
        for (unsigned i=0;i<128;i++) assert(fx_link_period(&link,i,hz/8000));
        assert(in_count==((mode&1)?128:0) && feedback_count==((mode&2)?16:0));
        if (mode==2) {
            out_bytes=0;
            assert(fx_link_period(&link,128,hz/8000) && link.bridge.period.underruns==1);
            assert(!tx[1]);
        }
        usb_busy=true;
        assert(fx_link_stop(&link)==(mode==1));
        assert(!live && !owned && !a.locked);
        usb_busy=false;
        assert(fx_link_stop(&link) && !endpoints);
    }
}

int main(void)
{
    struct fx_bridge b={0};
    struct fx_audio a;
    struct fx_result result;
    uint8_t in[FX_MAX_PACKET],out[FX_MAX_PACKET];
    memset(out,0x71,sizeof out);
    // Each setup call, then all twelve frame acquisitions and discards,
    // then TX acquisition and commit. No partial packet may escape.
    for (fail=1;fail<=32;fail++) {
        frame=call=tx_bytes=0;
        assert(fx_uac_init(&a,12,96000,true));
        assert(fx_uac_alt(&a,FX_CAPTURE_IF,1) && fx_uac_alt(&a,FX_PLAY_IF,1));
        if (fx_bridge_open(&b,&a,&dma)) {
            assert(fail>6);
            assert(!fx_bridge_run(&b,0,12,out,576,in,sizeof in,&result));
            assert(!result.capture_bytes && !result.send_feedback);
        }
        assert(call==fail && !owned && !live && !loaded && !b.dma && !a.locked && !tx_bytes);
    }
    fail=0;
    test_endpoints();
    test_boundaries();
    test_events();
    assert(fx_uac_init(&a,2,48000,true));
    assert(fx_uac_alt(&a,FX_CAPTURE_IF,1));
    assert(fx_bridge_open(&b,&a,&dma));
    assert(fx_uac_alt(&a,FX_PLAY_IF,1));
    assert(!fx_bridge_run(&b,0,6,NULL,0,in,sizeof in,&result));
    assert(!owned && !loaded && !live && !a.locked);
    for (unsigned hz=48000;hz<=96000;hz*=2)
    for (unsigned width=2;width<=12;width+=10)
    for (unsigned mode=1;mode<=3;mode++) {
        unsigned n=hz/8000;
        frame=tx_bytes=0;
        assert(fx_uac_init(&a,width,hz,true));
        assert(fx_uac_alt(&a,FX_CAPTURE_IF,mode&1) && fx_uac_alt(&a,FX_PLAY_IF,mode>>1));
        assert(fx_bridge_open(&b,&a,&dma) && !fx_bridge_open(&b,&a,&dma));
        for (unsigned i=0;i<256;i++) {
            unsigned frames=n+(i%2?1:-1);
            unsigned bytes=frames*width*4;
            unsigned before=frame;
            bool play=mode&2;
            assert(fx_bridge_run(&b,i,frames,out,play && i ? bytes:0,in,sizeof in,&result));
            assert(frame==before+frames && tx_bytes==(play?frames*48:0));
            assert(result.inserted_silence==(play && !i));
            assert(result.send_feedback==(play && i%8==0));
            assert(result.capture_bytes==((mode&1)?bytes:0));
            if (mode&1) {
                assert(!in[0] && in[1]==(uint8_t)(before+(width==2?17:1)));
                assert(!in[4] && in[5]==(width==2?(uint8_t)(before+31):0));
            }
            if (play) assert(!tx[0] && tx[1]==(i?0x71:0));
        }
        block_close=true;
        assert(!fx_bridge_close(&b) && !live && owned==2 && !b.active);
        assert(!fx_bridge_open(&b,&a,&dma));
        block_close=false;
        assert(fx_bridge_close(&b) && !loaded && !owned && !a.locked);
        assert(fx_bridge_close(&b));
    }
}
