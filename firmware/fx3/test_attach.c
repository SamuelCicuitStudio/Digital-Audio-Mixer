// SPDX-License-Identifier: MIT
#include "attach.h"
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
uint32_t fx_device_configuration(void) { return 17; }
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
int main(void)
{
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
