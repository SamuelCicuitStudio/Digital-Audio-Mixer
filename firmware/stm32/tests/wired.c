// SPDX-License-Identifier: MIT
#include "../Services/wired.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static struct wired_address local={{2,0,0,0,0,1},{192,0,2,1}};
static const uint8_t arp[60]={
    255,255,255,255,255,255, 2,0,0,0,0,2, 8,6, 0,1,8,0,6,4,0,1,
    2,0,0,0,0,2,192,0,2,2, 0,0,0,0,0,0,192,0,2,1};
static const uint8_t ping[60]={
    2,0,0,0,0,1, 2,0,0,0,0,2, 8,0,
    69,0,0,31,0,42,64,0,128,1,0x76,0xb0,192,0,2,2,192,0,2,1,
    8,0,0xd1,0xfc,34,0,0,1,1,2,3};
struct mock {
    uint8_t next[8],frame[1514],sent[640];
    unsigned size,rd,wr,calls;
    bool queued,corrupt,down,busy;
};
static bool exchange(void *ctx,uint8_t tx[8],uint8_t rx[8])
{
    struct mock *b=ctx;
    assert(++b->calls<=10 && tx[1]==15 && tx[2]==7);
    memcpy(rx,b->next,8);
    if(tx[0]==0xa2) {
        if(tx[3]==128) { assert(b->rd<b->size); b->rd++; }
        else {
            assert(!b->busy && !b->queued && !tx[3] && !tx[4] && tx[5]<=1);
            assert(b->wr<sizeof b->sent);
            b->sent[b->wr++]=tx[6]; b->queued=tx[5];
        }
    } else assert(tx[0]==0x51);
    uint32_t v=b->down?0:0x80000000u;
    if(!b->busy && !b->queued) v|=0x20000000u;
    if(b->rd<b->size)
        v|=0x10000000u | (b->rd+1==b->size ? 0x08000000u : 0) | b->frame[b->rd];
    betty_live_frame(b->next,false,BETTY_MAILBOX,v);
    b->next[0]=0xc1;
    unsigned crc=0;
    for(unsigned i=0;i<7;i++){
        crc^=b->next[i];
        for(unsigned j=0;j<8;j++) crc=((crc<<1)^((crc&128)?7:0))&255;
    }
    b->next[7]=(uint8_t)(crc^b->corrupt);
    return true;
}
static bool step(struct wired_port *p,struct mock *b,uint32_t ms)
{
    b->calls=0;
    return betty_wired_service(p,true,ms,exchange,b,betty_wired_ipv4,&local);
}
int main(void)
{
    struct mock b={.size=60,.busy=true};
    struct wired_port p={0};
    memset(p.tx,0xab,sizeof p.tx);
    memcpy(b.frame,arp,60);
    for(unsigned i=0;i<18;i++) assert(step(&p,&b,UINT32_MAX-10u+i));
    assert(p.frames==1 && !b.wr && p.length==60);
    b.busy=false;
    for(unsigned i=7;i<22;i++) assert(step(&p,&b,i));
    assert(b.wr==60 && b.queued && p.replies==1 && b.sent[21]==2);
    assert(!memcmp(b.sent,arp+6,6) && !memcmp(b.sent+22,local.mac,6));
    assert(!memcmp(b.sent+32,arp+22,10));
    for(unsigned i=42;i<60;i++) assert(!b.sent[i]);
    b=(struct mock){.size=1514};
    memcpy(b.frame,ping,60);
    for(unsigned i=22;i<430;i++) assert(step(&p,&b,i));
    assert(b.rd==1514 && p.frames==2 && p.replies==2 && b.wr==60);
    assert(!b.sent[34] && b.sent[24]==0xb6 && b.sent[25]==0xb0);
    assert(b.sent[36]==0xd9 && b.sent[37]==0xfc && b.sent[44]==3);
    for(unsigned i=14;i<45;i++) {
        memcpy(b.frame,ping,60); b.frame[i]^=1;
        assert(!betty_wired_ipv4(b.frame,60,p.tx,&local));
    }
    memcpy(b.frame,arp,60); b.frame[38]^=1;
    assert(!betty_wired_ipv4(b.frame,60,p.tx,&local));
    b=(struct mock){.size=60};
    assert(step(&p,&b,430) && p.received==4);
    assert(!step(&p,&b,530) && !p.received && !p.active);
    b.corrupt=true;
    assert(!step(&p,&b,531));
    b.corrupt=false; b.down=true;
    assert(!step(&p,&b,532));
    b.down=false;
    assert(step(&p,&b,533) && p.received==4);
    assert(betty_wired_service(&p,false,534,NULL,NULL,NULL,NULL) && !p.received);
    puts("PASS wired SPI, ARP, ICMP, padding, full MTU, backpressure, faults and link loss");
}
