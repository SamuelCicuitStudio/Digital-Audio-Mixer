// SPDX-License-Identifier: MIT
#include "../Policy/update.h"
#include <assert.h>
#include <stdio.h>

int main(void)
{
    const struct release current={{1,1,1,1},{0},12,ALL_TARGETS};
    const struct evidence approved={
        .admin=true,.stable_ac=true,.stopped=true,.isolated=true,.local_unit=true,
        .trusted_manifest=true,.image_hashes=true,.compatible_set=true,
        .confirmed_by_operator=true,.rollback_ready=true,.persisted_trial=true,
        .healthy=ALL_TARGETS
    };
    for (int source=LOCAL_UPLOAD;source<=STATION_FETCH;source++)
    for (int mask=1;mask<=ALL_TARGETS;mask++) {
        struct release next=current;
        next.targets=mask;
        struct update u={0};
        struct evidence e=approved;
        assert(!begin_update(&u,source,&next,&current,&e));
        for (unsigned i=0;i<BETTY_TARGET_COUNT;i++) if (mask&(1u<<i)) {
            next.version[i]=2;
            next.size[i]=256;
        }
        if (mask & RADIO) {
            assert(!begin_update(&u,source,&next,&current,&e)); // no UI
            next.size[RADIO_WEB]=BETTY_WEB_SLOT-1;
            assert(!begin_update(&u,source,&next,&current,&e));
            next.size[RADIO_WEB]=BETTY_WEB_SLOT;
            next.size[RADIO_IMAGE]=BETTY_RADIO_SLOT+1;
            assert(!begin_update(&u,source,&next,&current,&e));
            next.size[RADIO_IMAGE]=256;
        }
        if (mask & FX3_BRIDGE) {
            assert(!begin_update(&u,source,&next,&current,&e));
            e.fx3_recovery_ready=true;
            next.size[FX3_IMAGE]=BETTY_FX3_SLOT+1;
            assert(!begin_update(&u,source,&next,&current,&e));
            next.size[FX3_IMAGE]=256;
        }
        next.board_id=42; assert(!begin_update(&u,source,&next,&current,&e));
        next.board_id=12;
        e.stable_ac=false; assert(!begin_update(&u,source,&next,&current,&e));
        e.stable_ac=true;
        assert(begin_update(&u,source,&next,&current,&e));
        assert(!accept_extent(&u,EXTENT_COUNT,0,1));
        if (!(mask & RADIO)) assert(!accept_extent(&u,RADIO_WEB,0,1));
        for (unsigned i=0;i<BETTY_TARGET_COUNT;i++) if (mask&(1u<<i)) {
            assert(!accept_extent(&u,i,0,UINT32_MAX));
            assert(accept_extent(&u,i,0,128) && u.phase==STAGING);
            assert(!accept_extent(&u,i,0,128));
            assert(accept_extent(&u,i,128,128));
        }
        if (mask & RADIO) {
            assert(u.phase==STAGING);
            assert(!accept_extent(&u,RADIO_WEB,0,BETTY_WEB_SLOT+1));
            assert(!accept_extent(&u,RADIO_WEB,1,1));
            assert(accept_extent(&u,RADIO_WEB,0,BETTY_WEB_SLOT-1));
            assert(u.phase==STAGING);
            assert(!accept_extent(&u,RADIO_WEB,0,1));
            assert(accept_extent(&u,RADIO_WEB,BETTY_WEB_SLOT-1,1));
        }
        assert(u.phase==VERIFY);
        struct update invalid=u;
        e.image_hashes=false;
        advance_update(&invalid,&e);
        assert(invalid.phase==IDLE_UPDATE);
        e.image_hashes=true;
        advance_update(&u,&e);
        assert(u.phase==REVIEW);
        e.confirmed_by_operator=false;
        advance_update(&u,&e); assert(u.phase==REVIEW);
        e.confirmed_by_operator=true;
        advance_update(&u,&e); assert(u.phase==TRIAL);
        if (mask & FX3_BRIDGE) {
            invalid=u;
            e.fx3_recovery_ready=false;
            advance_update(&invalid,&e); assert(invalid.phase==RESTORE);
            e.fx3_recovery_ready=true;
        }
        e.admin=false; e.healthy=FABRIC;
        advance_update(&u,&e); assert(u.phase==TRIAL);
        invalid=u;
        e.trial_timed_out=true;
        advance_update(&invalid,&e); assert(invalid.phase==RESTORE);
        e.trial_timed_out=false; e.healthy=ALL_TARGETS;
        advance_update(&u,&e); assert(u.phase==COMMIT);
    }
    puts("PASS update policy, three transports x fifteen subsets, FX3 recovery, wrong board, stale, tamper, gaps, approval and trial failure");
    return 0;
}
