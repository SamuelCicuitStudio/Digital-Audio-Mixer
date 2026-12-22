// SPDX-License-Identifier: MIT
#ifndef BETTY_FX3_PERIOD_H
#define BETTY_FX3_PERIOD_H
#include "uac2.h"

/* One serialized owner, with four distinct caller-owned DMA buffers.
   Call fx_period_reset after flushing on disconnect or format changes. */
struct fx_period {
    uint8_t feedback[4];
    unsigned until_feedback;
    uint32_t underruns;
    bool playing;
};
struct fx_buffers {
    const uint8_t *from_fpga, *from_pc;
    size_t fpga_bytes, pc_bytes;
    uint8_t *to_fpga, *to_pc;
    size_t fpga_capacity, pc_capacity;
};
struct fx_result {
    size_t playback_bytes, capture_bytes;
    uint8_t feedback[4];
    bool send_feedback, inserted_silence;
};
void fx_period_reset(struct fx_period *state);
/* True permits submission of the returned lengths only. On false discard
   the interval, deassert ONLINE and flush both directions before restart. */
bool fx_period_service(struct fx_period *state, struct fx_audio *audio,
                       uint32_t interval, const struct fx_buffers *io,
                       struct fx_result *result);
#endif
