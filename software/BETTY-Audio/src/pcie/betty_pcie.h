// SPDX-License-Identifier: MIT
// Shared byte layout for a future device driver and the offline loopback test.
// Only ordinary, OS-mapped buffers belong here. No PCI configuration writes.
#ifndef BETTY_PCIE_AUDIO_H
#define BETTY_PCIE_AUDIO_H
#include <stdint.h>
#include <stdbool.h>
enum {
    BETTY_ABI=0, BETTY_TOKEN=4, BETTY_STATE=8, BETTY_PLAY_COUNT=12,
    BETTY_CAPTURE_COUNT=16, BETTY_HEARTBEAT=20,
    BETTY_CHANNELS=12, BETTY_PERIOD=32, BETTY_FRAME_BYTES=64,
    BETTY_PERIOD_BYTES=BETTY_FRAME_BYTES*BETTY_PERIOD
};
#define BETTY_ABI_V1 0x42545901u
static inline uint32_t betty_get32(const uint8_t *p) {
    return (uint32_t)p[0] | (uint32_t)p[1]<<8 | (uint32_t)p[2]<<16 | (uint32_t)p[3]<<24;
}
static inline void betty_put32(uint8_t *p, uint32_t word) {
    for (unsigned n=0; n<4; ++n) p[n]=(uint8_t)(word >> (n*8));
}
static inline bool betty_format(uint32_t token, unsigned rate) {
    return (token & 65535u) && (rate==48000 || rate==96000) &&
        (token>>16)==(rate==48000 ? 0xb100u : 0xb101u);
}
// Call with two matching token reads around the state read. A zero reply
// means stop, tear down the queues and wait for a new operator request.
static inline uint32_t betty_driver_reply(uint32_t abi, uint32_t token,
    uint32_t flags, uint32_t reread, uint32_t expected, unsigned rate,
    bool playback_posted, bool capture_posted, bool operator_start) {
    if (abi!=BETTY_ABI_V1 || !operator_start || !capture_posted || !playback_posted ||
        token!=expected || token!=reread || !betty_format(token,rate))
        return 0;
    // Link + offer. No draining, invalid or unknown state. If active,
    // the previous heartbeat must still be valid.
    if ((flags & ~0x14u)!=3u || ((flags & 16u) && !(flags & 4u))) return 0;
    return token;
}
static inline bool betty_play_frame(uint8_t *p, const int32_t *pcm,
                                     uint32_t token, uint32_t sequence, unsigned rate) {
    if (!p || !pcm || !betty_format(token,rate)) return false;
    for (unsigned i=0; i<BETTY_CHANNELS; ++i)
        if (pcm[i]<-8388608 || pcm[i]>8388607) return false;
    betty_put32(p,token);
    betty_put32(p+4,sequence);
    for (unsigned i=0; i<BETTY_CHANNELS; ++i)
        betty_put32(p+8+i*4,(uint32_t)pcm[i]<<8);
    betty_put32(p+56,0);
    betty_put32(p+60,0);
    return true;
}
static inline bool betty_capture_frame(const uint8_t *p, int32_t *pcm, uint32_t *position,
                                        uint32_t token, uint32_t sequence, unsigned rate) {
    if (!p || !pcm || !position || !betty_format(token,rate) ||
        betty_get32(p)!=token || betty_get32(p+4)!=sequence || betty_get32(p+60))
        return false;
    for (unsigned i=0; i<BETTY_CHANNELS; ++i)
        if (p[8+i*4]) return false;
    for (unsigned i=0; i<BETTY_CHANNELS; ++i) {
        uint32_t bits=betty_get32(p+8+i*4)>>8;
        pcm[i]=(int32_t)(bits^0x800000u)-8388608;
    }
    *position=betty_get32(p+56);
    return true;
}
#endif
