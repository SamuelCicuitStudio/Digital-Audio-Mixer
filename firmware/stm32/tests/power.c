// SPDX-License-Identifier: MIT
#include <assert.h>
#include <stdio.h>
#include "../Policy/power_policy.h"

// Illustrative qualification fixture only. No production limits are set.
static const struct limits demo = {65000,35000,5000,3000,3000,true,true,true,true,true,true,
    {35000,35000,35000,35000,35000,35000,35000,35000,35000,35000,35000,35000,35000},{35000,35000,35000,35000,35500},true,54000};
static struct snapshot inputs(enum partner peer, bool ac) {
    return (struct snapshot){
        .partner=peer, .fresh=true, .ac_good=ac, .rails_good=true,
        .enumerated=true, .high_speed=true, .contract=true, .fixed_verified=true, .ma=3000,
        .mv=(peer==COMPUTER || peer==CHARGER) ? 20000 : 5000,
        .sink_path=!ac && (peer==COMPUTER || peer==CHARGER),
        .source_path=ac && peer>=HANDSET,
        .power=peer==EMPTY ? DETACHED : peer>=HANDSET ? SOURCE : SINK,
        .data=peer==COMPUTER || peer==HANDSET ? UFP : peer>=DRIVE ? DFP : NO_DATA
    };
}
static void check(struct snapshot x, enum outcome mode, unsigned flags) {
    struct supervisor s={0};
    struct plan p=betty_step(&s,&demo,&x);
    assert(p.mode==mode && p.fpga==(flags?(BETTY_POLICY_KEY|flags):0));
    assert(p.permit_out==!!(flags&EXPORT));
    assert(p.permit_in==!!(flags&IMPORT));
    printf("%08x %d %d %d\n",p.fpga,!!(flags&MIX),!!(flags&RACK),!!(flags&(UAC_DEVICE|UAC_HOST)));
}
int main(void) {
    // Synthetic qualification fixture. Count 0 covers twelve loaded AUX
    // outputs. Count 12 covers twelve P48 microphones and no FLEX outputs.
    for (unsigned count=0;count<=12;++count) {
        struct limits l=demo;
        struct supervisor state={0};
        struct snapshot pd=inputs(CHARGER,false);
        l.patch_mw[count]=0;
        assert(betty_step(&state,&l,&pd).mode==NO_BUDGET);
        l.patch_mw[count]=49000;
        assert(betty_step(&state,&l,&pd).permit_in);
        l.patch_mw[count]=49001;
        struct plan over=betty_step(&state,&l,&pd);
        assert(!over.permit_in && !over.fpga);
        l.patch_mw[count]=UINT32_MAX;
        assert(!betty_step(&state,&l,&pd).permit_in);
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
        struct plan pending=betty_step(&fresh,&demo,&input);
        assert(!pending.permit_in && !pending.fpga);
        input.confirm_limited=true;
        struct plan confirmed=betty_step(&fresh,&demo,&input);
        assert(confirmed.permit_in==(pos==3) && confirmed.limited==(pos==3));
        assert(!confirmed.permit_out && confirmed.want_data==NO_DATA);
        assert(confirmed.fpga==(pos==3 ? BETTY_LIMITED_KEY : 0u));
    }
    // Standard output is the word stream consumed by the Verilog test.
    fputs("PASS 45 W fixed contracts: 15 V 3 A confirmation, 20 V 2.25 A denied\n", stderr);
    struct snapshot low=inputs(COMPUTER,false);
    struct supervisor gate={0};
    low.mv=15000; low.p48=5; low.aux=10;
    assert(!betty_step(&gate,&demo,&low).fpga);
    low.confirm_limited=true;
    struct plan grant=betty_step(&gate,&demo,&low);
    assert(grant.limited && grant.permit_in && !grant.permit_out && grant.fpga==0xb900a005u);
    assert(betty_step(&gate,&demo,&low).fpga==grant.fpga);
    assert(betty_grant_matches(&grant,0xb7d00025u,0xb900a005u));
    assert(!betty_grant_matches(&grant,0xb7d00025u,0));
    assert(!betty_grant_matches(&grant,0xb7d00005u,grant.fpga));
    assert(!betty_grant_matches(&grant,0xb7d00025u,0xb900a004u));
    low.aux|=16;
    assert(!betty_step(&gate,&demo,&low).fpga);
    low.aux=10;
    assert(!betty_step(&gate,&demo,&low).fpga); // held button
    low.confirm_limited=false;
    assert(!betty_step(&gate,&demo,&low).fpga);
    low.confirm_limited=true;
    assert(betty_step(&gate,&demo,&low).fpga);
    low.rails_good=false;
    assert(!betty_step(&gate,&demo,&low).permit_in);
    low.rails_good=true;
    assert(!betty_step(&gate,&demo,&low).fpga);
    low.mv=20000;
    assert(betty_step(&gate,&demo,&low).fpga);
    low.mv=15000;
    assert(!betty_step(&gate,&demo,&low).fpga);
    for(unsigned i=0;i<4096;i++) {
        gate=(struct supervisor){0};
        low.p48=i&0x555; low.aux=i&0xaaa;
        unsigned n=0;
        for(unsigned k=i;k;k>>=1) n+=k&1;
        grant=betty_step(&gate,&demo,&low);
        assert(grant.limited==(n<=4) && grant.permit_in==(n<=4));
    }
    low=inputs(CHARGER,false); low.mv=15000; low.confirm_limited=true;
    for(unsigned i=0;i<5;i++) {
        struct limits m=demo;
        gate=(struct supervisor){0};
        m.limited_mw[i]=35501;
        assert(!betty_step(&gate,&m,&low).permit_in);
        m.limited_mw[i]=0;
        assert(!betty_step(&gate,&m,&low).permit_in);
    }
    gate=(struct supervisor){0};
    low.ma=2999; assert(!betty_step(&gate,&demo,&low).permit_in);
    low.mv=20000; low.ma=2250; assert(!betty_step(&gate,&demo,&low).permit_in);
    low.ma=3000; low.fixed_verified=false; assert(!betty_step(&gate,&demo,&low).permit_in);
    low.fixed_verified=true; low.p48=1; low.aux=1;
    assert(!betty_step(&gate,&demo,&low).permit_in);
    struct limits derated=demo;
    derated.sink_bus_mw=39999;
    low=inputs(CHARGER,false);
    assert(!betty_step(&gate,&derated,&low).permit_in);
    const unsigned ac=MIX|LOCAL_AC;
    check(inputs(EMPTY,true),LOCAL,ac);
    check(inputs(COMPUTER,false),COMPUTER_AUDIO,MIX|IMPORT|UAC_DEVICE);
    check(inputs(CHARGER,false),LOCAL,MIX|IMPORT);
    check(inputs(COMPUTER,true),COMPUTER_AUDIO,ac|UAC_DEVICE);
    check(inputs(HANDSET,true),PHONE_AUDIO,ac|EXPORT|UAC_DEVICE);
    check(inputs(DRIVE,true),STORAGE,ac|EXPORT|MSC_HOST);
    check(inputs(MIDI,true),MIDI_INPUT,ac|EXPORT|MIDI_HOST);
    check(inputs(AUDIO_BOX,true),HOST_AUDIO,ac|EXPORT|UAC_HOST);
    struct snapshot x=inputs(HANDSET,true);
    x.data=DFP; check(x,CHARGE,ac|EXPORT|POWER_ONLY);
    x.data=UFP; x.charge_only=true; check(x,CHARGE,ac|EXPORT|POWER_ONLY);
    x=inputs(COMPUTER,true); x.rack=true;
    check(x,LOCAL,ac|RACK);
    x.rack_owner=true; check(x,COMPUTER_AUDIO,ac|RACK|UAC_DEVICE);
    x=inputs(CHARGER,false); x.rack=true; check(x,NEED_AC,0);
    x.rack=false; x.mv=5000; check(x,NEGOTIATE,0);
    x.mv=20000; x.ma=1500; check(x,NEGOTIATE,0);
    x.ma=3000; x.fresh=false; check(x,TRIP,0);
    x=inputs(HANDSET,true); x.sink_path=true; check(x,TRIP,0);
    x=inputs(DRIVE,true); x.ma=3100; check(x,TRIP,0);
    struct supervisor s={0};
    x=inputs(HANDSET,true); assert(betty_step(&s,&demo,&x).permit_out);
    x=inputs(COMPUTER,false); assert(betty_step(&s,&demo,&x).mode==HOLD);
    assert(!betty_step(&s,&demo,&x).fpga);
    x=inputs(EMPTY,false); assert(!betty_step(&s,&demo,&x).fpga);
    x=inputs(CHARGER,false); assert(betty_step(&s,&demo,&x).permit_in);
    x.fault=true; assert(betty_step(&s,&demo,&x).mode==TRIP);
    x.fault=false; assert(!betty_step(&s,&demo,&x).permit_in);
    for(int peer=EMPTY;peer<=AUDIO_BOX;peer++) for(int i=0;i<4096;i++) {
        x=inputs(peer,i&1); x.rack=i&2; x.charge_only=i&4; x.sink_path=i&8; x.source_path=i&16;
        x.rails_good=i&32; x.fresh=i&64; x.contract=i&128; x.enumerated=i&256;
        x.rack_owner=i&512; x.high_speed=i&1024; x.fault=i&2048;
        s=(struct supervisor){0};
        struct plan p=betty_step(&s,&demo,&x);
        assert(!(p.permit_out && p.permit_in));
        assert(!p.permit_out || (x.ac_good && x.fresh && !x.fault && !x.sink_path && p.offer_ma==3000));
        assert(!p.permit_in || (!x.ac_good && x.contract && !x.rack && x.fresh && !x.fault));
        assert(!p.fpga || (x.rails_good && x.fresh && !x.fault));
        assert(!(p.fpga&RACK) || (x.ac_good && !p.permit_in));
        assert(!(p.fpga&(UAC_DEVICE|UAC_HOST)) || (!x.charge_only && x.high_speed && x.enumerated));
        struct limits disabled={0}; s=(struct supervisor){0};
        p=betty_step(&s,&disabled,&x);
        assert(!p.fpga && !p.permit_out && !p.permit_in);
    }
    return 0;
}
