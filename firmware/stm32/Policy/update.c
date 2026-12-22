// SPDX-License-Identifier: MIT
#include "update.h"

// Decision logic only. No signature verifier or flash driver is connected.
// Never populate evidence from the upload request or from the radio.
static bool safe(const struct evidence *e)
{
    return e->stable_ac && e->stopped && e->isolated && e->local_unit;
}

bool begin_update(struct update *u, enum transport source, const struct release *r,
                  const struct release *current, const struct evidence *e)
{
    static const uint32_t capacity[BETTY_TARGET_COUNT]={8u<<20,12u<<20,BETTY_RADIO_SLOT,BETTY_FX3_SLOT};
    if (u->phase!=IDLE_UPDATE || !safe(e) || !e->admin ||
        (source!=USB_DRIVE && source!=LOCAL_UPLOAD && source!=STATION_FETCH) ||
        !r->board_id || r->board_id!=current->board_id ||
        !r->targets || (r->targets&~ALL_TARGETS)) return false;
    if ((r->targets & FX3_BRIDGE) && !e->fx3_recovery_ready) return false;
    for (unsigned i=0;i<BETTY_TARGET_COUNT;i++) {
        if (r->targets&(1u<<i)) {
            if (!r->size[i] || r->size[i]>capacity[i] || r->version[i]<=current->version[i])
                return false;
        } else if (r->size[i] || r->version[i]!=current->version[i]) return false;
    }
    if (r->size[RADIO_WEB] != ((r->targets & RADIO) ? BETTY_WEB_SLOT : 0u))
        return false;
    *u=(struct update){.phase=STAGING,.source=source,.candidate=*r};
    return true;
}

// Acknowledge a chunk only after a successful bounded write to the inactive bank.
bool accept_extent(struct update *u, unsigned index, uint32_t offset, uint32_t bytes)
{
    if (u->phase!=STAGING || index>=EXTENT_COUNT || !bytes || offset!=u->received[index] ||
        offset>u->candidate.size[index] || bytes>u->candidate.size[index]-offset) return false;
    u->received[index]+=bytes;
    for (unsigned i=0;i<EXTENT_COUNT;i++)
        if (u->received[i]!=u->candidate.size[i]) return true;
    u->phase=VERIFY;
    return true;
}

void advance_update(struct update *u, const struct evidence *e)
{
    bool bridge_ready=!(u->candidate.targets & FX3_BRIDGE) || e->fx3_recovery_ready;
    bool verified=e->trusted_manifest && e->image_hashes && e->compatible_set;
    if (u->phase==TRIAL) {
        // The AP may drop while the radio reboots. A working browser is
        // intentionally not a trial dependency. Require the entire set.
        if (!bridge_ready || !safe(e) || !verified || !e->persisted_trial || e->trial_timed_out)
            u->phase=RESTORE;
        else if (e->healthy==ALL_TARGETS) u->phase=COMMIT;
    } else if (u->phase==STAGING || u->phase==VERIFY || u->phase==REVIEW) {
        if (!bridge_ready || !safe(e) || !e->admin || (u->phase!=STAGING && !verified))
            *u=(struct update){0};
        else if (u->phase==VERIFY) u->phase=REVIEW;
        else if (u->phase==REVIEW && e->confirmed_by_operator && e->rollback_ready &&
                 e->persisted_trial) u->phase=TRIAL;
    }
}
