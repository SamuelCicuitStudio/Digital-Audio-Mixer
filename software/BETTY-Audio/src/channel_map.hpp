// SPDX-License-Identifier: MIT
#pragma once
#include "host.hpp"

namespace betty::routing {
enum class Direction { capture, playback };
enum class Source { flex, main, return_strip };
struct Slot {
    Source source{};
    unsigned number{}; // one-based physical socket or L/R index
    bool enabled{};
    unsigned member{}; // index into Selection::serials, independent of gateway
};
struct Map {
    std::array<Slot,BETTY_CHANNELS*6> slots{};
    unsigned count{};
};

// Build once on explicit configuration. An empty direct direction has no
// endpoint. Universal layouts retain disabled slots to preserve DAW indexes.
inline std::optional<Map> map(const Config& cfg,Direction direction) {
    const auto limits=channels(cfg);
    if(!limits || (direction!=Direction::capture && direction!=Direction::playback))
        return {};
    const bool capture=direction==Direction::capture;
    const unsigned expected=capture ? limits->capture : limits->playback;
    if(!expected) return {};
    Map result{};
    if(cfg.layout==Layout::stereo) {
        const Source source=capture ? Source::main : Source::return_strip;
        result.slots[0]={source,1,true,0};
        result.slots[1]={source,2,true,0};
        result.count=2;
    } else {
        for(unsigned j=0;j<cfg.count;++j) {
            for(unsigned i=0;i<BETTY_CHANNELS;++i) {
                const bool enabled=((cfg.inputs[j]>>i)&1u)==unsigned(capture);
                if(enabled || cfg.layout==Layout::universal)
                    result.slots[result.count++]={Source::flex,i+1,enabled,j};
            }
        }
    }
    if(result.count!=expected) return {};
    return result;
}
} // namespace betty::routing
