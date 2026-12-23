// SPDX-License-Identifier: MIT
#include "worker.h"
#include "endpoints.h"
#include <assert.h>
#include <string.h>

static char trace[64],fail;
static unsigned pos;
static bool step(char code)
{
    assert(pos+1<sizeof trace);
    trace[pos++]=code;
    trace[pos]=0;
    return fail!=code;
}
bool fx_sdk_start(void) { return step('S'); }
bool fx_sdk_connect(bool on) { return step(on?'C':'D'); }
bool fx_sdk_stop(void) { return step('X'); }
bool fx_device_quiesce(void) { return step('Q'); }
static unsigned negotiated=FX_SUPER;
static uint32_t live_epoch=17;
uint32_t fx_device_configuration(unsigned *speed)
{
    if (speed) *speed=negotiated;
    return live_epoch;
}
bool fx_device_reconcile(struct fx_audio *a,uint32_t granted)
{
    assert(a->locked && granted==17);
    return step('R');
}
bool fx_device_poll(void) { return step('P'); }
bool betty_fx3_register(const struct fx_identity *id,struct fx_audio *a,bool ac,unsigned ma)
{
    assert(id->serial && a->locked && ac && !ma);
    return step('B');
}
static bool vbus;
static bool present(void) { return vbus; }
static void test_worker(void)
{
    struct fx_board b={{1,2,0x100,42},0,present};
    struct fx_runtime w={0};
    struct fx_request q;
    struct fx_lease reply={
        .grant={48000,12,0,true,true,true,true,0,false},
        .lifetime=30,.started=100
    };
    assert(fx_worker_request(&w,100,0,FX_NONE,&q));
    reply.pending=q;
    assert(!fx_worker_step(&w,&b,101,0,NULL));
    vbus=true;
    assert(!fx_worker_step(&w,&b,102,0,&reply) && !pos);
    b.id.vendor=0;
    assert(!fx_worker_step(&w,&b,103,0,NULL) && !pos);
    b.id.vendor=1;
    assert(fx_worker_request(&w,108,0,FX_NONE,&q));
    reply.pending=q;
    reply.started=108;
    assert(fx_worker_step(&w,&b,111,0,&reply) && !strcmp(trace,"SBC"));
    assert(!fx_worker_request(&w,114,17,FX_SUPER,&q));
    assert(fx_worker_request(&w,116,17,FX_SUPER,&q));
    assert(!fx_worker_request(&w,125,17,FX_SUPER,&q));
    reply.pending=q;
    reply.grant.configuration=17;
    reply.grant.stream_valid=true;
    reply.started=117;
    assert(fx_worker_step(&w,&b,126,17,&reply));
    // The bus can change between dequeue and endpoint service. Never reuse
    // a SuperSpeed grant at High Speed, or across a configuration reset.
    for (unsigned change=0;change<3;++change) {
        struct fx_runtime previous=w;
        unsigned saved=pos;
        negotiated=change==0 ? FX_HIGH : change==1 ? FX_NONE : FX_SUPER;
        live_epoch=change==0 ? 17 : change==1 ? 0 : 18;
        assert(!fx_worker_step(&previous,&b,127,17,NULL));
        assert(previous.port.state==FX_OFF && !previous.current.grant.power_valid);
        assert(!strcmp(trace+saved,"QDX"));
        pos=saved;
        trace[pos]=0;
    }
    live_epoch=17;
    // A matching HS configuration remains a valid fallback. Exercise the
    // configured lease and the refresh path with the same descriptor profile.
    struct fx_runtime high=w;
    high.current.pending.speed=FX_HIGH;
    negotiated=FX_HIGH;
    unsigned before=pos;
    assert(fx_worker_step(&high,&b,127,17,NULL));
    assert(fx_worker_request(&high,128,17,FX_HIGH,&q));
    struct fx_lease refresh=high.current;
    refresh.pending=q;
    refresh.started=128;
    assert(fx_worker_step(&high,&b,129,17,&refresh));
    assert(!strcmp(trace+before,"RPRP"));
    pos=before;
    trace[pos]=0;
    negotiated=FX_SUPER;
    assert(fx_worker_request(&w,127,17,FX_SUPER,&q));
    assert(fx_worker_step(&w,&b,146,17,NULL));
    assert(!fx_worker_step(&w,&b,147,17,NULL));
    assert(!strcmp(trace,"SBCRPRPQDX") && w.port.state==FX_OFF);
    assert(!fx_worker_step(&w,&b,148,17,&reply));
    assert(w.pending && !w.current.grant.power_valid);
    assert(!fx_worker_step(&w,&b,157,17,NULL));
    assert(!w.pending && !w.current.grant.power_valid);
    // Stall across tick rollover, retry and receive the retired reply first.
    w=(struct fx_runtime){.sequence=65534};
    assert(fx_worker_request(&w,UINT32_MAX-19,0,FX_NONE,&q));
    reply=(struct fx_lease){.pending=q,.grant={48000,12,0,true,true,true,true,0,false},
                            .lifetime=30,.started=UINT32_MAX-18};
    assert(!fx_worker_step(&w,&b,9,0,NULL) && w.pending);
    assert(!fx_worker_step(&w,&b,10,0,NULL) && !w.pending);
    assert(fx_worker_request(&w,10,0,FX_NONE,&q) && q.sequence==1);
    assert(!fx_worker_step(&w,&b,11,0,&reply) && w.pending);
    reply.pending=q;
    reply.started=11;
    assert(fx_worker_step(&w,&b,13,0,&reply));
    assert(fx_worker_request(&w,18,17,FX_SUPER,&q));
    reply.pending=q;
    reply.pending.speed=FX_HIGH;
    reply.grant.configuration=17;
    reply.started=19;
    assert(!fx_worker_step(&w,&b,20,17,&reply) && w.port.state==FX_OFF);
    assert(fx_worker_request(&w,26,0,FX_NONE,&q));
    reply.pending=q;
    reply.grant.configuration=0;
    reply.started=25;
    assert(!fx_worker_step(&w,&b,27,0,&reply) && !w.pending);
    pos=0;
}

int main(void)
{
    test_worker();
    struct fx_identity id={1,2,0x100,42};
    struct fx_attachment a={0};
    struct fx_grant g={48000,12,0,true,true,true,true,17,true};
    assert(!fx_attach(&a,NULL,&g));
    assert(!fx_attach(&a,&id,NULL));
    struct fx_grant bad=g;
    bad.provisioned=false;
    assert(!fx_attach(&a,&id,&bad) && !pos);
    const char *expected[]={"S","SBQX","SBCQDX","SBCQDQX","SBCQDDX","SBCQDXX"};
    for (unsigned i=0;i<6;i++) {
        pos=0;
        fail="SBCQDX"[i];
        assert(fx_attach(&a,&id,&g)==(i>=3));
        if (i>=3) {
            assert(!fx_detach(&a) && a.state==FX_CLEANUP);
            assert(!fx_attach(&a,&id,&g));
            fail=0;
            assert(fx_detach(&a));
        }
        assert(!strcmp(trace,expected[i]) && a.state==FX_OFF && !a.audio.locked);
    }
    pos=0;
    g.stream_valid=false;
    assert(fx_attach(&a,&id,&g));
    assert(!fx_service(&a,&g) && a.state==FX_CONNECTED && !strcmp(trace,"SBC"));
    g.stream_valid=true;
    assert(fx_service(&a,&g));
    g.stream_valid=false;
    assert(!fx_service(&a,&g) && a.state==FX_OFF && !strcmp(trace,"SBCRPQDX"));
    g.stream_valid=true;
    pos=0;
    assert(fx_attach(&a,&id,&g));
    bad=g;
    bad.configuration=16;
    assert(!fx_service(&a,&bad) && !strcmp(trace,"SBC"));
    assert(fx_service(&a,&g));
    assert(!fx_service(&a,&bad) && a.state==FX_OFF && !strcmp(trace,"SBCRPQDX"));
    for (unsigned i=0;i<7;i++) {
        pos=0;
        assert(fx_attach(&a,&id,&g));
        assert(!fx_attach(&a,&id,&g));
        fail='R';
        assert(!fx_service(&a,&g));
        fail=0;
        assert(fx_service(&a,&g));
        bad=g;
        switch(i) {
        case 0: bad.power_valid=false; break;
        case 1: bad.clock_locked=false; break;
        case 2: bad.rate=96000; break;
        case 3: bad.channels=2; break;
        case 4: bad.bus_ma=100; break;
        case 5: bad.self_powered=false; bad.bus_ma=100; break;
        case 6: bad.provisioned=false; break;
        }
        assert(!fx_service(&a,&bad) && a.state==FX_OFF);
        assert(!strcmp(trace,"SBCRRPQDX"));
    }
}
