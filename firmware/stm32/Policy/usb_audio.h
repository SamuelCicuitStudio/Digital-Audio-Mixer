// SPDX-License-Identifier: MIT
#ifndef BETTY_USB_AUDIO_H
#define BETTY_USB_AUDIO_H
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
enum betty_usb_layout { BETTY_USB_UNIVERSAL, BETTY_USB_DIRECT, BETTY_USB_STEREO };
struct betty_usb_direction {
    // One-based FLEX socket numbers, or stereo bus indices 1 and 2.
    // Inactive Universal slots retain their indices in the stream.
    uint8_t count, slot[12], wire_channels;
    uint16_t enabled, mean_bytes, max_bytes;
    bool explicit_feedback;
};
struct betty_usb_map {
    uint32_t rate;
    enum betty_usb_layout layout;
    struct betty_usb_direction capture, playback;
};
// HS and SS use the same channel mapping. Never starts an endpoint,
// admits power or changes the patch. Replan only while streaming is stopped.
bool betty_usb_plan(struct betty_usb_map *out, uint32_t rate, uint16_t inputs,
                    enum betty_usb_layout layout);
#ifdef __cplusplus
}
#endif
#endif
