// SPDX-License-Identifier: MIT
#pragma once
#include "udp.hpp"
#include "stream.hpp"
#include "channel_map.hpp"
#include <chrono>

namespace betty::ethernet {
// The control service supplies authenticated device ticks. Windows arrival
// time is useful for grant deadlines only, never as the sample clock.
inline uint64_t now_ms() {
    using namespace std::chrono;
    return static_cast<uint64_t>(duration_cast<milliseconds>(
        steady_clock::now().time_since_epoch()).count());
}
struct Route {
    const char* local;
    const char* peer;
    uint32_t generation;
    uint64_t first_capture;
    // Logical FLEX block for each serial, independent of gateway order.
    std::array<unsigned,6> blocks;
};
struct Counters {
    uint64_t received{}, sent{}, refused{}, missing{}, pressure{}, skipped{};
};
enum class Result { ok, silent, inactive, invalid, late, congested, lost };

class Session {
    Udp wire_;
    Stream gate_;
    Profile profile_{};
    Capture<256> capture_{};
    std::array<unsigned,maxSlots> inputs_{},outputs_{};
    unsigned in_=0,out_=0;
    uint64_t last_sent_=0;
    bool scheduled_=false;
    Counters stats_{};
    Reason why_=Reason::none;

    Reason finish(Reason reason) {
        why_=reason;
        gate_.stop();
        wire_.close();
        capture_.start({},0);
        profile_={};
        scheduled_=false;
        gate_.drained(gate_.attempt(),true,true);
        return reason;
    }
    bool active() {
        const auto state=gate_.tick(now_ms());
        if(state.teardown) finish(state.reason);
        return state.deliver;
    }
public:
    uint64_t attempt() const { return gate_.attempt(); }
    Reason cause() const { return why_; }
    Phase phase() const { return gate_.phase(); }
    int socket_error() const { return wire_.error(); }
    const Counters& stats() const { return stats_; }
    void stop() { if(phase()!=Phase::stopped) finish(Reason::stopped); }
    Reason prepare(const Selection& s,const Route& route,uint64_t deadline_ms) {
        if(phase()!=Phase::stopped) return Reason::busy;
        if(!valid_selection(s) || s.config.path!=Path::network ||
           (s.config.count==1 && route.blocks[0]!=0)) return Reason::invalid_selection;
        unsigned used=0;
        for(unsigned i=0;i<s.config.count;++i) {
            const auto block=route.blocks[i];
            if(block>=6 || (used&(1u<<block))) return Reason::invalid_selection;
            used|=1u<<block;
        }
        const auto status=gate_.begin(s,now_ms(),deadline_ms);
        if(status!=Reason::none) return status;
        stats_={};
        why_=Reason::none;
        auto assign=[&](routing::Direction direction,auto& indices) {
            const auto map=routing::map(s.config,direction);
            if(!map) return 0u;
            for(unsigned i=0;i<map->count;++i) {
                const auto& slot=map->slots[i];
                indices[i]=route.blocks[slot.member]*BETTY_CHANNELS+slot.number-1;
            }
            return map->count;
        };
        in_=assign(routing::Direction::capture,inputs_);
        out_=assign(routing::Direction::playback,outputs_);
        profile_={route.generation,s.config.rate,maxSlots};
        if(!capture_.start(profile_,route.first_capture) ||
           !wire_.open(route.local,route.peer)) return finish(Reason::transport);
        return poll();
    }
    Reason poll() {
        const auto state=gate_.tick(now_ms());
        return state.teardown ? finish(state.reason) : state.reason;
    }
    Reason observe(const Report& r,uint32_t generation) {
        const auto state=gate_.observe(r,now_ms());
        if(state.teardown) return finish(state.reason);
        if(state.reason!=Reason::none) return state.reason;
        if(generation!=profile_.generation) return finish(Reason::changed);
        return Reason::none;
    }
    // Bound work even if the sender floods the socket with corrupt datagrams.
    Result receive(unsigned budget=32) {
        if(!active()) return Result::inactive;
        if(!budget || budget>256) return Result::invalid;
        Datagram packet{};
        for(unsigned n=0;n<budget;++n) {
            const auto io=wire_.receive(packet);
            if(io==Io::would_block) break;
            if(io==Io::fault) { finish(Reason::disconnected); return Result::lost; }
            if(io==Io::oversized || !capture_.insert(packet.bytes.data(),packet.size))
                ++stats_.refused;
            else ++stats_.received;
        }
        return active() ? Result::ok : Result::inactive;
    }
    // Called by playout once per scheduled capture tick.
    Result pop(Samples& daw) {
        daw={};
        if(!active()) return Result::inactive;
        Samples physical{};
        if(!capture_.pop(physical)) { ++stats_.missing; return Result::silent; }
        for(unsigned i=0;i<in_;++i) daw[i]=physical[inputs_[i]];
        return Result::ok;
    }
    Result send(const Samples& daw,uint64_t device_tick,uint64_t target_tick) {
        if(!active()) return Result::inactive;
        const auto ahead=target_tick-device_tick;
        if(!ahead || ahead>255 || (scheduled_ &&
           (target_tick==last_sent_ || target_tick-last_sent_>UINT64_MAX/2))) {
            ++stats_.skipped;
            return Result::late;
        }
        Samples physical{};
        for(unsigned i=0;i<out_;++i) physical[outputs_[i]]=daw[i];
        Datagram packet{};
        if(!encode(packet,profile_,Direction::playback,target_tick,physical)) return Result::invalid;
        const auto io=wire_.send(packet);
        if(io==Io::would_block) { ++stats_.pressure; return Result::congested; }
        if(io!=Io::success) { finish(Reason::disconnected); return Result::lost; }
        ++stats_.sent;
        last_sent_=target_tick;
        scheduled_=true;
        return Result::ok;
    }
};
} // namespace betty::ethernet
