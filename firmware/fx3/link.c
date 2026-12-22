// SPDX-License-Identifier: MIT
#include "link.h"
#include <string.h>

enum { PLAY=1, CAP=2, CONFIGURED=4, SUSPENDED=8 };
uint32_t fx_select(uint32_t previous,enum fx_event event,uint16_t data)
{
    unsigned flags=previous&15u;
    switch (event) {
    case FX_CONFIGURE:
        flags=data==1 ? CONFIGURED : 0;
        break;
    case FX_INTERFACE: {
        unsigned iface=data>>8, alt=data&255u;
        if (data==0) return previous; // AudioControl alternate zero
        if (!(flags&CONFIGURED) || alt>1 || (iface!=FX_PLAY_IF && iface!=FX_CAPTURE_IF)) {
            flags=0;
            break;
        }
        unsigned bit=iface==FX_PLAY_IF ? PLAY : CAP;
        flags=alt ? flags|bit : flags&~bit;
        break;
    }
    case FX_SUSPEND: flags|=SUSPENDED; break;
    case FX_RESUME: flags&=~SUSPENDED; break;
    default: flags=0; break;
    }
    return ((previous+16u)&~15u)|flags;
}

bool fx_reconcile(struct fx_session *s,struct fx_audio *a,uint32_t selection,
                  bool granted,const struct fx_dma *dma,const struct fx_usb_io *io)
{
    if (!s) return false;
    // A running session owns its audio context and both transport tables.
    // Losing any of them requires teardown through the original callbacks.
    if (!a || !dma || !io || (s->link.bridge.active &&
        (s->link.bridge.audio!=a || s->link.bridge.dma!=dma || s->link.io!=io))) {
        s->fault=true;
        s->applied=selection;
        fx_link_stop(&s->link);
        if (a) fx_uac_lost_clock(a);
        return false;
    }
    bool requested=(selection&(CONFIGURED|SUSPENDED))==CONFIGURED && (selection&(PLAY|CAP));
    if (s->applied==selection && granted && a->locked && s->link.bridge.active)
        return true;
    if (!fx_link_stop(&s->link)) {
        s->fault=true;
        return false;
    }
    if (selection!=s->applied) s->fault=false;
    s->applied=selection;
    if (!granted || s->fault) {
        fx_uac_lost_clock(a);
        return false;
    }
    // Grant includes fresh hardware lock at the boot rate and empty FIFOs.
    // Hosts may check validity before selecting a streaming alternate.
    a->locked=true;
    if (!requested) return false;
    if (!fx_uac_alt(a,FX_PLAY_IF,(selection&PLAY)!=0) ||
        !fx_uac_alt(a,FX_CAPTURE_IF,(selection&CAP)!=0) ||
        !fx_link_start(&s->link,a,dma,io)) {
        s->fault=true;
        fx_uac_lost_clock(a);
        return false;
    }
    return true;
}

bool fx_link_stop(struct fx_link *l)
{
    if (!l) return false;
    bool stopped=fx_bridge_close(&l->bridge);
    for (int i=FX_ENDPOINT_COUNT-1;i>=0;i--) {
        unsigned bit=1u<<i;
        if ((l->endpoints&bit) && l->io->disable((enum fx_endpoint)i))
            l->endpoints&=~bit;
    }
    if (!stopped || l->endpoints) return false;
    memset(l,0,sizeof *l);
    return true;
}

bool fx_link_start(struct fx_link *l,struct fx_audio *a,const struct fx_dma *dma,
                   const struct fx_usb_io *io)
{
    if (!l || l->io || !a || !a->locked || !a->pcm.rate ||
        !io || !io->enable || !io->disable || !io->receive || !io->send ||
        (a->channels!=2 && a->channels!=FX_CHANNELS)) return false;
    l->io=io;
    for (unsigned i=0;i<FX_ENDPOINT_COUNT;i++) {
        if (!(i==FX_IN ? a->pcm.capture_mask : a->pcm.playback_mask)) continue;
        // Include partially opened endpoints in cleanup on failure.
        l->endpoints|=1u<<i;
        if (!io->enable((enum fx_endpoint)i,i==FX_FB?4:13*4*a->channels)) goto fail;
    }
    if (fx_bridge_open(&l->bridge,a,dma)) return true;
fail:
    fx_uac_lost_clock(a);
    fx_link_stop(l);
    return false;
}

bool fx_link_period(struct fx_link *l,uint32_t interval,unsigned frames)
{
    if (!l || !l->bridge.active) return false;
    unsigned bytes=0;
    struct fx_result r;
    if ((l->endpoints&(1u<<FX_OUT)) &&
        !l->io->receive(l->out,sizeof l->out,&bytes)) goto fail;
    if (bytes>sizeof l->out ||
        !fx_bridge_run(&l->bridge,interval,frames,l->out,bytes,l->in,sizeof l->in,&r))
        goto fail;
    if (r.capture_bytes && !l->io->send(FX_IN,l->in,r.capture_bytes)) goto fail;
    if (r.send_feedback && !l->io->send(FX_FB,r.feedback,4)) goto fail;
    return true;
fail:
    fx_link_stop(l);
    return false;
}

bool fx_link_boundary(struct fx_link *l,struct fx_boundary *c,
                      uint32_t interval,uint32_t completed)
{
    if (!l || !c || !l->bridge.active) return false;
    // Unsigned subtraction also covers byte-counter wrap during long sets.
    uint32_t delta=completed-c->bytes;
    if (delta%FX_FRAME_BYTES || delta>FX_MAX_PACKET) goto fail;
    unsigned frames=delta/FX_FRAME_BYTES;
    if (c->primed) {
        if (interval-c->interval!=1 || !fx_link_period(l,interval,frames)) goto fail;
    } else {
        if (frames>l->bridge.audio->rate/8000+1) goto fail;
        const struct fx_dma *d=l->bridge.dma;
        for (unsigned i=0;i<frames;i++) {
            uint8_t *p=NULL;
            unsigned n=0;
            if (!d->buffer(FX_RX,&p,&n) || !p || n!=FX_FRAME_BYTES ||
                !d->finish(FX_RX,n)) goto fail;
        }
        unsigned n=0;
        if ((l->endpoints&(1u<<FX_OUT)) &&
            !l->io->receive(l->out,sizeof l->out,&n)) goto fail;
    }
    *c=(struct fx_boundary){completed,interval,true};
    return true;
fail:
    fx_link_stop(l);
    return false;
}
