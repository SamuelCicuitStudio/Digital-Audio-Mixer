// SPDX-License-Identifier: MIT
#include "../Policy/radio_recovery.h"
#include <assert.h>

int main(void)
{
    struct radio_recovery r = {0};
    struct radio_inputs i = {0};
    uint32_t t = UINT32_MAX - 10;
    assert(radio_decide(&r, t, i) == RADIO_OFF);
    i.admitted = true;
    assert(radio_decide(&r, t, i) == RADIO_RESET);
    assert(radio_decide(&r, t+19, i) == RADIO_RESET);
    assert(radio_decide(&r, t+20, i) == RADIO_BOOT);
    i.en_high = true;
    assert(radio_decide(&r, t+1019, i) == RADIO_BOOT);
    assert(radio_decide(&r, t+1020, i) == RADIO_MONITOR);
    i.heartbeat_seen = true;
    i.heartbeat_ms = t+1500;
    assert(radio_decide(&r, t+1501, i) == RADIO_MONITOR);
    assert(radio_decide(&r, t+2749, i) == RADIO_MONITOR);
    i.updating = true;
    assert(radio_decide(&r, t+5000, i) == RADIO_MONITOR);
    i.updating = false;
    assert(radio_decide(&r, t+6249, i) == RADIO_MONITOR);
    assert(radio_decide(&r, t+6250, i) == RADIO_RESET);
    i.en_high = i.heartbeat_seen = false;
    t += 6250;
    for (unsigned j = 1; j <= 3; ++j) {
        assert(r.count == j);
        assert(radio_decide(&r, t+20, i) == RADIO_BOOT);
        assert(radio_decide(&r, t+1520, i) == (j == 3 ? RADIO_LOCKOUT : RADIO_RESET));
        t += 1520;
    }
    i.retry = true;
    assert(radio_decide(&r, t+1, i) == RADIO_LOCKOUT);
    i.retry = false;
    assert(radio_decide(&r, t+60000, i) == RADIO_LOCKOUT);
    i.retry = true;
    assert(radio_decide(&r, t+60001, i) == RADIO_RESET);
    i.admitted = false;
    assert(radio_decide(&r, t+60002, i) == RADIO_OFF);
    i.admitted = i.en_high = true;
    assert(radio_decide(&r, t+60003, i) == RADIO_RESET);
    assert(radio_decide(&r, t+60103, i) == RADIO_LOCKOUT);
    i.wired_only = true;
    assert(radio_decide(&r, t+130000, i) == RADIO_LOCKOUT);
    r = (struct radio_recovery){.phase = RADIO_MONITOR};
    assert(radio_decide(&r, 0, i) == RADIO_OFF);
    assert(radio_decide(&r, 60001, i) == RADIO_OFF);
    assert(r.count == 0);
    i.wired_only = false;
    i.admitted = false;
    assert(radio_decide(&r, 60002, i) == RADIO_OFF);
    i.admitted = true;
    assert(radio_decide(&r, 60003, i) == RADIO_RESET);
}
