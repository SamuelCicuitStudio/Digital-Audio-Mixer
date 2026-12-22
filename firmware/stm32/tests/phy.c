// SPDX-License-Identifier: MIT
#include "../Drivers/DP83867/phy.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

struct bus {
    uint8_t next[8];
    uint32_t status;
    uint16_t address, mode, delay, config, link, strap_error;
    unsigned writes;
    bool missing,wrong_id,ignore_write,bad_tag,stalled;
};

static void access_register(struct bus *b,uint32_t cmd)
{
    unsigned reg=(cmd>>16)&31;
    bool write=(cmd>>31)!=0;
    assert(((cmd>>21)&31)==BETTY_NET_PHY_ADDRESS);
    uint16_t value=(uint16_t)cmd;
    b->status=0x60030000u | (((cmd>>27)&15u)<<24);
    if (b->bad_tag) b->status^=0x01000000u;
    if (b->stalled) {b->status^=0xa0000000u; return;}
    if (b->missing) {b->status|=0x10000000u; return;}
    switch (reg) {
    case 2: assert(!write); b->status|=0x2000; break;
    case 3: assert(!write); b->status|=b->wrong_id?0xa241:0xa231; break;
    case 17: assert(!write); b->status|=b->link; break;
    case 13: assert(write); b->mode=value; break;
    case 14:
        if (b->mode==31) {assert(write); b->address=value; break;}
        if(b->address==0x6e) {
            assert(!write && b->mode==0x401f);
            b->status|=BETTY_NET_PHY_ADDRESS ^ b->strap_error;
            break;
        }
        assert(b->mode==0x401f && (b->address==0x86 || b->address==0x32));
        uint16_t *word=b->address==0x86 ? &b->delay : &b->config;
        if (!write) b->status|=*word;
        else {
            ++b->writes;
            if (!b->ignore_write) *word=value;
        }
        break;
    default: assert(0);
    }
}

static bool exchange(void *context,uint8_t tx[8],uint8_t rx[8])
{
    struct bus *b=context;
    memcpy(rx,b->next,8);
    uint16_t reg=(uint16_t)((tx[1]<<8)|tx[2]);
    uint32_t cmd=((uint32_t)tx[3]<<24)|((uint32_t)tx[4]<<16)|(tx[5]<<8)|tx[6];
    assert(reg==BETTY_MDIO || reg==BETTY_PHY_CONTROL);
    if (tx[0]==0xa2) {
        if (reg==BETTY_PHY_CONTROL) b->status=cmd==BETTY_PHY_RELEASE ? 0x40030000u : 0;
        else access_register(b,cmd);
    } else assert(tx[0]==0x51);
    betty_live_frame(b->next,false,reg,b->status);
    b->next[0]=0xc1;
    unsigned crc=0;
    for(unsigned i=0;i<7;i++){
        crc^=b->next[i];
        for(unsigned j=0;j<8;j++) crc=((crc<<1)^((crc&128)?7:0))&255;
    }
    b->next[7]=(uint8_t)crc;
    return true;
}

static void run(struct bus *b,bool good)
{
    struct betty_phy p={0};
    betty_phy_service(&p,true,BETTY_NET_PHY_ADDRESS,0,exchange,b);
    betty_phy_service(&p,true,BETTY_NET_PHY_ADDRESS,201,exchange,b);
    assert(p.state==PHY_BOOT && !p.gigabit);
    for(unsigned i=202;i<225;i++) betty_phy_service(&p,true,BETTY_NET_PHY_ADDRESS,i,exchange,b);
    if (!good) {
        assert(p.state==PHY_FAULT && !p.gigabit && !b->status);
        if(b->strap_error) assert(!b->writes && p.straps==b->strap_error);
        return;
    }
    assert(p.state==PHY_POLL && p.gigabit && b->writes==2);
    assert(b->delay==0x1277 && b->config==0xd3);
    uint16_t bad[]={0x6c00,0x8c00,0xa800,0xa400,0,0xffff};
    for(unsigned i=0;i<sizeof bad/sizeof bad[0];i++){
        b->link=bad[i];
        betty_phy_service(&p,true,BETTY_NET_PHY_ADDRESS,300+60*i,exchange,b);
        assert(!p.gigabit);
    }
    betty_phy_service(&p,false,BETTY_NET_PHY_ADDRESS,800,exchange,b);
    assert(p.state==PHY_OFF && !b->status);
}

static bool offline(void *ctx,uint8_t tx[8],uint8_t rx[8])
{
    (void)tx; (void)rx;
    ++*(unsigned *)ctx;
    return false;
}

int main(void)
{
    unsigned calls=0;
    struct betty_phy p={.state=PHY_POLL,.gigabit=true};
    for(unsigned i=0;i<100;i++)
        betty_phy_service(&p,false,BETTY_NET_PHY_ADDRESS,UINT32_MAX-25u+i,offline,&calls);
    assert(calls==2 && !p.gigabit && p.state==PHY_FAULT);
    betty_phy_service(&p,false,BETTY_NET_PHY_ADDRESS,74,exchange,&(struct bus){0});
    assert(p.state==PHY_OFF);
    run(&(struct bus){.link=0xac00,.delay=0x1200,.config=0x50},true);
    run(&(struct bus){.missing=true},false);
    run(&(struct bus){.wrong_id=true},false);
    run(&(struct bus){.strap_error=1},false);
    run(&(struct bus){.strap_error=0x1000},false);
    run(&(struct bus){.strap_error=0x100},false);
    run(&(struct bus){.strap_error=0x80},false);
    run(&(struct bus){.bad_tag=true},false);
    run(&(struct bus){.ignore_write=true},false);
    run(&(struct bus){.stalled=true},false);
    puts("PASS PHY identity, register readback, timeout, tags, link and reset");
}
