// SPDX-License-Identifier: MIT
#pragma once
#include <array>
#include <cstdint>
#include <optional>
#include "pcie/betty_pcie.h"

namespace betty {
enum class Path { usb, native, network };
enum class Layout { universal, direct, stereo };
struct Config {
    Path path;
    Layout layout;
    unsigned rate;
    unsigned count;
    // Stable show order. Bit i identifies socket i+1 as an input.
    std::array<unsigned,6> inputs;
};
struct Channels { unsigned capture, playback; };
inline std::optional<Channels> channels(const Config& c) {
    if ((c.rate!=48000 && c.rate!=96000) || !c.count || c.count>6) return {};
    unsigned n=0;
    for(unsigned i=0;i<c.count;i++) {
        if (c.inputs[i]>0xfff) return {};
        for(unsigned mask=c.inputs[i];mask;mask&=mask-1) ++n;
    }
    switch(c.path) {
    case Path::network:
        if (c.layout==Layout::direct) return Channels{n,c.count*12-n};
        break;
    case Path::usb:
        if(c.count!=1) return {};
        if(c.layout==Layout::direct) return Channels{n,12-n};
        if(c.layout==Layout::stereo) return Channels{2,2};
        if(c.layout==Layout::universal) return Channels{12,12};
        break;
    case Path::native:
        if(c.count==1 && c.layout==Layout::universal) return Channels{12,12};
        break;
    }
    return {};
}

// Input to this adapter is signed 24-bit PCM in the low bits of int32_t.
// The shared codec handles left justification on the wire. This code only
// consumes ordinary memory and has no authority to map devices or start DMA.
using Frame=std::array<int32_t,BETTY_CHANNELS>;
using Period=std::array<Frame,BETTY_PERIOD>;
using Packet=std::array<uint8_t,BETTY_PERIOD_BYTES>;
struct Cursor {
    uint32_t token, sequence, position;
    unsigned rate, inputs;
};
inline bool pack(Packet& out,const Period& source,Cursor& next) {
    if(next.inputs>0xfff) return false;
    Packet staging{};
    for(unsigned f=0; f<BETTY_PERIOD; ++f) {
        auto pcm=source[f];
        for(unsigned i=0;i<BETTY_CHANNELS;++i)
            if(next.inputs & (1u<<i)) pcm[i]=0;
        if(!betty_play_frame(staging.data()+f*BETTY_FRAME_BYTES,pcm.data(),
                             next.token,next.sequence+f,next.rate)) return false;
    }
    out=staging;
    next.sequence+=BETTY_PERIOD;
    return true;
}
// Seed position from the first validated capture timestamp of a new session.
// Invalid packets return silence and leave the expected cursor untouched.
inline bool unpack(Period& out,const Packet& data,Cursor& next) {
    out={};
    if(next.inputs>0xfff) return false;
    Period staging{};
    for(unsigned f=0; f<BETTY_PERIOD; ++f) {
        uint32_t stamp;
        auto& pcm=staging[f];
        if(!betty_capture_frame(data.data()+f*BETTY_FRAME_BYTES,pcm.data(),&stamp,
                                next.token,next.sequence+f,next.rate) ||
           stamp!=next.position+f) return false;
        for(unsigned i=0;i<BETTY_CHANNELS;++i)
            if(!(next.inputs & (1u<<i))) pcm[i]=0;
    }
    out=staging;
    next.sequence+=BETTY_PERIOD;
    next.position+=BETTY_PERIOD;
    return true;
}
} // namespace betty
