// SPDX-License-Identifier: MIT
#ifndef BETTY_FX3_UAC2_H
#define BETTY_FX3_UAC2_H
#include "stream.h"

enum {
    FX_HS_CONFIG=218, FX_SS_CONFIG=236,
    FX_CLOCK=0x10, FX_PLAY_IF=1, FX_CAPTURE_IF=2,
    FX_PLAY_EP=0x01, FX_CAPTURE_EP=0x81, FX_FEEDBACK_EP=0x82
};

/* Choose the profile and USB configuration power declaration before attach.
   Power is the USB descriptor field in mA, never a PD admission request. */
size_t fx_uac_config(uint8_t *dst,size_t capacity,unsigned channels,
                     bool superspeed,bool self_powered,unsigned bus_ma);

struct fx_audio {
    struct fx_stream pcm;
    unsigned channels,rate;
    bool locked;
    uint32_t next_frame,last_interval,window_start;
    uint8_t playback_level;
    bool tracking;
    unsigned intervals;
};
/* A non-null callback models programmable rates in host tests only.
   The current USB device uses fx_clock_setup with a fixed boot clock. */
typedef bool (*fx_rate_apply)(void *context,unsigned rate);
bool fx_uac_init(struct fx_audio *a,unsigned channels,unsigned rate,bool locked);
bool fx_uac_alt(struct fx_audio *a,unsigned interface_number,unsigned alt);
void fx_uac_lost_clock(struct fx_audio *a);
/* Return response length, zero for acknowledged SET or -1 for EP0 stall.
   Setup fields use USB wire order. For SET, n is the received data length.
   For GET, n is the available response capacity. */
int fx_uac_control(struct fx_audio *a,const uint8_t setup[8],uint8_t *data,
                   size_t n,fx_rate_apply apply,void *context);
int fx_clock_setup(struct fx_audio *a,uint32_t lo,uint32_t hi,uint8_t *data,size_t n);
/* Measured audio frames over a known count of 125 us USB intervals.
   Caller must reject discontinuities before calling this function. */
bool fx_uac_feedback(const struct fx_audio *a,uint32_t frames,
                      uint32_t intervals,uint8_t feedback[4]);
/* Drain capture even for playback-only. Pass the contiguous GPIF frames
   received in one USB microframe, before any USB-facing conversion. */
enum fx_observation { FX_DISCONTINUITY, FX_ACCUMULATING, FX_FEEDBACK_READY };
enum fx_observation fx_uac_observe(struct fx_audio *a,uint32_t microframe,
                                   const uint8_t *gpif,size_t bytes,uint8_t out[4]);
#endif
