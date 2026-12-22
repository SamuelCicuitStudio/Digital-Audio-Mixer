// SPDX-License-Identifier: MIT
#include <assert.h>
#include <stdio.h>
#include "../Policy/cooling.h"

int main(void)
{
    struct dc_monitor dc={0};
    assert(!betty_dc_matches(&dc,0,false));
    betty_dc_sample(&dc,0,true,0xef,0,0x10); // output, never trust latch
    assert(dc.state==DC_UNKNOWN);
    betty_dc_sample(&dc,100,true,0x10,0x10,0x10);
    assert(dc.state==DC_UNKNOWN);
    betty_dc_sample(&dc,200,false,0x10,0,0x10);
    assert(dc.state==DC_UNKNOWN);
    struct cooling c={0};
    struct supervisor s={0};
    struct limits l={65000,35000,5000,3000,3000,true,true,true,true,true,true,
        {35000,35000,35000,35000,35000,35000,35000,35000,35000,35000,35000,35000,35000},{0},false,54000,18000};
    struct snapshot x={.ac_good=true,.rails_good=true,.fresh=true,.host={.partner=HANDSET,.fresh=true}};
    uint32_t n=UINT32_MAX-500, pulses=UINT32_MAX-90;
    for (int i=0;i<10;i++,n+=100,pulses+=16) {
        betty_cooling_sample(&c,n,pulses,2048,true,true);
        assert(!betty_thermal_limit(&c,n) && c.duty_pct==100);
    }
    betty_cooling_sample(&c,n,pulses,2048,true,true);
    assert(c.rpm==4800 && c.inlet_dc==250 && c.duty_pct==60);
    assert(betty_thermal_limit(&c,n)==65000 && !betty_thermal_limit(&c,n+251));
    assert(!betty_supervise(&s,&l,&x,&c,&dc,n,true).fpga);
    for (unsigned i=0;i<=3;i++) {
        uint32_t t=n-300+i*100;
        betty_dc_sample(&dc,t,true,0x10,0x0f,0x1b);
        assert(betty_dc_matches(&dc,t,true)==(i==3));
    }
    assert(!betty_dc_matches(&dc,n,false) && !betty_dc_matches(&dc,n+251,true));
    assert(!betty_supervise(&s,&l,&x,&c,&dc,n,false).fpga);
    assert(betty_supervise(&s,&l,&x,&c,&dc,n,true).offer_ma==3000);
    betty_cooling_sample(&c,n,pulses,809,true,false);
    assert(c.inlet_dc==600 && c.duty_pct==100 && betty_thermal_limit(&c,n)==48750);
    assert(!betty_supervise(&s,&l,&x,&c,&dc,n,true).offer_ma);
    betty_cooling_sample(&c,n,pulses,607,true,false);
    assert(betty_thermal_limit(&c,n)==32500 && !betty_supervise(&s,&l,&x,&c,&dc,n,true).fpga);
    betty_cooling_sample(&c,n,pulses,606,true,true);
    assert(c.status==OVER_TEMP && !betty_thermal_limit(&c,n));
    betty_cooling_sample(&c,n,pulses,0,true,true);
    assert(c.status==PROBE_FAULT && c.duty_pct==100);
    betty_cooling_sample(&c,n,pulses,4095,true,true);
    assert(c.status==PROBE_FAULT);
    betty_cooling_sample(&c,n,pulses,2048,false,true);
    assert(c.status==PROBE_FAULT);
    for(int i=0;i<10;i++) betty_cooling_sample(&c,n+=100,pulses,809,true,true);
    assert(c.status==FAN_FAULT && !betty_thermal_limit(&c,n));
    for(int i=0;i<10;i++) betty_cooling_sample(&c,n+=100,pulses+=24,809,true,true);
    assert(c.status==FAN_FAULT);
    for(int i=0;i<10;i++) betty_cooling_sample(&c,n+=100,pulses+=14,1076,true,true);
    assert(betty_thermal_limit(&c,n)==65000);
    s=(struct supervisor){0};
    x=(struct snapshot){.partner=CHARGER,.power=SINK,.contract=true,.fixed_verified=true,.sink_path=true,
                        .rails_good=true,.fresh=true,.mv=20000,.ma=2999};
    assert(!betty_supervise(&s,&l,&x,&c,&dc,n,true).permit_in);
    x.ma=3000;
    assert(!betty_supervise(&s,&l,&x,&c,&dc,n,true).permit_in);
    for (unsigned i=0;i<=3;i++) {
        uint32_t t=n-300+i*100;
        betty_dc_sample(&dc,t,true,0xff,0,0x0f);
        assert(!betty_dc_matches(&dc,t,true));
        assert(betty_dc_matches(&dc,t,false)==(i==3));
    }
    x.ma=2999;
    assert(!betty_supervise(&s,&l,&x,&c,&dc,n,true).permit_in);
    l.mixer_mw=49001;
    x.ma=3000;
    assert(!betty_supervise(&s,&l,&x,&c,&dc,n,true).permit_in);
    l.mixer_mw=49000;
    assert(betty_supervise(&s,&l,&x,&c,&dc,n,true).permit_in);
    betty_cooling_sample(&c,n+=251,pulses,2048,true,true);
    assert(!betty_supervise(&s,&l,&x,&c,&dc,n,true).permit_in);
    betty_dc_sample(&dc,n,true,0xff,0,0x10);
    assert(dc.state==DC_SETTLING);
    betty_dc_sample(&dc,n+1,false,0xff,0,0x10);
    assert(dc.state==DC_UNKNOWN && !betty_dc_matches(&dc,n+1,false));
    puts("PASS U82 input, polarity, debounce, loss, bay probe, PWM, tach, rollover, stale samples, RPS derating and USB reserve");
}
