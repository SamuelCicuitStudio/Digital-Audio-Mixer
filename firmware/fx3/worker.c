// SPDX-License-Identifier: MIT
#include "worker.h"

// Keep the last validated lease during a refresh, never beyond its deadline.
bool fx_worker_request(struct fx_runtime *w,uint32_t now,uint32_t token,
                       unsigned speed,struct fx_request *q)
{
    if (!w || !q || w->pending || speed>FX_SUPER || !!speed!=!!token ||
        (w->sequence && now-w->last_query<8u)) return false;
    if (++w->sequence==0) ++w->sequence;
    *q=(struct fx_request){token,w->sequence,(uint8_t)speed};
    w->last_query=now;
    w->pending=true;
    return true;
}

bool fx_worker_step(struct fx_runtime *w,const struct fx_board *board,uint32_t now,
                    uint32_t token,const struct fx_lease *response)
{
    if (!w) return false;
    if (!board || !board->vbus_present || !board->vbus_present() ||
        !fx_identity_valid(&board->id)) {
        w->pending=false;
        w->current=(struct fx_lease){.lifetime=0};
        fx_detach(&w->port);
        return false;
    }
    if (response) {
        if (w->pending && response->pending.sequence==w->sequence &&
            now-w->last_query<FX_LEASE_MS && !response->awaiting)
            w->current=*response;
        else w->current=(struct fx_lease){.lifetime=0};
        w->pending=false;
    }
    struct fx_grant g;
    if (w->port.state==FX_CLEANUP ||
        !fx_current(&w->current,now,token,&g) || g.bus_ma!=board->descriptor_ma) {
        w->current=(struct fx_lease){.lifetime=0};
        fx_detach(&w->port);
        return false;
    }
    if (w->port.state==FX_OFF) {
        // Only a fresh, pre-enumeration response can open a new session.
        if (!response || token || g.configuration || g.stream_valid) return false;
        return fx_attach(&w->port,&board->id,&g);
    }
    return fx_service(&w->port,&g);
}
