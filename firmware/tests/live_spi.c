// SPDX-License-Identifier: MIT
#include "../stm32/Policy/live_spi.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    uint8_t request[8], reply[] = {0xc1, 12, 0, 0xb7, 0xd0, 0, 0x25, 0xd5};
    const uint8_t expected[] = {0xa2, 12, 0, 0xb7, 0xd0, 0, 0x25, 0x57};
    uint32_t data = 0;
    betty_live_frame(request, true, 0xc00, 0xb7d00025);
    assert(!memcmp(request, expected, 8));
    betty_live_frame(request, false, 0xc00, 0);
    assert(request[0] == 0x51 && request[7] == 0xa2);
    assert(betty_live_reply(reply, 0xc00, &data) && data == 0xb7d00025);
    assert(!betty_live_reply(reply, 0xd00, &data));
    for (unsigned i = 0; i < 64; ++i) {
        reply[i/8] ^= 1u << (i%8);
        assert(!betty_live_reply(reply, 0xc00, &data));
        reply[i/8] ^= 1u << (i%8);
    }
    assert(betty_live_cue(BETTY_PFL, 6, 32768, &data) && data == 0x80000016);
    assert(!betty_live_cue(BETTY_AFL, 14, 32768, &data));
    assert(!betty_live_cue(BETTY_STEREO, 0, 32769, &data));
    assert(!betty_live_cue((enum betty_listen)-1, 0, 128, &data));
    assert(betty_live_suggestion(96000, 8, 0x80000600, &data) && data == 1000);
    assert(!betty_live_suggestion(48000, 9, 0x80000300, &data));
    assert(!betty_live_suggestion(48000, 8, 0x80000000, &data));
    puts("PASS live SPI register codec, cue, feedback and 64 bit flips");
    return 0;
}
