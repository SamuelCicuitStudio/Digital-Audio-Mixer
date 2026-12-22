// SPDX-License-Identifier: MIT
#pragma once
#include "supervisor.h"

struct fx_board {
    struct fx_identity id;
    unsigned descriptor_ma;
    bool (*vbus_present)(void);
};
struct fx_runtime {
    struct fx_attachment port;
    struct fx_lease current;
    struct fx_request outstanding;
    uint32_t last_query;
    uint16_t sequence;
    bool pending;
};
bool fx_worker_request(struct fx_runtime *,uint32_t now,uint32_t token,
                       unsigned speed,struct fx_request *);
bool fx_worker_step(struct fx_runtime *,const struct fx_board *,uint32_t now,
                    uint32_t token,const struct fx_lease *response);
bool fx_board_read(struct fx_board *);
bool fx_workers_start(const struct fx_board *);
void fx_worker_notify(void);
