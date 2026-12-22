// SPDX-License-Identifier: MIT
#ifndef BETTY_FX3_LINK_H
#define BETTY_FX3_LINK_H
#include "bridge.h"

enum fx_endpoint { FX_OUT, FX_IN, FX_FB, FX_ENDPOINT_COUNT };
struct fx_usb_io {
    bool (*enable)(enum fx_endpoint ep,unsigned max_packet);
    bool (*disable)(enum fx_endpoint ep);
    bool (*receive)(uint8_t *packet,unsigned capacity,unsigned *size);
    bool (*send)(enum fx_endpoint ep,const uint8_t *packet,unsigned bytes);
};
struct fx_link {
    struct fx_bridge bridge;
    const struct fx_usb_io *io;
    unsigned endpoints;
    uint8_t out[FX_MAX_PACKET],in[FX_MAX_PACKET];
};
/* Serialized worker only. Reconcile the entire selected interface set before
   the next service interval. A failed teardown must be retried before reuse. */
bool fx_link_start(struct fx_link *link,struct fx_audio *audio,const struct fx_dma *dma,
                   const struct fx_usb_io *io);
bool fx_link_stop(struct fx_link *link);
bool fx_link_period(struct fx_link *link,uint32_t interval,unsigned frames);
struct fx_boundary {
    uint32_t bytes,interval;
    bool primed;
};
/* Snapshot the completed PIB capture bytes at SOF/ITP. First sample discards
   the leading partial interval. Subsequent samples feed one complete period. */
bool fx_link_boundary(struct fx_link *link,struct fx_boundary *cursor,
                      uint32_t interval,uint32_t completed);

enum fx_event { FX_RESET, FX_CONFIGURE, FX_INTERFACE, FX_SUSPEND, FX_RESUME };
/* One aligned word written by the serialized USB event callback. High
   bits distinguish detach/reconnect even if the new selection is identical. */
uint32_t fx_select(uint32_t previous,enum fx_event event,uint16_t data);
struct fx_session {
    struct fx_link link;
    uint32_t applied;
    bool fault;
};
bool fx_reconcile(struct fx_session *s,struct fx_audio *audio,uint32_t selection,
                  bool granted,const struct fx_dma *dma,const struct fx_usb_io *io);
#endif
