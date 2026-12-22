// SPDX-License-Identifier: MIT
#pragma once
#include <array>
#include <cstdint>
#include <optional>


namespace betty {
inline constexpr unsigned BETTY_CHANNELS=12;
using Frame=std::array<int32_t,BETTY_CHANNELS>;
enum class Path { usb, network };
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
    }
    return {};
}

} // namespace betty
