// SPDX-License-Identifier: MIT
#include "phy.h"

/* Drain the pipelined reply using a read. Never repeat a write to poll. */
static bool transact(betty_live_exchange io, void *ctx, uint16_t reg,
                     bool write, uint32_t command, uint32_t *result)
{
    uint8_t tx[8], rx[8];
    betty_live_frame(tx,write,reg,command);
    if (!io(ctx,tx,rx)) return false;
    betty_live_frame(tx,false,reg,0);
    return io(ctx,tx,rx) && betty_live_reply(rx,reg,result);
}

static bool access_phy(struct betty_phy *p, betty_live_exchange io, void *ctx,
                       uint8_t reg, bool write, uint16_t *value)
{
    uint32_t v;
    if (!transact(io,ctx,BETTY_MDIO,false,0,&v) || (v>>30)!=1u) return false;
    /* Select a different tag even after an MCU-only reboot. */
    p->tag=(uint8_t)(((v>>24)+1u)&15u);
    const uint32_t command=((uint32_t)p->tag<<27) | ((uint32_t)p->address<<21) |
                           ((uint32_t)reg<<16) | (write ? 0x80000000u|*value : 0u);
    if (!transact(io,ctx,BETTY_MDIO,true,command,&v)) return false;
    for (unsigned n=0; n<4; ++n) {
        if (((v>>24)&15u)!=p->tag || !(v&0x40000000u) || (v&0x10000000u)) return false;
        if (!(v&0x80000000u)) {
            if (!(v&0x20000000u)) return false;
            if (!write) *value=(uint16_t)v;
            return true;
        }
        if (n==3 || !transact(io,ctx,BETTY_MDIO,false,0,&v)) return false;
    }
    return false;
}

/* Extended register access through REGCR/ADDAR. Apply one Clause 22
   transaction per service call. Preserve unrelated bits and read back. */
static bool configure(struct betty_phy *p,betty_live_exchange io,void *ctx)
{
    uint16_t v=0;
    if (p->step<2) {
        if (!access_phy(p,io,ctx,2+p->step,false,&v)) return false;
        if (p->step==0 ? v!=0x2000 : (v&0xfff0)!=0xa230) return false;
    } else if(p->step<6) {
        // RGZ STRAP_STS1 (TI table 8-38). Verify the actual latch before
        // changing delay registers. Require RGMII, auto-negotiation and
        // the expected address. Refuse a half-duplex configuration.
        const uint16_t words[]={0x001f,0x006e,0x401f,0};
        const unsigned i=p->step-2;
        v=words[i];
        if(!access_phy(p,io,ctx,i%2?14:13,i!=3,&v)) return false;
        if(i==3) {
            p->straps=v;
            if((v&0x118fu)!=p->address) return false;
        }
    } else {
        const unsigned i=(p->step-6)%6;
        const bool delay=p->step<12;
        const uint16_t mask=delay ? 0x00ff : 0x0083;
        const uint16_t setting=delay ? 0x0077 : 0x0083;
        const uint16_t words[]={0x001f,delay?0x0086:0x0032,0x401f,0,
                                (uint16_t)((p->original&~mask)|setting),0};
        v=words[i];
        if (!access_phy(p,io,ctx,(i==0 || i==2)?13:14,i!=3 && i!=5,&v)) return false;
        if (i==3) p->original=v;
        if (i==5 && (v&mask)!=setting) return false;
    }
    if (++p->step==18) p->state=PHY_POLL;
    return true;
}

void betty_phy_service(struct betty_phy *p,bool enable,uint8_t address,
                       uint32_t now,betty_live_exchange io,void *ctx)
{
    uint32_t v;
    if (!p) return;
    if (!io) { p->state=PHY_FAULT; p->gigabit=false; return; }
    if (!enable) {
        if (p->state==PHY_OFF) return;
        if (p->clear_failed && now-p->last_poll<50u) return;
        if (!transact(io,ctx,BETTY_PHY_CONTROL,true,0,&v) || v) {
            p->state=PHY_FAULT; p->gigabit=false; p->status=0;
            p->last_poll=now; p->clear_failed=true;
            return;
        }
        *p=(struct betty_phy){0};
        return;
    }
    if (p->state==PHY_FAULT) return;
    if (address>15 || (p->state!=PHY_OFF && p->address!=address)) goto fault;
    switch (p->state) {
    case PHY_OFF:
        if (!transact(io,ctx,BETTY_PHY_CONTROL,true,BETTY_PHY_RELEASE,&v) ||
            !(v&0x20000u)) goto fault;
        p->started=now; p->address=address; p->state=PHY_BOOT;
        break;
    case PHY_BOOT:
        if (now-p->started>500u) goto fault;
        if (now-p->started<202u) break;
        if (!transact(io,ctx,BETTY_PHY_CONTROL,false,0,&v) ||
            (v&0xc0030000u)!=0x40030000u) goto fault;
        p->state=PHY_CONFIG;
        break;
    case PHY_CONFIG:
        if (!configure(p,io,ctx)) goto fault;
        break;
    case PHY_POLL:
        if (now-p->last_poll<50u) break;
        p->last_poll=now;
        if (!access_phy(p,io,ctx,17,false,&p->status)) goto fault;
        p->gigabit=(p->status&0xec00u)==0xac00u;
        break;
    default: goto fault;
    }
    return;
fault:
    p->gigabit=false; p->status=0; p->state=PHY_FAULT;
    p->last_poll=now;
    p->clear_failed=!transact(io,ctx,BETTY_PHY_CONTROL,true,0,&v) || v;
}
