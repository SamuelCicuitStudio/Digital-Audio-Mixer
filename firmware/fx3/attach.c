// SPDX-License-Identifier: MIT
#include "attach.h"
#include "endpoints.h"

static bool qualified(const struct fx_grant *g)
{
    return g && g->power_valid && g->clock_locked && g->provisioned &&
           g->bus_ma<=500 && (g->self_powered || g->bus_ma);
}

bool fx_detach(struct fx_attachment *a)
{
    if (!a) return false;
    if (a->state==FX_OFF) return true;
    a->state=FX_CLEANUP;
    fx_uac_lost_clock(&a->audio);
    // Remove the host connection even if DMA cleanup needs a retry.
    if (!a->quiesced) a->quiesced=fx_device_quiesce();
    if (a->disconnect && fx_sdk_connect(false)) a->disconnect=false;
    if (!a->quiesced || a->disconnect || !fx_sdk_stop()) return false;
    *a=(struct fx_attachment){0};
    return true;
}

bool fx_attach(struct fx_attachment *a,const struct fx_identity *id,const struct fx_grant *g)
{
    if (!a || a->state!=FX_OFF || !qualified(g) || !fx_identity_valid(id) ||
        !fx_uac_init(&a->audio,g->channels,g->rate,true)) return false;
    if (!fx_sdk_start()) {
        fx_uac_lost_clock(&a->audio);
        return false;
    }
    a->state=FX_STARTED;
    a->profile=*g;
    a->profile.stream_valid=false; // Never inherit the previous USB session.
    if (betty_fx3_register(id,&a->audio,g->self_powered,g->bus_ma)) {
        a->disconnect=true;
        if (fx_sdk_connect(true)) {
            a->state=FX_CONNECTED;
            return true;
        }
    }
    fx_detach(a);
    return false;
}

bool fx_service(struct fx_attachment *a,const struct fx_grant *g)
{
    if (!a || a->state!=FX_CONNECTED) return false;
    const struct fx_grant *p=&a->profile;
    if (!qualified(g) || g->rate!=p->rate || g->channels!=p->channels ||
        g->self_powered!=p->self_powered || g->bus_ma!=p->bus_ma) {
        fx_detach(a);
        return false;
    }
    // Enumeration must work before the supervisor has observed HS/SS.
    // Revoke an established lease by disconnecting and flushing the session.
    if (!g->stream_valid || !g->configuration || g->configuration!=fx_device_configuration(0)) {
        if (a->profile.stream_valid) fx_detach(a);
        return false;
    }
    a->profile.stream_valid=true;
    if (!fx_device_reconcile(&a->audio,g->configuration)) return false;
    return fx_device_poll();
}
