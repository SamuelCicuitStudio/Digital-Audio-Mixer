// SPDX-License-Identifier: MIT
#include "../Policy/control.h"
#include <assert.h>
#include <stdio.h>

static enum setup_action press(uint32_t start, uint32_t duration) {
    struct setup_key k = {0};
    assert(!betty_setup_sample(&k, start - 50u, false));
    assert(!betty_setup_sample(&k, start - 20u, false));
    assert(!betty_setup_sample(&k, start - 10u, true));
    assert(!betty_setup_sample(&k, start - 5u, false));
    assert(!betty_setup_sample(&k, start, true));
    assert(!betty_setup_sample(&k, start + 30u, true));
    assert(!betty_setup_sample(&k, start + duration - 1u, true));
    assert(!betty_setup_sample(&k, start + duration, false));
    assert(!betty_setup_sample(&k, start + duration + 29u, false));
    enum setup_action a = betty_setup_sample(&k, start + duration + 30u, false);
    assert(!betty_setup_sample(&k, start + duration + 31u, false));
    return a;
}
int main(void) {
    struct setup_key stuck = {0};
    assert(!betty_setup_sample(&stuck, 0, true));
    assert(!betty_setup_sample(&stuck, 20000, true));
    assert(!betty_setup_sample(&stuck, 20001, false));
    assert(!betty_setup_sample(&stuck, 20031, false));
    assert(press(250,4999)==SETUP_NONE);
    assert(press(250,5000)==SETUP_HOTSPOT);
    assert(press(UINT32_MAX-100,14999)==SETUP_HOTSPOT);
    assert(press(UINT32_MAX-100,15000)==SETUP_NETWORK_DEFAULTS);
    assert(!betty_allow_wired_only(NULL));
    for (unsigned path=LINK_NONE; path<=LINK_RACK; ++path)
        for (unsigned mask=0; mask<16; ++mask) {
            struct control_session s={path,mask&1,mask&2,mask&4,mask&8};
            assert(betty_allow_wired_only(&s)==
                   (mask==15 && (path==LINK_ETHERNET || path==LINK_USB_NET)));
        }
    struct plan p={.mode=COMPUTER_AUDIO,.want_data=UFP,.fpga=BETTY_POLICY_KEY|UAC_DEVICE};
    assert(!betty_usb_management(NULL,true));
    assert(betty_usb_management(&p,true));
    assert(!betty_usb_management(&p,false));
    p.limited=true;
    p.fpga=0xb900a005u;
    assert(betty_usb_management(&p,true));
    p.fpga=0xb800a005u;
    assert(!betty_usb_management(&p,true));
    p.limited=false;
    p.fpga=BETTY_POLICY_KEY|UAC_DEVICE;
    p.fpga|=POWER_ONLY;
    assert(!betty_usb_management(&p,true));
    p.fpga=BETTY_POLICY_KEY|UAC_DEVICE;
    p.mode=PHONE_AUDIO;
    assert(!betty_usb_management(&p,true));
    p.mode=COMPUTER_AUDIO;
    p.want_data=DFP;
    assert(!betty_usb_management(&p,true));
    puts("PASS 96 management cases, USB roles, debounce, stuck switch, wrap and 5/15 s release");
}
