// SPDX-License-Identifier: MIT
#pragma once
#include <stdbool.h>
#include <stdint.h>

enum radio_phase { RADIO_OFF, RADIO_RESET, RADIO_BOOT, RADIO_MONITOR, RADIO_LOCKOUT };
struct radio_recovery {
    enum radio_phase phase;
    uint32_t since, last_progress, retries[3];
    uint8_t count;
    bool waiting;
};
struct radio_inputs {
    bool admitted, updating, retry, en_high, heartbeat_seen;
    uint32_t heartbeat_ms;
    bool wired_only;
};
// retry is a supervised one-shot. The uplink and client count are irrelevant.
enum radio_phase radio_decide(struct radio_recovery *r, uint32_t now, struct radio_inputs in);
