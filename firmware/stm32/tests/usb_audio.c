// SPDX-License-Identifier: MIT
#include "../Services/usb_audio.h"
#include <assert.h>
#include <stdio.h>

int main(void)
{
    struct betty_usb_map map;
    assert(!betty_usb_plan(NULL,48000,0,BETTY_USB_DIRECT));
    for (unsigned rate = 48000; rate <= 96000; rate *= 2) {
        for (unsigned inputs = 0; inputs < 4096; ++inputs) {
            assert(betty_usb_plan(&map,rate,inputs,BETTY_USB_DIRECT));
            assert(map.capture.count + map.playback.count == 12);
            assert(map.playback.explicit_feedback == (inputs != 4095));
            assert(!map.capture.explicit_feedback);
            unsigned seen = 0;
            for (unsigned dir = 0; dir < 2; ++dir) {
                const struct betty_usb_direction *d = dir ? &map.playback : &map.capture;
                assert(d->enabled == (1u << d->count)-1);
                assert(d->wire_channels == (d->count ? 12 : 0));
                assert(d->max_bytes == (rate/8000+1)*4*d->wire_channels);
                for (unsigned i = 0; i < d->count; ++i) {
                    assert(d->slot[i] && d->slot[i] <= 12);
                    if (i) assert(d->slot[i] > d->slot[i-1]);
                    const unsigned bit = 1u << (d->slot[i]-1);
                    assert(!(seen & bit) && ((inputs & bit) != 0) == !dir);
                    seen |= bit;
                }
            }
            assert(seen == 0xfff);
            assert(betty_usb_plan(&map,rate,inputs,BETTY_USB_UNIVERSAL));
            assert(map.capture.count == 12 && map.playback.count == 12);
            assert(map.capture.enabled == inputs && map.playback.enabled == (inputs ^ 4095));
            assert(map.playback.max_bytes == (rate == 48000 ? 336 : 624));
            assert(betty_usb_plan(&map,rate,inputs,BETTY_USB_STEREO));
            assert(map.capture.enabled == 3 && map.playback.enabled == 3);
            assert(map.capture.count == 2 && map.playback.count == 2);
        }
    }
    assert(!betty_usb_plan(&map,192000,0,BETTY_USB_DIRECT));
    assert(!map.rate && !map.capture.count && !map.playback.explicit_feedback);
    assert(!betty_usb_plan(&map,48000,4096,BETTY_USB_DIRECT));
    assert(!betty_usb_plan(&map,48000,0,(enum betty_usb_layout)99));
    puts("PASS USB profiles, 24576 patches and layouts, zero-direction and feedback limits");
}
