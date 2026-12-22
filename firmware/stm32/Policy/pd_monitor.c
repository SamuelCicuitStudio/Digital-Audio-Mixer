// SPDX-License-Identifier: MIT
#include "pd_monitor.h"
#include "power_policy.h"
#include <string.h>

/* TPS25751 SLVUCR8B, tables 3-3, 3-8, 3-9, 3-11, 3-17, 3-21, 3-22,
   3-24. Byte zero of each read is the controller's declared data length.
   Read all 53 bytes of RX_SOURCE_CAPS even though SPR uses only 29. */
struct sample {
    uint8_t mode[5], mask[12], events[12], status[6], power[3], path[6];
    uint8_t caps[54], pdo[7], rdo[17], port[18], control[5], io[50], sink[54], select[25];
};

static uint32_t little(const uint8_t *p)
{
    return p[0] | ((uint32_t)p[1]<<8) | ((uint32_t)p[2]<<16) | ((uint32_t)p[3]<<24);
}

// U103 only. SLVUCR8B tables 3-11, 3-12, 3-14, 3-15, 3-19 and 3-24.
// All slots are byte arrays, including the leading I2Ct count.
struct host_sample {
    uint8_t mode[5], port[18], control[5], source[64], status[6], path[6], power[3];
};

enum betty_host_pd_result betty_host_pd_observe(betty_pd_read read, void *bus)
{
    struct host_sample samples[2] = {0};
    if (!read) return HOST_PD_IO;
    for (unsigned i=0;i<2;i++) {
        struct host_sample *s=&samples[i];
#define READ_HOST(reg,field) do { \
    if (read(bus,reg,s->field,sizeof s->field)!=sizeof s->field || \
        s->field[0]!=sizeof s->field-1u) return HOST_PD_IO; \
} while (0)
        READ_HOST(0x03,mode);
        if (memcmp(s->mode+1,"APP ",4)) return HOST_PD_BOOT;
        READ_HOST(0x28,port);
        READ_HOST(0x29,control);
        READ_HOST(0x32,source);
        READ_HOST(0x1a,status);
        READ_HOST(0x26,path);
        READ_HOST(0x3f,power);
#undef READ_HOST
    }
    const struct host_sample *s=samples;
    if (memcmp(s,s+1,sizeof *s)) return HOST_PD_CHANGED;
    const uint32_t pdo=little(s->source+4);
    // Source only, USB 2 data, PD enabled, Rp 3 A, no PR/DR swaps.
    // Exactly one fixed 5 V / 3 A PDO on PP5V. Reject dual role flags.
    if ((little(s->port+1)&0x7f03u)!=0x0801u ||
        (little(s->control+1)&0xf0f3u)!=2u ||
        (s->source[1]&7u)!=1 || (s->source[2]&3u) ||
        (pdo&0xe60fffffu)!=(0x04000000u | (100u<<10) | 300u))
        return HOST_PD_CONFIG;
    const uint32_t path=little(s->path+1);
    const unsigned pp1=(path>>6)&7u;
    if ((s->path[5]&0xc4u)!=0x40u || (path&0x10007000u) ||
        (path&3u)==1 || (pp1!=0 && pp1!=2) || (s->power[1]&2u))
        return HOST_PD_FAULT;
    const unsigned status=s->status[1], vbus=(s->status[3]>>4)&3u;
    if (!(status&0x0fu) && !pp1 && !vbus && !(s->power[1]&1u)) return HOST_PD_IDLE;
    if ((status&0x6du)==0x6du && pp1==2 && vbus==1 && (s->power[1]&1u))
        return HOST_PD_SOURCING;
    return HOST_PD_TRANSITION;
}

static enum betty_pd_result sample_port(struct sample *s, betty_pd_read read, void *bus)
{
#define FETCH(reg,field) do { \
    if (read(bus,reg,s->field,sizeof s->field) != sizeof s->field || \
        s->field[0] != sizeof s->field-1u) return PD_IO_ERROR; \
} while (0)
    FETCH(0x03,mode);
    if (memcmp(s->mode+1,"APP ",4)) return PD_NOT_APP;
    FETCH(0x16,mask);
    FETCH(0x28,port);
    FETCH(0x29,control);
    FETCH(0x5c,io);
    FETCH(0x33,sink);
    FETCH(0x37,select);
    FETCH(0x1a,status);
    FETCH(0x26,path);
    FETCH(0x3f,power);
    FETCH(0x30,caps);
    FETCH(0x34,pdo);
    FETCH(0x35,rdo);
    FETCH(0x14,events);
#undef FETCH
    return PD_UNREAD;
}

/* SLVUCR8B tables 3-14, 3-15, 3-20, 3-23, 3-28 and 5-6.
   COMPUTER is a Gen1 UFP sink. The independent HOST supply is not on U5.
   Byte zero is the count, so each GPIO bitfield starts one byte later. */
static enum betty_pd_result configuration(const struct sample *s)
{
    if ((little(s->port+1)&0x7f03u)!=0x2800u ||
        (little(s->control+1)&0xc0c0u)) return PD_PORT_CONFIG;
    const uint8_t *io=s->io+1;
    /* GPIO1 CC2 select, GPIO2 inverted attached event. Both must release
       into external pull-ups on the switch supply during initialization. */
    if ((io[0]&6u)!=6u || (io[8]&6u)!=6u || (io[12]&6u)!=6u ||
        (io[20]&6u) || (io[24]&6u) || (io[28]&2u) ||
        (io[32]&6u)!=4u || io[37]!=3u || io[38]!=1u)
        return PD_MUX_CONFIG;
    const unsigned voltage[]={100,300,400};
    if ((s->sink[1]&7u)!=3) return PD_SINK_CONFIG;
    for (unsigned i=0;i<3;i++) {
        const uint32_t p=little(s->sink+2+4*i);
        const unsigned ma10=p&1023u;
        if ((p>>30) || ((p>>10)&1023u)!=voltage[i] || !ma10 || ma10>300 ||
            (i && ma10!=300)) return PD_SINK_CONFIG;
    }
    const uint32_t lo=little(s->select+1), hi=little(s->select+5);
    /* Compute flags may leave the underlying fields unused. The three
       checked sink PDOs imply 60 W max demand when bit 2 is set. */
    if ((lo&0x49u)!=0x41u || ((lo>>12)&1023u)!=300 ||
        (!(lo&4u) && (lo>>22)!=240) || ((hi>>20)&1023u)!=180 ||
        (!(lo&16u) && ((hi>>10)&1023u)>300) ||
        (!(lo&32u) && (hi&1023u)!=400) || (s->select[9]&1u))
        return PD_SELECTION_CONFIG;
    return PD_UNREAD;
}

struct betty_pd_observation betty_pd_observe(struct betty_pd_monitor *m,
                                             betty_pd_read read, void *bus)
{
    struct betty_pd_observation out={.result=PD_IO_ERROR};
    if (!m) return out;
    const bool armed=m->armed;
    m->armed=0;
    if (!read) return out;
    struct sample a={0}, b={0};
    out.result=sample_port(&a,read,bus);
    if (out.result!=PD_UNREAD) return out;
    out.result=sample_port(&b,read,bus);
    if (out.result!=PD_UNREAD) return out;
    if (memcmp(&a,&b,sizeof a)) { out.result=PD_UNSTABLE; return out; }
    out.result=configuration(&a);
    if (out.result!=PD_UNREAD) return out;
    /* Require notifications for hard reset, attach, power swap, overcurrent,
       new consumer/provider contracts, swap request and power-path faults.
       An event latched before monitoring began cannot establish freshness. */
    const uint8_t required[11]={0x1a,0x32,0x02,0,0x08};
    for (unsigned i=0;i<sizeof required;i++) {
        if ((a.mask[i+1]&required[i])!=required[i]) {
            out.result=PD_EVENT_MASK; return out;
        }
        const uint8_t contracts=i==1 ? 0x30u : 0u;
        if (a.events[i+1] & (required[i] & ~contracts)) {
            out.result=PD_INTERRUPTED; return out;
        }
    }
    const unsigned event=a.events[2]&0x30u;
    if (event==0x30u) { out.result=PD_INTERRUPTED; return out; }
    if (!event) {
        m->armed=1;
        out.result=PD_WAIT_CONTRACT; return out;
    }
    if (!armed) { out.result=PD_STALE_EVENT; return out; }
    const uint32_t status=little(a.status+1);
    if (event==0x20u || (status&0x6du)!=0x0du ||
        ((status>>20)&3u)!=2u || (a.power[1]&15u)!=15u) {
        out.result=PD_WRONG_ROLE; return out;
    }
    /* PP3 must be an input. Reject PP1 activity and either overcurrent. */
    if ((little(a.path+1)&0x100071c0u)!=0x3000u || (a.path[5]&4u)) {
        out.result=PD_SINK_PATH_FAULT; return out;
    }
    out.pdo=little(a.pdo+1);
    out.rdo=little(a.rdo+1);
    out.position=(uint8_t)(out.rdo>>28);
    if (!out.position || out.position>(a.caps[1]&7u) ||
        little(a.caps+2+4*(out.position-1))!=out.pdo) {
        out.result=PD_WRONG_OFFER; return out;
    }
    const unsigned mv=((out.pdo>>10)&1023u)*50u;
    if (!betty_fixed_contract(out.pdo,out.rdo,out.position,mv)) {
        out.result=PD_UNSUPPORTED; return out;
    }
    out.mv=(uint16_t)mv;
    out.ma=3000;
    out.result=mv==15000 ? PD_OBSERVED_15V : PD_OBSERVED_20V;
    return out;
}
