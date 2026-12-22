// SPDX-License-Identifier: MIT
#include "../Drivers/FPGA/live_spi.h"
#include <assert.h>
#include "../Policy/front_status.h"
#include <stdio.h>
#include <string.h>

static void status_test(void) {
    struct betty_indications s = {0};
    assert(betty_front_status(&s)==BTY_UNKNOWN);
    s.fresh=s.ready=true;
    assert(betty_front_status(&s)==BTY_LOCAL);
    s.network=true;
    assert(betty_front_status(&s)==BTY_NETWORK);
    s.usb=true;
    assert(betty_front_status(&s)==BTY_USB);
    s.usb=false;
    s.usb=false; s.identifying=true;
    assert(betty_front_status(&s)==BTY_IDENTIFY);
    s.restricted=true;
    assert(betty_front_status(&s)==BTY_WAITING);
    s.updating=true;
    assert(betty_front_status(&s)==BTY_UPDATING);
    s.fault=true;
    assert(betty_front_status(&s)==BTY_FAULT);

    uint8_t p[4];
    struct betty_lamp_reader r={0};
    assert(!betty_lamp_packet(p,0,BTY_USB));
    assert(!betty_lamp_packet(p,1,(enum betty_lamp)6));
    assert(!betty_lamp_packet(p,1,(enum betty_lamp)255));
    assert(betty_lamp_packet(p,255,BTY_USB));
    assert(betty_lamp_poll(&r,p,255)==BTY_UNKNOWN);
    assert(betty_lamp_packet(p,1,BTY_USB));
    assert(betty_lamp_poll(&r,p,1)==BTY_USB);
    assert(betty_lamp_poll(&r,p,1)==BTY_USB);
    assert(betty_lamp_poll(&r,p,1)==BTY_UNKNOWN);
    assert(betty_lamp_packet(p,2,BTY_LOCAL));
    assert(betty_lamp_poll(&r,p,2)==BTY_LOCAL);
    for (unsigned bit=0;bit<32;++bit) {
        struct betty_lamp_reader t=r;
        assert(betty_lamp_packet(p,3,BTY_USB));
        p[bit/8]^=1u<<(bit%8);
        assert(betty_lamp_poll(&t,p,3)==BTY_UNKNOWN);
    }
    assert(betty_lamp_packet(p,3,BTY_USB));
    assert(betty_lamp_poll(&r,p,4)==BTY_UNKNOWN);
    puts("PASS STATUS priority, stale indication, torn register read, 32 bit flips and sequence wrap");
}

struct probe_test { unsigned step, fail, corrupt, wrong_address, changed; };

static bool probe_frame(void *context, uint8_t tx[8], uint8_t rx[8]) {
    static const uint16_t address[]={0xf00,0xc00,0xf03,0x1a,0xf03,0xc00,0xf00};
    static const uint32_t reply[]={0,0x80,0xb7d00003,0,0x00000145,0,0xb7d00003};
    struct probe_test *t=context;
    unsigned i=t->step++;
    uint8_t expected[8];
    assert(i<7);
    betty_live_frame(expected,false,address[i],0);
    assert(memcmp(tx,expected,8)==0 && tx[0]==0x51);
    if(t->fail==i+1) return false;
    memset(rx,0xff,8);
    if(!i) return true;
    uint16_t tag=address[i-1] ^ (t->wrong_address==i);
    betty_live_frame(rx,false,tag,reply[i] ^ (t->changed==i));
    rx[0]=0xc1;
    unsigned check=0;
    for(unsigned n=0;n<7;n++){
        check^=rx[n];
        for(unsigned bit=0;bit<8;bit++)
            check=((check<<1)^((check&128u)?7u:0u))&255u;
    }
    rx[7]=(uint8_t)(check ^ (t->corrupt==i));
    return true;
}

static void snapshot_test(void) {
    struct betty_live_snapshot s;
    struct probe_test t={0};
    assert(betty_live_read_snapshot(&s,probe_frame,&t) && t.step==7);
    assert(s.run==0x80 && s.usb==0x00000145 &&
           s.power_lease==0xb7d00003 && !s.limited_lease);
    for(unsigned i=1;i<=23;i++){
        t=(struct probe_test){0};
        if(i<=7)t.fail=i;
        else if(i<=13)t.corrupt=i-7;
        else if(i<=19)t.wrong_address=i-13;
        else t.changed=(unsigned[]){2,3,5,6}[i-20];
        s=(struct betty_live_snapshot){1,2,3,4};
        assert(!betty_live_read_snapshot(&s,probe_frame,&t));
        assert(!s.run && !s.usb && !s.power_lease && !s.limited_lease);
    }
    puts("PASS read-only SPI snapshot, 7 transfers and 23 failure cases");
}

int main(void) {
    snapshot_test();
    assert(betty_front_status(NULL)==BTY_UNKNOWN);
    status_test();
    uint8_t request[8], reply[] = {0xc1, 12, 0, 0xb7, 0xd0, 0, 0x25, 0xd5};
    const uint8_t expected[] = {0xa2, 12, 0, 0xb7, 0xd0, 0, 0x25, 0x57};
    uint32_t data = 0;
    betty_live_frame(request, true, 0xc00, 0xb7d00025);
    assert(!memcmp(request, expected, 8));
    betty_live_frame(request, false, 0xc00, 0);
    assert(request[0] == 0x51 && request[7] == 0xa2);
    assert(betty_live_reply(reply, 0xc00, &data) && data == 0xb7d00025);
    assert(!betty_live_reply(reply, 0xd00, &data));
    for (unsigned i = 0; i < 64; ++i) {
        reply[i/8] ^= 1u << (i%8);
        assert(!betty_live_reply(reply, 0xc00, &data));
        reply[i/8] ^= 1u << (i%8);
    }
    assert(betty_live_cue(BETTY_PFL, 6, 32768, &data) && data == 0x80000016);
    assert(!betty_live_cue(BETTY_AFL, 14, 32768, &data));
    assert(!betty_live_cue(BETTY_STEREO, 0, 32769, &data));
    assert(!betty_live_cue((enum betty_listen)-1, 0, 128, &data));
    assert(betty_live_suggestion(96000, 8, 0x80000600, &data) && data == 1000);
    assert(!betty_live_suggestion(48000, 9, 0x80000300, &data));
    assert(!betty_live_suggestion(48000, 8, 0x80000000, &data));
    puts("PASS live SPI register codec, cue, feedback and 64 bit flips");
    return 0;
}
