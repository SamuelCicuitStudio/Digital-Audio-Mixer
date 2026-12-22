// SPDX-License-Identifier: MIT
#ifndef BETTY_FX3_STREAM_H
#define BETTY_FX3_STREAM_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { FX_CHANNELS=12, FX_FRAME_BYTES=48, FX_MAX_PACKET=13*FX_FRAME_BYTES };
struct fx_stream {
    unsigned rate, channels;
    uint16_t capture_mask, playback_mask;
};
/* A zeroed stream rejects traffic. Stop before changing alternate settings. */
bool fx_open(struct fx_stream *s, unsigned rate, unsigned channels,
             uint16_t capture, uint16_t playback);
void fx_stop(struct fx_stream *s);
/* One 125 us service interval. The caller owns both non-overlapping buffers.
   Received byte count comes from the DMA completion, never a host field. */
size_t fx_play(const struct fx_stream *s, uint8_t *gpif, size_t capacity,
               const uint8_t *usb, size_t bytes);
size_t fx_capture(const struct fx_stream *s, uint8_t *usb, size_t capacity,
                  const uint8_t *gpif, size_t bytes);
#endif
