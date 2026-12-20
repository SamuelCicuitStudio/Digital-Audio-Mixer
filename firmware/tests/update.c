// SPDX-License-Identifier: MIT
#include "../stm32/Policy/update.h"
#include <assert.h>
#include <stdio.h>

int main(void)
{
    const struct release current={{1,1,1},{0},12,ALL_TARGETS};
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
        for (unsigned i=0;i<3;i++) if (mask&(1u<<i)) {
            next.version[i]=2;
            next.size[i]=256;
        }
        if (mask & RADIO) {
            next.size[2]=0x1e0001u;
            assert(!begin_update(&u,source,&next,&current,&e));
            next.size[2]=256;
        }
        next.board_id=42; assert(!begin_update(&u,source,&next,&current,&e));
        next.board_id=12;
        e.stable_ac=false; assert(!begin_update(&u,source,&next,&current,&e));
        e.stable_ac=true;
        assert(begin_update(&u,source,&next,&current,&e));
        assert(!accept_extent(&u,3,0,1));
        for (unsigned i=0;i<3;i++) if (mask&(1u<<i)) {
            assert(!accept_extent(&u,i,0,UINT32_MAX));
            assert(accept_extent(&u,i,0,128) && u.phase==STAGING);
            assert(!accept_extent(&u,i,0,128));
            assert(accept_extent(&u,i,128,128));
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
        e.admin=false; e.healthy=FABRIC;
        advance_update(&u,&e); assert(u.phase==TRIAL);
        invalid=u;
        e.trial_timed_out=true;
        advance_update(&invalid,&e); assert(invalid.phase==RESTORE);
        e.trial_timed_out=false; e.healthy=ALL_TARGETS;
        advance_update(&u,&e); assert(u.phase==COMMIT);
    }
    puts("PASS update policy, three transports x seven subsets, wrong board, stale, tamper, gaps, approval and trial failure");
    return 0;
}
