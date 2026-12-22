// SPDX-License-Identifier: MIT
#include "supervisor.h"
#include <string.h>

bool fx_begin(struct fx_lease *l,struct fx_request q,uint32_t now,uint8_t tx[FX_QUERY])
{
    if (!l) return false;
    *l=(struct fx_lease){0};
    if (!fx_query(tx,q)) return false;
    l->pending=q;
    l->started=now;
    l->awaiting=true;
    return true;
}
bool fx_accept(struct fx_lease *l,const uint8_t *p,size_t n,uint32_t now,
               bool provisioned,unsigned ma)
{
    if (!l) return false;
    uint8_t tx[FX_QUERY];
    bool waiting=l->awaiting;
    l->awaiting=false;
    l->grant=(struct fx_grant){0};
    if (!waiting || !p || n!=FX_REPLY || !provisioned || ma>500 ||
        now-l->started>=FX_LEASE_MS || !fx_query(tx,l->pending) ||
        memcmp(tx,p,7) || p[9]!=fx_crc(p,9) || p[8]>FX_LEASE_MS || now-l->started>=p[8]) return false;
    l->lifetime=p[8];
    unsigned f=p[7];
    if (!(f&FX_ENUM) || (f&0xe0u) || (!(f&FX_AC) && !ma) ||
        ((f&FX_STREAM) && !l->pending.configuration)) return false;
    l->grant=(struct fx_grant){(f&FX_96)?96000:48000,(f&FX_TWELVE)?12:2,ma,
        !!(f&FX_AC),true,true,true,l->pending.configuration,!!(f&FX_STREAM)};
    return true;
}
bool fx_current(struct fx_lease *l,uint32_t now,uint32_t configuration,struct fx_grant *g)
{
    if (!g) return false;
    *g=(struct fx_grant){0};
    if (!l) return false;
    if (now-l->started>=l->lifetime || (l->grant.configuration && configuration!=l->grant.configuration))
        l->grant=(struct fx_grant){0};
    *g=l->grant;
    return g->power_valid;
}
