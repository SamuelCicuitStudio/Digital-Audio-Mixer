// SPDX-License-Identifier: MIT
#include "fx_supervisor_service.h"
#include <string.h>

bool fx_answer(const struct fx_decision *d,uint32_t now,const uint8_t *query,
               size_t size,uint8_t reply[FX_REPLY])
{
    struct fx_request q;
    if (!reply || !fx_parse_query(query,size,&q)) return false;
    unsigned flags=0;
    // RUN[2] is the mixer clock lock. RUN[5] depends on FX_ONLINE and
    // cannot be required to start GPIF. RUN[1] is the transport request.
    if (d && d->qualified && now-d->sampled_ms<FX_LEASE_MS &&
        d->plan.computer_attach && (d->fpga.run&5u)==5u &&
        (d->channels==2 || d->channels==12) &&
        betty_grant_matches(&d->plan,d->fpga.power_lease,d->fpga.limited_lease) &&
        d->ac==!!(d->fpga.power_lease&LOCAL_AC)) {
        flags=FX_ENUM | (d->ac ? FX_AC : 0) | (d->channels==12 ? FX_TWELVE : 0) |
              ((d->fpga.run&128u) ? FX_96 : 0);
        if (q.configuration && q.configuration==d->observed.configuration &&
            q.speed==d->observed.speed && d->plan.mode==COMPUTER_AUDIO &&
            (d->fpga.power_lease&UAC_DEVICE) && (d->fpga.run&2u))
            flags|=FX_STREAM;
    }
    memcpy(reply,query,7);
    reply[7]=(uint8_t)flags;
    reply[8]=flags ? (uint8_t)(FX_LEASE_MS-(now-d->sampled_ms)) : 0;
    reply[9]=fx_crc(reply,9);
    return true;
}
