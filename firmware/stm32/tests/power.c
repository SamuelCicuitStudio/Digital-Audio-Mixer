// SPDX-License-Identifier: MIT
#include <assert.h>
#include <stdio.h>
#include "../Policy/power_policy.h"

// Illustrative qualification fixture only. No production limits are set.
static const struct limits demo = {65000,35000,5000,3000,3000,true,true,true,true,true,true,
    {35000,35000,35000,35000,35000,35000,35000,35000,35000,35000,35000,35000,35000},{35000,35000,35000,35000,35500},true,54000,18000};
static struct snapshot inputs(enum partner peer, bool ac) {
    struct host_snapshot host={0};
    if (peer>=HANDSET) {
        host=(struct host_snapshot){.partner=peer,.fresh=true,.enumerated=true,
            .high_speed=true,.source_path=ac,.power=ac ? SOURCE : DETACHED,
            .data=DFP,.mv=5000,.ma=3000};
        peer=EMPTY;
    }
    return (struct snapshot){
        .host=host,
        .partner=peer, .fresh=true, .ac_good=ac, .rails_good=true,
        .enumerated=true, .high_speed=true, .contract=true, .fixed_verified=true, .ma=3000,
        .mv=(peer==COMPUTER || peer==CHARGER) ? 20000 : 5000,
        .sink_path=!ac && (peer==COMPUTER || peer==CHARGER),
        .power=peer==EMPTY ? DETACHED : SINK,
        .data=peer==COMPUTER ? UFP : NO_DATA
    };
}
static void check(struct snapshot x, enum outcome mode, unsigned flags) {
    struct supervisor s={0};
    struct plan p=betty_step(&s,&demo,&x,0);
    assert((flags&EXPORT ? p.host_mode : p.mode)==mode);
    assert(p.fpga==(flags?(BETTY_POLICY_KEY|flags):0));
    assert(p.permit_out==!!(flags&EXPORT));
    assert(p.permit_in==!!(flags&IMPORT));
    printf("%08x %d %d %d\n",p.fpga,!!(flags&MIX),!!(flags&RACK),!!(flags&(UAC_DEVICE|UAC_HOST)));
}
static void watchdog_cases(void) {
    struct betty_watchdog wd={0};
    struct plan p={.fpga=0xb7d00025u};
    assert(!betty_watchdog_level(&wd,&p,p.fpga,0,0,3,true));
    assert(!wd.active && !wd.tripped);
    assert(betty_watchdog_level(&wd,&p,p.fpga,0,UINT32_MAX-2,UINT32_MAX,true));
    assert(betty_watchdog_level(&wd,&p,p.fpga,0,98,98,true));
    assert(!betty_watchdog_level(&wd,&p,p.fpga,0,99,99,true));
    assert(betty_watchdog_level(&wd,&p,p.fpga,0,349,349,true));
    assert(betty_watchdog_level(&wd,&p,p.fpga,0,600,600,true) && wd.tripped);
    wd=(struct betty_watchdog){0};
    assert(betty_watchdog_level(&wd,&p,p.fpga,0,0,0,true));
    assert(betty_watchdog_level(&wd,&p,p.fpga,0,100,100,false) && wd.tripped);
    assert(betty_watchdog_level(&wd,&p,p.fpga,0,200,200,true));
}
int main(void) {
    watchdog_cases();
    // Synthetic qualification fixture. Count 0 covers twelve loaded AUX
    // outputs. Count 12 covers twelve P48 microphones and no FLEX outputs.
    for (unsigned count=0;count<=12;++count) {
        struct limits l=demo;
        struct supervisor state={0};
        struct snapshot pd=inputs(CHARGER,false);
        l.patch_mw[count]=0;
        assert(betty_step(&state,&l,&pd,0).mode==NO_BUDGET);
        l.patch_mw[count]=49000;
        assert(betty_step(&state,&l,&pd,0).permit_in);
        l.patch_mw[count]=49001;
        struct plan over=betty_step(&state,&l,&pd,0);
        assert(!over.permit_in && !over.fpga);
        l.patch_mw[count]=UINT32_MAX;
        assert(!betty_step(&state,&l,&pd,0).permit_in);
    }
    const uint32_t pd15=300u<<10|300u, pd20=400u<<10|500u;
    const uint32_t req=3u<<28|300u<<10|300u;
    assert(betty_fixed_contract(pd15,req,3,15000));
    assert(betty_fixed_contract(pd20,req,3,20000));
    assert(!betty_fixed_contract(pd20,req,3,15000));
    assert(!betty_fixed_contract(pd20,req,2,20000));
    assert(!betty_fixed_contract(pd20,req|(1u<<26),3,20000));
    assert(!betty_fixed_contract(pd20|0xc0000000u,req,3,20000));
    assert(!betty_fixed_contract(pd15-1,req,3,15000));
    assert(!betty_fixed_contract(pd20,req-75,3,20000));
    // TI SLVUCR8B table 5-4. Two fixed 45 W offers can both have a clear
    // mismatch flag. Only position 3 in this particular offer is eligible.
    const uint32_t offer45[] = {100u<<10|300u, 180u<<10|300u,
                                300u<<10|300u, 400u<<10|225u};
    const uint32_t rdo45[] = {3u<<28|300u<<10|300u, 4u<<28|225u<<10|225u};
    for (unsigned i=0; i<2; ++i) {
        const unsigned pos=rdo45[i]>>28;
        const uint32_t pdo=offer45[pos-1];
        const unsigned mv=((pdo>>10)&1023u)*50u;
        const unsigned ma=((rdo45[i]>>10)&1023u)*10u;
        assert(mv*ma==45000000u && !(rdo45[i]&(1u<<26)));
        struct snapshot input=inputs(CHARGER,false);
        struct supervisor fresh={0};
        input.mv=mv;
        input.ma=ma;
        input.fixed_verified=betty_fixed_contract(pdo,rdo45[i],pos,mv);
        assert(input.fixed_verified==(pos==3));
        struct plan pending=betty_step(&fresh,&demo,&input,0);
        assert(!pending.permit_in && !pending.fpga);
        input.confirm_limited=true;
        struct plan confirmed=betty_step(&fresh,&demo,&input,0);
        assert(confirmed.permit_in==(pos==3) && confirmed.limited==(pos==3));
        assert(!confirmed.permit_out && confirmed.want_data==NO_DATA);
        assert(confirmed.fpga==(pos==3 ? BETTY_LIMITED_KEY : 0u));
    }
    // Standard output is the word stream consumed by the Verilog test.
    fputs("PASS 45 W fixed contracts: 15 V 3 A confirmation, 20 V 2.25 A denied\n", stderr);
    struct snapshot low=inputs(COMPUTER,false);
    struct supervisor gate={0};
    low.mv=15000; low.p48=5; low.aux=10;
    assert(!betty_step(&gate,&demo,&low,0).fpga);
    low.confirm_limited=true;
    struct plan grant=betty_step(&gate,&demo,&low,0);
    assert(grant.limited && grant.permit_in && !grant.permit_out && grant.fpga==0xb900a005u);
    assert(betty_step(&gate,&demo,&low,0).fpga==grant.fpga);
    assert(betty_grant_matches(&grant,0xb7d00025u,0xb900a005u));
    struct betty_watchdog limited_wd={0};
    assert(betty_watchdog_level(&limited_wd,&grant,0xb7d00025u,grant.fpga,0,0,true));
    assert(betty_watchdog_level(&limited_wd,&grant,0xb7d00025u,0,100,100,true));
    assert(limited_wd.tripped);
    assert(!betty_grant_matches(&grant,0xb7d00025u,0));
    assert(!betty_grant_matches(&grant,0xb7d00005u,grant.fpga));
    assert(!betty_grant_matches(&grant,0xb7d00025u,0xb900a004u));
    low.aux|=16;
    assert(!betty_step(&gate,&demo,&low,0).fpga);
    low.aux=10;
    assert(!betty_step(&gate,&demo,&low,0).fpga); // held button
    low.confirm_limited=false;
    assert(!betty_step(&gate,&demo,&low,0).fpga);
    low.confirm_limited=true;
    assert(betty_step(&gate,&demo,&low,0).fpga);
    low.rails_good=false;
    assert(!betty_step(&gate,&demo,&low,0).permit_in);
    low.rails_good=true;
    assert(!betty_step(&gate,&demo,&low,0).fpga);
    low.mv=20000;
    assert(betty_step(&gate,&demo,&low,0).fpga);
    low.mv=15000;
    assert(!betty_step(&gate,&demo,&low,0).fpga);
    for(unsigned i=0;i<4096;i++) {
        gate=(struct supervisor){0};
        low.p48=i&0x555; low.aux=i&0xaaa;
        unsigned n=0;
        for(unsigned k=i;k;k>>=1) n+=k&1;
        grant=betty_step(&gate,&demo,&low,0);
        assert(grant.limited==(n<=4) && grant.permit_in==(n<=4));
    }
    low=inputs(CHARGER,false); low.mv=15000; low.confirm_limited=true;
    for(unsigned i=0;i<5;i++) {
        struct limits m=demo;
        gate=(struct supervisor){0};
        m.limited_mw[i]=35501;
        assert(!betty_step(&gate,&m,&low,0).permit_in);
        m.limited_mw[i]=0;
        assert(!betty_step(&gate,&m,&low,0).permit_in);
    }
    gate=(struct supervisor){0};
    low.ma=2999; assert(!betty_step(&gate,&demo,&low,0).permit_in);
    low.mv=20000; low.ma=2250; assert(!betty_step(&gate,&demo,&low,0).permit_in);
    low.ma=3000; low.fixed_verified=false; assert(!betty_step(&gate,&demo,&low,0).permit_in);
    low.fixed_verified=true; low.p48=1; low.aux=1;
    assert(!betty_step(&gate,&demo,&low,0).permit_in);
    struct limits derated=demo;
    derated.sink_bus_mw=39999;
    low=inputs(CHARGER,false);
    assert(!betty_step(&gate,&derated,&low,0).permit_in);
    const unsigned ac=MIX|LOCAL_AC;
    {
        struct limits limits=demo;
        struct snapshot boot=inputs(COMPUTER,true);
        struct supervisor start={0};
        boot.host.probe_requested=true;
        limits.host_bus_mw=0;
        assert(!betty_step(&start,&limits,&boot,0).host_supply);
        limits.host_bus_mw=21000;
        limits.ac_mw=60999;
        assert(!betty_step(&start,&limits,&boot,0).host_supply);
        limits.ac_mw=61000;
        assert(!betty_step(&start,&limits,&boot,0).host_supply);
        boot.host.probe_requested=false;
        uint32_t t=UINT32_MAX-300u;
        assert(!betty_step(&start,&limits,&boot,t-1).host_supply);
        boot.host.probe_requested=true;
        struct plan probe=betty_step(&start,&limits,&boot,t);
        assert(probe.host_supply && !probe.permit_out && !probe.offer_ma);
        assert(probe.fpga==(BETTY_POLICY_KEY|ac|UAC_DEVICE));
        assert(betty_step(&start,&limits,&boot,t+BETTY_HOST_BOOT_MS-1).host_supply);
        assert(!betty_step(&start,&limits,&boot,t+BETTY_HOST_BOOT_MS).host_supply);
        assert(!betty_step(&start,&limits,&boot,t+2*BETTY_HOST_BOOT_MS).host_supply);
        boot.host.probe_requested=false;
        assert(!betty_step(&start,&limits,&boot,2000).host_supply);
        boot.host.probe_requested=true;
        assert(betty_step(&start,&limits,&boot,2001).host_supply);
        boot.host.fresh=true;
        assert(betty_step(&start,&limits,&boot,2002).host_supply);
        boot.host.fresh=false;
        assert(!betty_step(&start,&limits,&boot,2003).host_supply);
        boot.host.fresh=true;
        assert(betty_step(&start,&limits,&boot,2004).host_supply);
        boot.host.fault=true;
        assert(!betty_step(&start,&limits,&boot,2005).host_supply);
        boot=inputs(COMPUTER,false);
        boot.host.probe_requested=true;
        start=(struct supervisor){0};
        assert(!betty_step(&start,&limits,&boot,0).host_supply);
    }
    check(inputs(EMPTY,true),LOCAL,ac);
    for (unsigned ac_mode=0;ac_mode<2;ac_mode++) {
        struct supervisor owner={0};
        struct snapshot pc=inputs(COMPUTER,ac_mode!=0);
        pc.enumerated=pc.high_speed=false;
        struct plan step=betty_step(&owner,&demo,&pc,0);
        assert(step.computer_attach && step.mode==LOCAL && !(step.fpga&UAC_DEVICE));
        pc.enumerated=true;
        step=betty_step(&owner,&demo,&pc,1);
        assert(step.computer_attach && !(step.fpga&UAC_DEVICE));
        pc.high_speed=true;
        step=betty_step(&owner,&demo,&pc,2);
        assert(step.computer_attach && step.mode==COMPUTER_AUDIO && (step.fpga&UAC_DEVICE));
        pc.charge_only=true;
        step=betty_step(&owner,&demo,&pc,3);
        assert(!step.computer_attach && !(step.fpga&UAC_DEVICE));
        pc.charge_only=false;
        pc.fresh=false;
        assert(!betty_step(&owner,&demo,&pc,4).computer_attach);
    }
    check(inputs(COMPUTER,false),COMPUTER_AUDIO,MIX|IMPORT|UAC_DEVICE);
    check(inputs(CHARGER,false),LOCAL,MIX|IMPORT);
    check(inputs(COMPUTER,true),COMPUTER_AUDIO,ac|UAC_DEVICE);
    check(inputs(HANDSET,true),CHARGE,ac|EXPORT|POWER_ONLY);
    check(inputs(DRIVE,true),STORAGE,ac|EXPORT|MSC_HOST);
    check(inputs(MIDI,true),MIDI_INPUT,ac|EXPORT|MIDI_HOST);
    check(inputs(AUDIO_BOX,true),HOST_AUDIO,ac|EXPORT|UAC_HOST);
    struct snapshot x=inputs(HANDSET,true);
    x.host.data=UFP; check(x,TRIP,0);
    x=inputs(DRIVE,true); x.host.charge_only=true; check(x,CHARGE,ac|EXPORT|POWER_ONLY);
    for (int peer=HANDSET;peer<=AUDIO_BOX;peer++) {
        struct supervisor live={0};
        x=inputs(COMPUTER,true);
        x.host=inputs(peer,true).host;
        struct plan both=betty_step(&live,&demo,&x,0);
        assert(both.mode==COMPUTER_AUDIO && both.want_data==UFP && both.want_power==SINK);
        assert(both.permit_out && both.host_power==SOURCE && both.offer_ma==3000);
        assert(both.host_data==(peer==HANDSET ? NO_DATA : DFP));
        unsigned service=peer==HANDSET ? POWER_ONLY : peer==DRIVE ? MSC_HOST :
                         peer==MIDI ? MIDI_HOST : UAC_HOST;
        check(x,both.host_mode,ac|UAC_DEVICE|EXPORT|service);
        x.host=(struct host_snapshot){0};
        struct plan removed=betty_step(&live,&demo,&x,0);
        assert(removed.fpga==(BETTY_POLICY_KEY|ac|UAC_DEVICE) && !removed.permit_out);
        x.host=inputs(peer,false).host;
        struct limits low_ac=demo;
        low_ac.ac_mw=57999;
        assert(!betty_step(&live,&low_ac,&x,0).permit_out);
        low_ac.ac_mw=58000;
        assert(betty_step(&live,&low_ac,&x,0).permit_out);
        x=inputs(COMPUTER,false);
        x.host=inputs(peer,false).host;
        struct supervisor pd={0};
        struct plan bus=betty_step(&pd,&demo,&x,0);
        assert(bus.permit_in && !bus.permit_out && bus.mode==COMPUTER_AUDIO);
    }
    x=inputs(COMPUTER,true); x.rack=true;
    check(x,LOCAL,ac|RACK);
    x.rack_owner=true; check(x,COMPUTER_AUDIO,ac|RACK|UAC_DEVICE);
    x=inputs(CHARGER,false); x.rack=true; check(x,NEED_AC,0);
    x.rack=false; x.mv=5000; check(x,NEGOTIATE,0);
    x.mv=20000; x.ma=1500; check(x,NEGOTIATE,0);
    x.ma=3000; x.fresh=false; check(x,TRIP,0);
    x=inputs(HANDSET,true); x.sink_path=true; check(x,TRIP,0);
    x=inputs(DRIVE,true); x.host.ma=3100; check(x,TRIP,0);
    struct supervisor s={0};
    x=inputs(HANDSET,true); assert(betty_step(&s,&demo,&x,0).permit_out);
    x=inputs(COMPUTER,false); assert(betty_step(&s,&demo,&x,0).mode==HOLD);
    assert(!betty_step(&s,&demo,&x,0).fpga);
    x=inputs(EMPTY,false); assert(!betty_step(&s,&demo,&x,0).fpga);
    x=inputs(CHARGER,false); assert(betty_step(&s,&demo,&x,0).permit_in);
    x.fault=true; assert(betty_step(&s,&demo,&x,0).mode==TRIP);
    x.fault=false; assert(!betty_step(&s,&demo,&x,0).permit_in);
    for(int peer=EMPTY;peer<=AUDIO_BOX;peer++) for(int i=0;i<4096;i++) {
        x=inputs(peer,i&1); x.rack=i&2; x.charge_only=i&4; x.sink_path=i&8; x.source_path=i&16;
        x.rails_good=i&32; x.fresh=i&64; x.contract=i&128; x.enumerated=i&256;
        x.rack_owner=i&512; x.high_speed=i&1024; x.fault=i&2048;
        s=(struct supervisor){0};
        struct plan p=betty_step(&s,&demo,&x,0);
        assert(!(p.permit_out && p.permit_in));
        assert(!p.permit_out || (x.ac_good && x.fresh && !x.fault && !x.sink_path && p.offer_ma==3000));
        assert(!p.permit_in || (!x.ac_good && x.contract && !x.rack && x.fresh && !x.fault));
        assert(!p.fpga || (x.rails_good && x.fresh && !x.fault));
        assert(!(p.fpga&RACK) || (x.ac_good && !p.permit_in));
        assert(!(p.fpga&UAC_DEVICE) || (!x.charge_only && x.high_speed && x.enumerated));
        assert(!(p.fpga&UAC_HOST) || (x.host.high_speed && x.host.enumerated && x.host.data==DFP));
        struct limits disabled={0}; s=(struct supervisor){0};
        p=betty_step(&s,&disabled,&x,0);
        assert(!p.fpga && !p.permit_out && !p.permit_in);
    }
    return 0;
}
