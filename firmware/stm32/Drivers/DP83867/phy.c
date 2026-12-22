// SPDX-License-Identifier: MIT
#include "phy.h"
#include "dp83867_registers.h"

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
    if (!transact(io,ctx,BETTY_MDIO,false,0,&v) || (v & (BETTY_MDIO_BUSY | BETTY_MDIO_READY)) != BETTY_MDIO_READY) return false;
    /* Select a different tag even after an MCU-only reboot. */
    p->tag=(uint8_t)(((v>>BETTY_MDIO_REPLY_SHIFT)+1u)&BETTY_MDIO_TAG_MASK);
    const uint32_t command=((uint32_t)p->tag<<BETTY_MDIO_TAG_SHIFT) | ((uint32_t)p->address<<BETTY_MDIO_PHY_SHIFT) |
                           ((uint32_t)reg<<BETTY_MDIO_REG_SHIFT) | (write ? BETTY_MDIO_WRITE|*value : 0u);
    if (!transact(io,ctx,BETTY_MDIO,true,command,&v)) return false;
    for (unsigned n=0; n<4; ++n) {
        if (((v>>BETTY_MDIO_REPLY_SHIFT)&BETTY_MDIO_TAG_MASK)!=p->tag || !(v&BETTY_MDIO_READY) || (v&BETTY_MDIO_FAILED)) return false;
        if (!(v&BETTY_MDIO_BUSY)) {
            if (!(v&BETTY_MDIO_DONE)) return false;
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
        if (!access_phy(p,io,ctx,p->step ? DP83867_PHYIDR2 : DP83867_PHYIDR1,false,&v)) return false;
        if (p->step==0 ? v!=DP83867_ID1 : (v&DP83867_ID2_MASK)!=DP83867_ID2) return false;
    } else if(p->step<6) {
        // RGZ STRAP_STS1 (TI table 8-38). Verify the actual latch before
        // changing delay registers. Require RGMII, auto-negotiation and
        // the expected address. Refuse a half-duplex configuration.
        const uint16_t words[]={DP83867_MMD_ADDR,DP83867_STRAP_STS1,DP83867_MMD_DATA,0};
        const unsigned i=p->step-2;
        v=words[i];
        if(!access_phy(p,io,ctx,i%2 ? DP83867_ADDAR : DP83867_REGCR,i!=3,&v)) return false;
        if(i==3) {
            p->straps=v;
            if((v&DP83867_STRAP_MASK)!=p->address) return false;
        }
    } else {
        const unsigned i=(p->step-6)%6;
        const bool delay=p->step<12;
        const uint16_t mask=delay ? DP83867_DELAY_MASK : DP83867_RGMII_ENABLE;
        const uint16_t setting=delay ? DP83867_DELAY_CODES : DP83867_RGMII_ENABLE;
        const uint16_t words[]={DP83867_MMD_ADDR,delay ? DP83867_RGMIIDCTL : DP83867_RGMIICTL,DP83867_MMD_DATA,0,
                                (uint16_t)((p->original&~mask)|setting),0};
        v=words[i];
        if (!access_phy(p,io,ctx,(i==0 || i==2) ? DP83867_REGCR : DP83867_ADDAR,i!=3 && i!=5,&v)) return false;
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
            !(v&BETTY_MDIO_ENABLED)) goto fault;
        p->started=now; p->address=address; p->state=PHY_BOOT;
        break;
    case PHY_BOOT:
        if (now-p->started>500u) goto fault;
        if (now-p->started<202u) break;
        if (!transact(io,ctx,BETTY_PHY_CONTROL,false,0,&v) ||
            (v&(BETTY_MDIO_BUSY | BETTY_MDIO_READY | BETTY_MDIO_ENABLED | BETTY_MDIO_RESET_N))!=(BETTY_MDIO_READY | BETTY_MDIO_ENABLED | BETTY_MDIO_RESET_N)) goto fault;
        p->state=PHY_CONFIG;
        break;
    case PHY_CONFIG:
        if (!configure(p,io,ctx)) goto fault;
        break;
    case PHY_POLL:
        if (now-p->last_poll<50u) break;
        p->last_poll=now;
        if (!access_phy(p,io,ctx,DP83867_PHYSTS,false,&p->status)) goto fault;
        p->gigabit=(p->status&DP83867_LINK_MASK)==DP83867_LINK_1G_FULL;
        break;
    default: goto fault;
    }
    return;
fault:
    p->gigabit=false; p->status=0; p->state=PHY_FAULT;
    p->last_poll=now;
    p->clear_failed=!transact(io,ctx,BETTY_PHY_CONTROL,true,0,&v) || v;
}
