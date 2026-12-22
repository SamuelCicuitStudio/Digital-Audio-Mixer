// SPDX-License-Identifier: MIT
#include "../Policy/live_spi.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static void transport_test(void) {
    struct betty_transport c = {0};
    struct betty_transport_sample s = {
        .attachment=4, .now_ms=42, .observed_ms=41, .fpga=1,
        .tunnel=true, .sai_stopped=true, .operator_request=true, .crc_valid=true
    };
    assert(!betty_transport_step(&c,&s,12)); /* no qualified budget */
    /* Synthetic budgets only. No product limits are released here. */
    s.power_ok=true;
    s.ac=s.computer_full=s.cable_data_ok=true;
    s.required_mw=60001; s.available_mw=60000;
    assert(!betty_transport_step(&c,&s,12));
    s.required_mw=60000;
    assert(betty_transport_step(&c,&s,12)==0xb701000cu);
    s.fpga=0x000c0007;
    assert(betty_transport_step(&c,&s,0)==0xb701000cu && c.phase==BETTY_PREFILL);
    s.fpga|=8;
    assert(betty_transport_step(&c,&s,0)==0xb701000cu);
    s.fpga|=16;
    assert(betty_transport_step(&c,&s,0)==0xb703000cu && c.phase==BETTY_COMMIT);
    s.fpga=0x000c006f;
    assert(betty_transport_step(&c,&s,0)==0xb703000cu && c.phase==BETTY_PCIE);
    for (unsigned i=0; i<23; ++i) {
        struct betty_transport test=c;
        struct betty_transport_sample x=s;
        switch (i) {
        case 0: x.attachment++; break;
        case 1: x.power_ok=false; break;
        case 2: x.sai_stopped=false; break;
        case 3: x.tunnel=false; break;
        case 4: x.fpga^=1; break;
        case 5: x.fpga^=8; break;
        case 6: x.fpga^=64; break;
        case 7: x.fpga^=0x10000; break;
        case 8: x.fpga|=128; break;
        case 9: x.operator_request=false; break;
        case 10: x.crc_valid=false; break;
        case 11: x.now_ms+=3; break;
        case 12: x.now_ms+=8; x.observed_ms=x.now_ms; break;
        case 13: x.ac=false; break;
        case 14: x.cable_data_ok=false; break;
        case 15: x.attachment=0; break;
        case 16: x.exporting=true; break;
        case 17: x.fpga^=4; break;
        case 18: x.required_mw=0; break;
        case 19: x.available_mw--; break;
        case 20: x.computer_full=false; break;
        case 21: x.fpga^=2; break;
        case 22: x.fpga^=32; break;
        }
        assert(!betty_transport_step(&test,&x,0) && test.phase==BETTY_IDLE);
        assert(!betty_transport_step(&test,&s,0));
    }
    assert(!betty_transport_step(&c,NULL,0));
    s.fpga=1;
    assert(!betty_transport_step(&c,&s,12));
    s.now_ms=s.observed_ms=0xfffffffeu;
    assert(betty_transport_step(&c,&s,13)==0xb701000du);
    s.now_ms=s.observed_ms=1; s.fpga=0x000d0007;
    assert(betty_transport_step(&c,&s,0)==0xb701000du);
    assert(!betty_transport_step(&c,NULL,0));
    s.fpga=1; s.ac=false;
    for (unsigned mw=60000; mw<=100000; mw+=5000) {
        s.available_mw=mw;
        assert(!betty_transport_step(&c,&s,14) && c.phase==BETTY_IDLE);
    }
    s.ac=true;
    assert(betty_transport_step(&c,&s,14)==0xb701000eu);
    s.ac=false; s.fpga=0x000e0007;
    assert(!betty_transport_step(&c,&s,0) && c.phase==BETTY_IDLE);
    s.ac=true; s.fpga=1;
    assert(!betty_transport_step(&c,&s,14)); /* no stale session after AC return */
    assert(betty_transport_step(&c,&s,15)==0xb701000fu);
    puts("PASS native supervisor, AC only, 9 USB-only denials, 23 revocations and timer wrap");
}

static void status_test(void) {
    struct betty_transport c = {0};
    struct betty_indications s = {0};
    assert(betty_front_status(&c,&s)==BTY_UNKNOWN);
    s.fresh=s.ready=true;
    assert(betty_front_status(&c,&s)==BTY_LOCAL);
    s.network=true;
    assert(betty_front_status(&c,&s)==BTY_NETWORK);
    s.usb=true;
    assert(betty_front_status(&c,&s)==BTY_USB);
    s.usb=false;
    for (int phase=BETTY_OFFER; phase<=BETTY_COMMIT; ++phase) {
        c.phase=(enum betty_transport_phase)phase;
        assert(betty_front_status(&c,&s)==BTY_WAITING);
    }
    c.phase=BETTY_PCIE;
    assert(betty_front_status(&c,&s)==BTY_NATIVE);
    s.usb=true;
    assert(betty_front_status(&c,&s)==BTY_FAULT);
    s.usb=false; s.identifying=true;
    assert(betty_front_status(&c,&s)==BTY_IDENTIFY);
    c.phase=BETTY_IDLE; s.restricted=true;
    assert(betty_front_status(&c,&s)==BTY_WAITING);
    s.updating=true;
    assert(betty_front_status(&c,&s)==BTY_UPDATING);
    s.fault=true;
    assert(betty_front_status(&c,&s)==BTY_FAULT);

    uint8_t p[4];
    struct betty_lamp_reader r={0};
    assert(!betty_lamp_packet(p,0,BTY_NATIVE));
    assert(!betty_lamp_packet(p,1,(enum betty_lamp)255));
    assert(betty_lamp_packet(p,255,BTY_NATIVE));
    assert(betty_lamp_poll(&r,p,255)==BTY_UNKNOWN);
    assert(betty_lamp_packet(p,1,BTY_NATIVE));
    assert(betty_lamp_poll(&r,p,1)==BTY_NATIVE);
    assert(betty_lamp_poll(&r,p,1)==BTY_NATIVE);
    assert(betty_lamp_poll(&r,p,1)==BTY_UNKNOWN);
    assert(betty_lamp_packet(p,2,BTY_LOCAL));
    assert(betty_lamp_poll(&r,p,2)==BTY_LOCAL);
    for (unsigned bit=0;bit<32;++bit) {
        struct betty_lamp_reader t=r;
        assert(betty_lamp_packet(p,3,BTY_NATIVE));
        p[bit/8]^=1u<<(bit%8);
        assert(betty_lamp_poll(&t,p,3)==BTY_UNKNOWN);
    }
    assert(betty_lamp_packet(p,3,BTY_USB));
    assert(betty_lamp_poll(&r,p,4)==BTY_UNKNOWN);
    puts("PASS STATUS priority, stale indication, torn register read, 32 bit flips and sequence wrap");
}

int main(void) {
    transport_test();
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
