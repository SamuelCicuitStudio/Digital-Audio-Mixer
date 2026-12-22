// SPDX-License-Identifier: MIT
#include "wired.h"
#include <string.h>

#define UP 0x80000000u
#define WRITABLE 0x20000000u
#define PENDING 0x10000000u
#define LAST 0x08000000u

static bool transfer(betty_live_exchange io,void *bus,bool write,uint32_t value,
                     uint32_t *status)
{
    uint8_t tx[8],rx[8];
    betty_live_frame(tx,write,BETTY_MAILBOX,value);
    if(!io(bus,tx,rx)) return false;
    betty_live_frame(tx,false,BETTY_MAILBOX,0);
    return io(bus,tx,rx) && betty_live_reply(rx,BETTY_MAILBOX,status) && (*status&UP);
}

bool betty_wired_service(struct wired_port *p,bool gigabit,uint32_t now,
                         betty_live_exchange io,void *bus,wired_handler handler,void *ctx)
{
    uint32_t s;
    if(!p) return false;
    if(!gigabit || !io || !handler) goto clear;
    /* Any scheduling gap approaching the 150 ms hardware lease could
       hide a link reset. Never resume partial frames across that gap. */
    if(p->active && now-p->last_ms>=100u) goto clear;
    if(p->active && !p->received && !p->length && now==p->last_ms) return true;
    p->active=true;
    p->last_ms=now;
    if(!transfer(io,bus,false,0,&s)) goto clear;
    // Bound each pass so PHY polling and the power supervisor get turns.
    for(unsigned i=0;i<4;i++) {
        if(p->length) {
            if(!(s&WRITABLE)) {
                if(p->sent) goto clear;
                break;
            }
            bool last=p->sent+1u==p->length;
            if(!transfer(io,bus,true,p->tx[p->sent] | (last?256u:0u),&s)) goto clear;
            ++p->sent;
            if(last) {
                p->sent=p->length=0;
                ++p->replies;
                break;
            }
        } else {
            if(!(s&PENDING)) {
                if(p->received) goto clear;
                break;
            }
            if(p->received>=BETTY_RX_MAX) goto clear;
            bool last=(s&LAST)!=0;
            p->rx[p->received++]=(uint8_t)s;
            if(!transfer(io,bus,true,0x80000000u,&s)) goto clear;
            if(last) {
                if(p->received<60) goto clear;
                ++p->frames;
                unsigned n=handler(p->rx,p->received,p->tx,ctx);
                p->received=0;
                if(n>BETTY_TX_MAX) goto clear;
                if(n && n<60) { memset(p->tx+n,0,60-n); n=60; }
                p->length=(uint16_t)n;
                break;
            }
        }
    }
    return true;
clear:
    p->active=false;
    p->received=p->sent=p->length=0;
    return !gigabit;
}

static uint16_t checksum(const uint8_t *p,unsigned n)
{
    uint32_t sum=0;
    while(n>=2) { sum+=((unsigned)p[0]<<8)|p[1]; p+=2; n-=2; }
    if(n) sum+=(unsigned)*p<<8;
    while(sum>>16) sum=(sum&65535u)+(sum>>16);
    return (uint16_t)~sum;
}

static void fill_sum(uint8_t *p,unsigned n,unsigned at)
{
    p[at]=p[at+1]=0;
    uint16_t c=checksum(p,n);
    p[at]=(uint8_t)(c>>8); p[at+1]=(uint8_t)c;
}

unsigned betty_wired_ipv4(const uint8_t *f,unsigned n,uint8_t *out,void *ctx)
{
    static const uint8_t broadcast[6]={255,255,255,255,255,255};
    static const uint8_t arp[]={0,1,8,0,6,4,0,1};
    static const uint8_t zero[6]={0};
    const struct wired_address *a=ctx;
    if(!a || !f || !out || n<60 || n>BETTY_RX_MAX || (f[6]&1) ||
       !memcmp(f+6,zero,6) || !memcmp(f+6,a->mac,6) || f[12]!=8) return 0;
    bool local=memcmp(f,a->mac,6)==0;
    if(f[13]==6) {
        if((!local && memcmp(f,broadcast,6)) || memcmp(f+14,arp,8) ||
           memcmp(f+22,f+6,6) || memcmp(f+38,a->ip,4)) return 0;
        memcpy(out,f+6,6); memcpy(out+6,a->mac,6); memcpy(out+12,f+12,10);
        out[21]=2; memcpy(out+22,a->mac,6); memcpy(out+28,a->ip,4);
        memcpy(out+32,f+22,10);
        return 42;
    }
    // Unicast ICMP echo only. No IP options, fragments or broadcasts.
    unsigned size=((unsigned)f[16]<<8)|f[17];
    if(!local || f[13] || f[14]!=0x45 || size<28 || size+14>n ||
       size+14>BETTY_TX_MAX || (f[20]&0xbf) || f[21] || !f[22] || f[23]!=1 ||
       !f[26] || f[26]>=224 || f[26]==127 || memcmp(f+30,a->ip,4) ||
       f[34]!=8 || f[35] || checksum(f+14,20) || checksum(f+34,size-20)) return 0;
    memcpy(out,f+6,6); memcpy(out+6,a->mac,6);
    memcpy(out+12,f+12,size+2);
    memcpy(out+26,a->ip,4); memcpy(out+30,f+26,4);
    out[22]=64; out[34]=0;
    fill_sum(out+14,20,10); fill_sum(out+34,size-20,2);
    return size+14;
}
