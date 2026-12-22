// SPDX-License-Identifier: MIT
#include "bridge.h"
#include <string.h>

bool fx_bridge_close(struct fx_bridge *b)
{
    if (!b) return false;
    if (!b->dma) return true;
    b->active=false;
    b->dma->halt();
    fx_uac_lost_clock(b->audio);
    fx_period_reset(&b->period);
    // Retain ownership on failed teardown. Never reuse a live SDK handle.
    for (int p=FX_TX;p>=FX_RX;p--)
        if ((b->allocated & (1u<<p)) && b->dma->close((enum fx_path)p))
            b->allocated &= ~(1u<<p);
    if (b->allocated || !b->dma->unload()) return false;
    memset(b,0,sizeof *b);
    return true;
}

bool fx_bridge_open(struct fx_bridge *b,struct fx_audio *a,const struct fx_dma *d)
{
    if (!b || b->dma || !a || !a->locked || !a->pcm.rate ||
        a->pcm.rate!=a->rate || !d || !d->load || !d->create || !d->arm ||
        !d->start || !d->buffer || !d->finish || !d->halt || !d->close ||
        !d->unload) return false;
    struct fx_stream config={0};
    if (!fx_open(&config,a->rate,a->channels,a->pcm.capture_mask,a->pcm.playback_mask) ||
        config.channels!=a->pcm.channels) return false;
    if (!d->load()) {
        fx_uac_lost_clock(a);
        return false;
    }
    b->dma=d;
    b->audio=a;
    b->configured=config;
    fx_period_reset(&b->period);
    // A full capture buffer marks exactly one mixer frame. TX uses variable
    // length USB intervals and commits only the occupied whole frames.
    if (!d->create(FX_RX,FX_FRAME_BYTES,32)) goto fail;
    b->allocated=1;
    if (!d->create(FX_TX,FX_MAX_PACKET,4)) goto fail;
    b->allocated=3;
    if (!d->arm(FX_RX) || !d->arm(FX_TX) || !d->start()) goto fail;
    b->active=true;
    return true;
fail:
    fx_bridge_close(b);
    return false;
}

bool fx_bridge_run(struct fx_bridge *b,uint32_t interval,unsigned frames,
                   const uint8_t *out,size_t count,uint8_t *in,size_t room,
                   struct fx_result *result)
{
    if (result) *result=(struct fx_result){0};
    if (!b || !b->active) return false;
    const struct fx_stream *s=&b->configured;
    if (b->audio->rate!=s->rate || b->audio->channels!=s->channels ||
        b->audio->pcm.rate!=s->rate || b->audio->pcm.channels!=s->channels ||
        b->audio->pcm.capture_mask!=s->capture_mask ||
        b->audio->pcm.playback_mask!=s->playback_mask) goto fail;
    unsigned nominal=s->rate/8000;
    if (!result || !b->audio->locked || frames<nominal-1 || frames>nominal+1 ||
        frames>FX_MAX_PACKET/FX_FRAME_BYTES) goto fail;
    const struct fx_dma *d=b->dma;
    for (unsigned f=0;f<frames;f++) {
        uint8_t *ptr=NULL;
        unsigned bytes=0;
        if (!d->buffer(FX_RX,&ptr,&bytes) || !ptr || bytes!=FX_FRAME_BYTES) goto fail;
        memcpy(b->capture+f*FX_FRAME_BYTES,ptr,bytes);
        if (!d->finish(FX_RX,bytes)) goto fail;
    }
    struct fx_buffers io={b->capture,out,frames*FX_FRAME_BYTES,count,
                          b->playback,in,sizeof b->playback,room};
    struct fx_result next;
    if (!fx_period_service(&b->period,b->audio,interval,&io,&next)) goto fail;
    if (next.playback_bytes) {
        uint8_t *ptr=NULL;
        unsigned size=0;
        if (!d->buffer(FX_TX,&ptr,&size) || !ptr || size<next.playback_bytes) goto fail;
        memcpy(ptr,b->playback,next.playback_bytes);
        if (!d->finish(FX_TX,next.playback_bytes)) goto fail;
    }
    *result=next;
    return true;
fail:
    fx_bridge_close(b);
    return false;
}
