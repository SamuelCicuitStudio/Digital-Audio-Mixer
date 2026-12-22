// SPDX-License-Identifier: MIT
#include <assert.h>
#include "../Services/fx_supervisor_service.h"
#include "../../fx3/supervisor.h"

int main(void)
{
    uint8_t tx[FX_QUERY],rx[FX_REPLY];
    struct fx_lease lease={0};
    struct fx_grant g;
    const uint32_t start=UINT32_MAX-8;
    const uint32_t word=BETTY_POLICY_KEY|MIX|LOCAL_AC|UAC_DEVICE;
    struct fx_request q={0x81726354,65535,FX_SUPER};
    struct fx_usb_observation last={.request=q,.received_ms=start};
    struct snapshot inputs={.host={.enumerated=true,.high_speed=true}};
    assert(fx_observe_computer(&inputs,&last,start+29).configuration==q.configuration);
    assert(inputs.enumerated && inputs.high_speed && !inputs.fresh && !inputs.ac_good);
    assert(inputs.partner==EMPTY && !inputs.sink_path && !inputs.contract);
    assert(!fx_observe_computer(&inputs,&last,start+30).sequence);
    assert(!inputs.enumerated && !inputs.high_speed && inputs.host.enumerated && inputs.host.high_speed);
    last.request.speed=FX_HIGH;
    assert(fx_observe_computer(&inputs,&last,start).speed==FX_HIGH && inputs.high_speed);
    last.request.configuration=0;
    assert(!fx_observe_computer(&inputs,&last,start).sequence && !inputs.enumerated);
    last.request.speed=FX_NONE;
    assert(fx_observe_computer(&inputs,&last,start).sequence && !inputs.high_speed);
    last.request=q;
    struct fx_decision d={
        .plan={.mode=COMPUTER_AUDIO,.computer_attach=true,.fpga=word},
        .fpga={.run=135,.power_lease=word},.observed=fx_observe_computer(&inputs,&last,start),
        .sampled_ms=start-4,.qualified=true,.channels=12,.ac=true
    };
    assert(fx_crc((const uint8_t *)"123456789",9)==0xf4);
    assert(fx_begin(&lease,q,start,tx));
    assert(fx_answer(&d,start,tx,sizeof tx,rx));
    assert(fx_accept(&lease,rx,sizeof rx,start+2,true,0));
    assert(fx_current(&lease,start+25,q.configuration,&g));
    assert(g.stream_valid && g.self_powered && g.channels==12 && g.rate==96000);
    assert(!fx_current(&lease,start+26,q.configuration,&g) && !g.stream_valid);
    for (unsigned i=0;i<8*FX_REPLY;i++) {
        assert(fx_begin(&lease,q,start,tx));
        rx[i/8]^=1u<<(i%8);
        assert(!fx_accept(&lease,rx,sizeof rx,start,true,0));
        rx[i/8]^=1u<<(i%8);
        assert(!fx_accept(&lease,rx,sizeof rx,start,true,0));
    }
    for (unsigned i=0;i<FX_REPLY;i++) {
        assert(fx_begin(&lease,q,start,tx));
        assert(!fx_accept(&lease,rx,i,start,true,0));
    }
    for (unsigned i=0;i<FX_QUERY;i++)
        assert(!fx_answer(&d,start,tx,i,rx));
    q.sequence=1;
    assert(fx_begin(&lease,q,start,tx));
    assert(!fx_accept(&lease,rx,sizeof rx,start,true,0));
    assert(fx_answer(&d,start+26,tx,sizeof tx,rx) && !rx[7]);
    d.fpga.power_lease^=UAC_DEVICE;
    assert(fx_answer(&d,start,tx,sizeof tx,rx) && !rx[7]);
    d.fpga.power_lease=word;
    d.fpga.run=3;
    assert(fx_answer(&d,start,tx,sizeof tx,rx) && !rx[7]);
    d.fpga.run=7;
    d.observed.configuration++;
    assert(fx_answer(&d,start,tx,sizeof tx,rx) && !(rx[7]&FX_STREAM));
    q=(struct fx_request){0,2,FX_NONE};
    d.plan.mode=LOCAL;
    d.ac=false;
    d.fpga.power_lease=d.plan.fpga=BETTY_POLICY_KEY|MIX|IMPORT;
    d.channels=2;
    assert(fx_begin(&lease,q,start,tx));
    assert(fx_answer(&d,start,tx,sizeof tx,rx));
    assert(fx_accept(&lease,rx,sizeof rx,start,true,100));
    assert(fx_current(&lease,start+1,1,&g) && !g.stream_valid && g.rate==48000);
    assert(g.channels==2 && !g.self_powered);
    return 0;
}
