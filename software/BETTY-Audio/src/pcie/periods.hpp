// SPDX-License-Identifier: MIT
#pragma once
#include "stream.hpp"
#include <algorithm>

namespace betty::pcie {
// A DAW block can span 1, 2, 4 or 8 FPGA periods. Keep only one block in
// each direction here. Queue ownership and DMA completion stay in the driver.
using Block=std::array<Period,8>;
enum class Result { ok, more, ready, busy, inactive, corrupt, starved, expired, stale, invalid };

// One channel per physical socket. The DAW owns the buffers for this call.
// Missing channels use {nullptr,0}. Full-scale signed PCM uses bits 31..8.
template<class Sample> struct Planes {
    struct Channel { Sample* data{}; unsigned frames{}; };
    uint64_t attempt{};
    std::array<Channel,BETTY_CHANNELS> channels{};
    bool valid(unsigned frames) const {
        if(!attempt || !frames) return false;
        for(const auto& ch:channels)
            if(ch.frames!=(ch.data ? frames : 0u)) return false;
        return true;
    }
};

class Periods {
    Stream gate_;
    unsigned count_{},played_{},recorded_{};
    Block playback_{},capture_{};
    Cursor tx_{},rx_{};
    uint64_t heartbeat_until_{};
    uint64_t capture_end_{};
    bool anchored_=false;
    bool primed_=false;

    void clear() {
        tx_={}; rx_={};
        playback_={}; capture_={};
        played_=count_; recorded_=0;
        anchored_=primed_=false;
        heartbeat_until_=0;
        capture_end_=0;
    }
    Result fail(Result why) {
        gate_.stop();
        clear();
        return why;
    }
    Result check(uint64_t now_ms,bool prefill) {
        const auto decision=gate_.tick(now_ms);
        if(decision.teardown || (heartbeat_until_ && now_ms>=heartbeat_until_))
            return fail(Result::expired);
        if(!heartbeat_until_ || (!decision.deliver && !prefill)) return Result::inactive;
        return Result::ok;
    }
    Result receive(const Packet& packet,uint64_t now_ms) {
        const auto state=check(now_ms,false);
        if(state!=Result::ok) return state;
        if(!anchored_) rx_.position=betty_get32(packet.data()+56);
        const auto start=rx_.position;
        if(!unpack(capture_[recorded_],packet,rx_)) return fail(Result::corrupt);
        // Extend the verified modulo-2^32 mixer counter across rollover.
        if(!anchored_) capture_end_=start;
        anchored_=true;
        capture_end_+=BETTY_PERIOD;
        if(++recorded_<count_) return Result::more;
        recorded_=0;
        return Result::ready;
    }
public:
    uint64_t attempt() const { return gate_.attempt(); }
    Phase phase() const { return gate_.phase(); }
    unsigned periods() const { return count_; }
    // Also called by the transfer timer when no completions arrive.
    Result poll(uint64_t now_ms) { return check(now_ms,true); }
    Reason begin(const Selection& s,uint64_t now_ms,uint64_t expires_ms) {
        if(s.config.path!=Path::native) return Reason::invalid_selection;
        auto why=gate_.begin(s,now_ms,expires_ms);
        if(why!=Reason::none) return why;
        count_=s.frames/BETTY_PERIOD;
        clear();
        tx_.rate=rx_.rate=s.config.rate;
        tx_.inputs=rx_.inputs=s.config.inputs[0];
        return Reason::none;
    }
    // Return the reply for the control worker to submit to the heartbeat
    // register. On any failed submission the caller must stop immediately.
    Decision observe(const Report& report,uint64_t now_ms) {
        if(heartbeat_until_ && now_ms>=heartbeat_until_) {
            fail(Result::expired);
            return {Reason::expired,0,false,true};
        }
        const auto d=gate_.observe(report,now_ms);
        if(d.teardown) clear();
        if(!d.heartbeat) return d;
        if(d.deliver && !primed_) {
            fail(Result::corrupt);
            return {Reason::native_token,0,false,true};
        }
        tx_.token=rx_.token=d.heartbeat;
        // The FPGA grants 20 ms at 125 MHz. Stop locally before that.
        heartbeat_until_=now_ms+15;
        return d;
    }
    // During preparation this is the only permitted playback. Submit it
    // exactly once, then wait for supervisor commit and active readback.
    Result prime(Packet& packet,uint64_t now_ms) {
        packet={};
        const auto state=check(now_ms,true);
        if(state!=Result::ok) return state;
        if(primed_ || phase()!=Phase::preparing) return Result::busy;
        if(!pack(packet,Period{},tx_)) return fail(Result::corrupt);
        primed_=true;
        return Result::ok;
    }
    Result submit(const Block& samples,uint64_t now_ms) {
        const auto state=check(now_ms,false);
        if(state!=Result::ok) return state;
        if(played_!=count_) return Result::busy;
        // Reject the entire block before exposing its first packet.
        for(unsigned part=0;part<count_;++part) for(const auto& frame:samples[part])
            for(unsigned ch=0;ch<BETTY_CHANNELS;++ch)
                if(!(tx_.inputs&(1u<<ch)) && (frame[ch]<-8388608 || frame[ch]>8388607))
                    return fail(Result::corrupt);
        playback_=samples;
        played_=0;
        return Result::ok;
    }
    // Copy directly into the bounded transport buffer. No callback-owned
    // pointer survives this call. A stale completion cannot change playback.
    Result submit_planar(const Planes<const int32_t>& input,uint64_t now_ms) {
        if(input.attempt!=attempt()) return Result::stale;
        const auto state=check(now_ms,false);
        if(state!=Result::ok) return state;
        if(played_!=count_) return Result::busy;
        const auto frames=count_*BETTY_PERIOD;
        if(!input.valid(frames)) return fail(Result::invalid);
        for(unsigned i=0;i<BETTY_CHANNELS;++i) {
            const auto* src=(tx_.inputs&(1u<<i)) ? nullptr : input.channels[i].data;
            for(unsigned f=0;f<frames;++f) {
                // Discard the low byte without a signed shift or integer
                // division, which would round negative values toward zero.
                const uint32_t bits=src ? static_cast<uint32_t>(src[f])>>8 : 0;
                playback_[f/BETTY_PERIOD][f%BETTY_PERIOD][i]=
                    static_cast<int32_t>(bits^0x800000u)-8388608;
            }
        }
        played_=0;
        return Result::ok;
    }
    Result next(Packet& packet,uint64_t now_ms) {
        packet={};
        const auto state=check(now_ms,false);
        if(state!=Result::ok) return state;
        if(played_==count_) return fail(Result::starved);
        if(!pack(packet,playback_[played_++],tx_)) return fail(Result::corrupt);
        return Result::ok;
    }
    Result accept(const Packet& packet,Block& samples,uint64_t now_ms) {
        const auto state=receive(packet,now_ms);
        if(state==Result::ready) samples=capture_;
        else if(state!=Result::more) samples={};
        return state;
    }
    // Deliver only a complete validated block. On "more" the host must
    // wait. A stale attempt or invalid size must never write caller memory.
    Result accept_planar(const Packet& packet,const Planes<int32_t>& output,
                         uint64_t& first_frame,uint64_t now_ms) {
        if(output.attempt!=attempt()) return Result::stale;
        if(phase()==Phase::stopped || phase()==Phase::draining) return Result::inactive;
        const auto frames=count_*BETTY_PERIOD;
        if(!output.valid(frames)) return fail(Result::invalid);
        const auto state=receive(packet,now_ms);
        if(state==Result::more) return state;
        first_frame=state==Result::ready ? capture_end_-frames : 0;
        for(unsigned i=0;i<BETTY_CHANNELS;++i) {
            auto* dst=output.channels[i].data;
            if(!dst) continue;
            if(state!=Result::ready) std::fill_n(dst,frames,0);
            else for(unsigned f=0;f<frames;++f)
                dst[f]=capture_[f/BETTY_PERIOD][f%BETTY_PERIOD][i]*256;
        }
        return state;
    }
    void stop() { gate_.stop(); clear(); }
    bool drained(uint64_t attempt,bool quiesced,bool queues_empty) {
        return gate_.drained(attempt,quiesced,queues_empty);
    }
};
} // namespace betty::pcie
