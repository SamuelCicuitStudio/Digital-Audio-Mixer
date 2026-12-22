// SPDX-License-Identifier: MIT
#pragma once
#include "attach.h"
#include "../../protocol/fx_supervisor.h"

struct fx_lease {
    struct fx_grant grant;
    uint32_t started;
    struct fx_request pending;
    uint8_t lifetime;
    bool awaiting;
};
bool fx_begin(struct fx_lease *,struct fx_request,uint32_t now,uint8_t tx[FX_QUERY]);
bool fx_accept(struct fx_lease *,const uint8_t *,size_t,uint32_t now,
               bool provisioned,unsigned descriptor_ma);
bool fx_current(struct fx_lease *,uint32_t now,uint32_t configuration,struct fx_grant *);
bool fx_bus_start(void);
bool fx_bus_exchange(struct fx_lease *,struct fx_request,bool provisioned,unsigned ma);
