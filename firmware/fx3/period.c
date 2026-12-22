// SPDX-License-Identifier: MIT
#include "period.h"
#include <string.h>

void fx_period_reset(struct fx_period *state)
{
    if (state) memset(state,0,sizeof *state);
}

bool fx_period_service(struct fx_period *state, struct fx_audio *audio,
                       uint32_t interval, const struct fx_buffers *io,
                       struct fx_result *result)
{
    struct fx_result next={0};
    if (result) *result=next;
    if (!state || !audio || !result || !io || !audio->pcm.rate) goto fault;
    const struct fx_stream *s=&audio->pcm;
    if (!s->playback_mask && io->pc_bytes) goto fault;
    if (s->playback_mask && !state->playing) {
        // Provide a nominal value immediately, even before the first
        // complete 128-interval measurement window.
        if (!fx_uac_feedback(audio,s->rate,8000,state->feedback)) goto fault;
        state->until_feedback=0;
    }
    state->playing=s->playback_mask!=0;
    if (fx_uac_observe(audio,interval,io->from_fpga,io->fpga_bytes,
                       state->feedback)==FX_DISCONTINUITY) goto fault;
    if (s->capture_mask) {
        next.capture_bytes=fx_capture(s,io->to_pc,io->pc_capacity,
                                      io->from_fpga,io->fpga_bytes);
        if (!next.capture_bytes) goto fault;
    }
    if (state->playing) {
        if (io->pc_bytes) {
            next.playback_bytes=fx_play(s,io->to_fpga,io->fpga_capacity,
                                        io->from_pc,io->pc_bytes);
            if (!next.playback_bytes) goto fault;
        } else {
            // A missing OUT packet consumes time. Preserve stream ownership
            // and match this interval's observed mixer frame count.
            if (!io->to_fpga || io->fpga_capacity<io->fpga_bytes) goto fault;
            memset(io->to_fpga,0,io->fpga_bytes);
            next.playback_bytes=io->fpga_bytes;
            next.inserted_silence=true;
            if (state->underruns!=UINT32_MAX) ++state->underruns;
        }
        // Feedback endpoint bInterval=4, once per eight microframes.
        if (!state->until_feedback) {
            memcpy(next.feedback,state->feedback,sizeof next.feedback);
            next.send_feedback=true;
            state->until_feedback=8;
        }
        --state->until_feedback;
    }
    *result=next;
    return true;
fault:
    fx_uac_lost_clock(audio);
    fx_period_reset(state);
    return false;
}
