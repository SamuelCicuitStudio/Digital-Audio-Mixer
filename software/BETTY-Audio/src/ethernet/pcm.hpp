// SPDX-License-Identifier: MIT
#pragma once
#include <array>
#include <cstddef>
#include <cstdint>

namespace betty::ethernet {
// UDP payload only, exactly one sample per channel. The FPGA test MAC uses
// port 40112 and network byte order. Keep socket IO out of this codec.
constexpr unsigned maxSlots=72, headerBytes=24;
struct Profile {
    uint32_t generation;
    unsigned rate, slots;
    bool valid() const {
        return (rate==48000 || rate==96000) && slots>0 && slots<=maxSlots;
    }
};
enum class Direction : uint8_t { capture=1, playback=2 };
using Samples=std::array<int32_t,maxSlots>;
struct Datagram {
    std::array<uint8_t,headerBytes+4*maxSlots> bytes{};
    std::size_t size{};
};
inline uint32_t read32(const uint8_t* p) {
    return uint32_t(p[0])<<24 | uint32_t(p[1])<<16 | uint32_t(p[2])<<8 | p[3];
}
inline void write32(uint8_t* p, uint32_t value) {
    for(unsigned i=0;i<4;++i) p[i]=uint8_t(value>>(24-i*8));
}

inline bool encode(Datagram& out, const Profile& cfg, Direction dir,
                   uint64_t sample, const Samples& pcm) {
    out.size=0;
    if(!cfg.valid() || (dir!=Direction::capture && dir!=Direction::playback)) return false;
    auto p=out.bytes.data();
    write32(p,0x42500100u|uint8_t(dir));
    write32(p+4,cfg.generation);
    write32(p+8,uint32_t(sample));
    write32(p+12,uint32_t(sample>>32));
    write32(p+16,uint32_t(sample));
    p[20]=uint8_t(cfg.rate==96000);
    p[21]=uint8_t(cfg.slots);
    p[22]=0;
    p[23]=1;
    for(unsigned i=0;i<cfg.slots;++i) {
        if(pcm[i]<-8388608 || pcm[i]>8388607) return false;
        write32(p+headerBytes+4*i,uint32_t(pcm[i])<<8);
    }
    out.size=headerBytes+cfg.slots*4;
    return true;
}

// Single-threaded receive side. Session identity and source address must be
// checked before dispatch. The caller supplies the sample clock, never arrival
// time. A new lease always flushes the queue, even if the profile is identical.
template<unsigned Depth>
class Capture {
    static_assert(Depth>=2 && Depth<=1024 && (Depth&(Depth-1))==0);
    struct Entry { Samples data{}; bool present{}; };
    std::array<Entry,Depth> queue{};
    Profile profile{};
    uint64_t cursor{};
public:
    uint64_t refused{},missing{};
    bool start(const Profile& cfg,uint64_t first) {
        profile=cfg;
        cursor=first;
        for(auto& entry:queue) entry.present=false;
        refused=missing=0;
        return profile.valid();
    }
    bool insert(const uint8_t* p,std::size_t size) {
        auto reject=[this]() { ++refused; return false; };
        if(!p || !profile.valid() || size!=headerBytes+4*profile.slots ||
           read32(p)!=0x42500101u || read32(p+4)!=profile.generation ||
           read32(p+8)!=read32(p+16) || p[20]!=(profile.rate==96000 ? 1 : 0) ||
           p[21]!=profile.slots || p[22]!=0 || p[23]!=1) return reject();
        const uint64_t sample=(uint64_t(read32(p+12))<<32)|read32(p+16);
        if(sample-cursor>=Depth) return reject();
        auto& slot=queue[sample&(Depth-1)];
        if(slot.present) return reject();
        for(unsigned i=0;i<profile.slots;++i) {
            const uint32_t v=read32(p+headerBytes+4*i);
            if(v&255) return reject();
            slot.data[i]=int32_t((v>>8)^0x800000u)-8388608;
        }
        slot.present=true;
        return true;
    }
    bool pop(Samples& out) {
        out={};
        if(!profile.valid()) return false;
        auto& slot=queue[cursor++&(Depth-1)];
        if(!slot.present) { ++missing; return false; }
        for(unsigned i=0;i<profile.slots;++i) out[i]=slot.data[i];
        slot.present=false;
        return true;
    }
};
} // namespace betty::ethernet
