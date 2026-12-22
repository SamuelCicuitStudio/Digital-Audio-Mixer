// SPDX-License-Identifier: MIT
#pragma once
#include "../../../protocol/fx_supervisor.h"
#include "../Policy/power_policy.h"
#include "../Drivers/FPGA/live_spi.h"

struct fx_usb_observation {
    struct fx_request request;
    uint32_t received_ms;
};
// Only the COMPUTER enumeration fields come from FX3. Power and role evidence
// must be sampled independently by the supervisor.
struct fx_request fx_observe_computer(struct snapshot *, const struct fx_usb_observation *, uint32_t now);

struct fx_decision {
    struct plan plan;
    struct betty_live_snapshot fpga;
    struct fx_request observed;
    uint32_t sampled_ms;
    unsigned channels;
    bool qualified, ac;
};
bool fx_answer(const struct fx_decision *,uint32_t now,const uint8_t *query,
               size_t size,uint8_t reply[FX_REPLY]);
