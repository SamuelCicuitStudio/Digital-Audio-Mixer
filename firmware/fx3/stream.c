// SPDX-License-Identifier: MIT
#include "stream.h"
#include <string.h>

void fx_stop(struct fx_stream *s)
{
    if (s) memset(s,0,sizeof *s);
}

bool fx_open(struct fx_stream *s, unsigned rate, unsigned channels,
             uint16_t capture, uint16_t playback)
{
    if (!s || s->rate || (rate!=48000 && rate!=96000) ||
        (channels!=2 && channels!=FX_CHANNELS) ||
        !(capture|playback) || ((capture|playback)>>channels)) return false;
    *s=(struct fx_stream){rate, channels, capture, playback};
    return true;
}

static size_t convert(const struct fx_stream *s, uint8_t *dst, size_t capacity,
                      const uint8_t *src, size_t bytes, bool play)
{
    if (!s || !src || !dst || (s->rate!=48000 && s->rate!=96000) ||
        (s->channels!=2 && s->channels!=FX_CHANNELS)) return 0;
    const unsigned in=play ? s->channels*4 : FX_FRAME_BYTES;
    const unsigned out=play ? FX_FRAME_BYTES : s->channels*4;
    const unsigned nominal=s->rate/8000;
    const size_t frames=bytes/in;
    const unsigned mask=play ? s->playback_mask : s->capture_mask;
    if (!mask || bytes%in || frames<nominal-1 || frames>nominal+1 ||
        capacity<frames*out) return 0;
    memset(dst,0,frames*out);
    for (size_t i=0;i<frames;i++)
        for (unsigned ch=0;ch<s->channels;ch++) {
            if (!(mask&(1u<<ch))) continue;
            uint8_t *sample=dst+i*out+ch*4+1;
            if (!play && s->channels==2) {
                // MAIN L/R arrive in the low bytes of GPIF slots 7..12.
                // Never substitute the first two raw microphone channels.
                for (unsigned j=0;j<3;j++) sample[j]=src[i*in+(6+ch*3+j)*4];
            } else memcpy(sample,src+i*in+ch*4+1,3);
        }
    return frames*out;
}

size_t fx_play(const struct fx_stream *s, uint8_t *gpif, size_t capacity,
               const uint8_t *usb, size_t bytes)
{
    return convert(s,gpif,capacity,usb,bytes,true);
}

size_t fx_capture(const struct fx_stream *s, uint8_t *usb, size_t capacity,
                  const uint8_t *gpif, size_t bytes)
{
    return convert(s,usb,capacity,gpif,bytes,false);
}
