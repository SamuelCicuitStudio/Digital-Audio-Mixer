// SPDX-License-Identifier: MIT
#pragma once
#include "descriptors.h"

struct fx_grant {
    unsigned rate, channels, bus_ma;
    bool self_powered, power_valid, clock_locked, provisioned;
    uint32_t configuration; // Echo of the currently configured bus epoch. Zero denies.
    bool stream_valid; // Separate, current supervisor and FPGA authorization.
};
enum fx_state { FX_OFF, FX_STARTED, FX_CONNECTED, FX_CLEANUP };
struct fx_attachment {
    enum fx_state state;
    struct fx_audio audio;
    struct fx_grant profile;
    bool disconnect, quiesced;
};
// Single worker, zero-initialized persistent storage. Retry failed stop before reuse.
bool fx_attach(struct fx_attachment *,const struct fx_identity *,const struct fx_grant *);
bool fx_detach(struct fx_attachment *);
bool fx_service(struct fx_attachment *,const struct fx_grant *);

// Target adapter. Tests substitute the SDK boundary only.
bool fx_sdk_start(void);
bool fx_sdk_connect(bool enable);
bool fx_sdk_stop(void);
bool betty_fx3_register(const struct fx_identity *,struct fx_audio *,bool,unsigned);
