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
            struct radio_mode mode = {0};
            bool allowed = mask == 15 && path == LINK_ETHERNET;
            assert(betty_set_wired_only(&mode, &s, true) == allowed);
            assert(mode.wired_only == allowed);
            mode.wired_only = true;
            assert(betty_set_wired_only(&mode, &s, false) == allowed);
            assert(mode.wired_only != allowed);
            mode.wired_only = mode.updating = true;
            assert(!betty_set_wired_only(&mode, &s, false));
            assert(!betty_physical_recovery(&mode, SETUP_HOTSPOT));
            mode.updating = false;
            assert(!betty_physical_recovery(&mode, SETUP_NONE));
            assert(mode.wired_only);
            assert(betty_physical_recovery(&mode, SETUP_HOTSPOT));
            assert(!mode.wired_only);
            mode.wired_only = true;
            assert(betty_physical_recovery(&mode, SETUP_NETWORK_DEFAULTS));
            assert(!mode.wired_only);
            assert(betty_allow_wired_only(&s)==
                   (mask==15 && path==LINK_ETHERNET));
        }
    puts("PASS Ethernet-only wired recovery, denied unknown paths, debounce and 5/15 s release");
}
