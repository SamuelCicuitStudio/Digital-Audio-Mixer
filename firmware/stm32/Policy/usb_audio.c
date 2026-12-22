// SPDX-License-Identifier: MIT
#include "usb_audio.h"

static void direction(struct betty_usb_direction *d, enum betty_usb_layout layout,
                      uint32_t rate, uint16_t mask, bool playback)
{
    const unsigned end = layout == BETTY_USB_STEREO ? 2u : 12u;
    for (unsigned i = 0; i < end; ++i) {
        const bool active = layout == BETTY_USB_STEREO || (mask & (1u << i)) != 0;
        if (!active && layout == BETTY_USB_DIRECT) continue;
        if (active) d->enabled |= (uint16_t)(1u << d->count);
        d->slot[d->count++] = (uint8_t)(i + 1);
    }
    // One service interval per HS microframe. Reserve an extra sample
    // frame for feedback variation. This is a budget, not a feedback loop.
    // Direct mode compacts the DAW view only. FX3 keeps fixed slot numbers.
    d->wire_channels = d->count ? (uint8_t)end : 0;
    const uint32_t stride = d->wire_channels * 4u;
    d->mean_bytes = (uint16_t)(rate / 8000u * stride);
    d->max_bytes = (uint16_t)(d->mean_bytes + stride);
    d->explicit_feedback = playback && d->count != 0;
}

bool betty_usb_plan(struct betty_usb_map *out, uint32_t rate, uint16_t inputs,
                    enum betty_usb_layout layout)
{
    if (!out) return false;
    *out = (struct betty_usb_map){0};
    if ((rate != 48000 && rate != 96000) || inputs > 0xfff ||
        (layout != BETTY_USB_UNIVERSAL && layout != BETTY_USB_DIRECT &&
         layout != BETTY_USB_STEREO)) return false;
    out->rate = rate;
    out->layout = layout;
    direction(&out->capture,layout,rate,inputs,false);
    direction(&out->playback,layout,rate,(uint16_t)(inputs ^ 0xfff),true);
    return true;
}
