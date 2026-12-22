// SPDX-License-Identifier: MIT
#include "fx_supervisor_service.h"
#include "../Policy/computer_audio.h"
#include <string.h>

struct fx_request fx_observe_computer(struct snapshot *inputs, const struct fx_usb_observation *last,
                                      uint32_t now)
{
    struct fx_request q = {0};
    if (last && now - last->received_ms < FX_LEASE_MS && fx_request_valid(last->request))
        q = last->request;
    inputs->enumerated = q.configuration != 0;
    inputs->high_speed = q.speed == FX_HIGH || q.speed == FX_SUPER;
    return q;
}

bool fx_answer(const struct fx_decision *d,uint32_t now,const uint8_t *query,
               size_t size,uint8_t reply[FX_REPLY])
{
    struct fx_request q;
    if (!reply || !fx_parse_query(query,size,&q)) return false;
    unsigned flags=0;
    // RUN[2] is the mixer clock lock. RUN[5] depends on FX_ONLINE and
    // cannot be required to start GPIF. RUN[1] is the transport request.
    if (d) {
        const struct computer_evidence e = {
            .core=d->fpga.power_lease, .limited=d->fpga.limited_lease,
            .qualified=d->qualified, .fresh=now-d->sampled_ms<FX_LEASE_MS,
            .ac=d->ac, .channels=d->channels, .mixer_ready=(d->fpga.run&5u)==5u,
            .transport_requested=(d->fpga.run&2u)!=0,
            .configuration_matches=q.configuration && q.configuration==d->observed.configuration &&
                                   q.speed==d->observed.speed
        };
        enum computer_permission permission=computer_admit(&d->plan,&e);
        if (permission!=COMPUTER_DENY)
            flags=FX_ENUM | (d->ac ? FX_AC : 0) | (d->channels==12 ? FX_TWELVE : 0) |
                  ((d->fpga.run&128u) ? FX_96 : 0);
        if (permission==COMPUTER_STREAM) flags|=FX_STREAM;
    }
    memcpy(reply,query,7);
    reply[7]=(uint8_t)flags;
    reply[8]=flags ? (uint8_t)(FX_LEASE_MS-(now-d->sampled_ms)) : 0;
    reply[9]=fx_crc(reply,9);
    return true;
}
