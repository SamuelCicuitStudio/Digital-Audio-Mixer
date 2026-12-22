// SPDX-License-Identifier: MIT
#ifndef BETTY_FX3_BRIDGE_H
#define BETTY_FX3_BRIDGE_H
#include "period.h"

enum fx_path { FX_RX, FX_TX };
struct fx_dma {
    bool (*load)(void);
    bool (*create)(enum fx_path path,unsigned size,unsigned count);
    bool (*arm)(enum fx_path path);
    bool (*start)(void);
    bool (*buffer)(enum fx_path path,uint8_t **data,unsigned *bytes);
    bool (*finish)(enum fx_path path,unsigned bytes);
    void (*halt)(void);
    bool (*close)(enum fx_path path);
    bool (*unload)(void);
};
struct fx_bridge {
    const struct fx_dma *dma;
    struct fx_audio *audio;
    struct fx_stream configured;
    struct fx_period period;
    uint8_t capture[FX_MAX_PACKET],playback[FX_MAX_PACKET];
    unsigned allocated;
    bool active;
};
/* Single worker, zero-initialized storage. Stop before changing rate or
   ownership. Never call from a USB setup or DMA interrupt. */
bool fx_bridge_open(struct fx_bridge *b,struct fx_audio *a,const struct fx_dma *dma);
bool fx_bridge_close(struct fx_bridge *b);
/* The caller supplies the observed frame count at the USB service boundary.
   Never infer it from USB OUT bytes or from the nominal mixer rate. */
bool fx_bridge_run(struct fx_bridge *b,uint32_t interval,unsigned frames,
                   const uint8_t *out,size_t count,uint8_t *in,size_t room,
                   struct fx_result *result);
#endif
