// SPDX-License-Identifier: MIT
#pragma once
#include "stream.hpp"

namespace betty::pcie {
// A DAW block can span 1, 2, 4 or 8 FPGA periods. Keep only one block in
// each direction here. Queue ownership and DMA completion stay in the driver.
using Block=std::array<Period,8>;
enum class Result { ok, more, ready, busy, inactive, corrupt, starved, expired };
class Periods {
    Stream gate_;
    unsigned count_{},played_{},recorded_{};
    Block playback_{},capture_{};
    Cursor tx_{},rx_{};
    uint64_t heartbeat_until_{};
    bool anchored_=false;
    bool primed_=false;

    void clear() {
        tx_={}; rx_={};
        playback_={}; capture_={};
        played_=count_; recorded_=0;
        anchored_=primed_=false;
        heartbeat_until_=0;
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
public:
    uint64_t attempt() const { return gate_.attempt(); }
    Phase phase() const { return gate_.phase(); }
    unsigned periods() const { return count_; }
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
    Result next(Packet& packet,uint64_t now_ms) {
        packet={};
        const auto state=check(now_ms,false);
        if(state!=Result::ok) return state;
        if(played_==count_) return fail(Result::starved);
        if(!pack(packet,playback_[played_++],tx_)) return fail(Result::corrupt);
        return Result::ok;
    }
    Result accept(const Packet& packet,Block& samples,uint64_t now_ms) {
        const auto state=check(now_ms,false);
        if(state!=Result::ok) { samples={}; return state; }
        if(!anchored_) rx_.position=betty_get32(packet.data()+56);
        if(!unpack(capture_[recorded_],packet,rx_)) {
            samples={};
            return fail(Result::corrupt);
        }
        anchored_=true;
        if(++recorded_<count_) return Result::more;
        recorded_=0;
        samples=capture_;
        return Result::ready;
    }
    void stop() { gate_.stop(); clear(); }
    bool drained(uint64_t attempt,bool quiesced,bool queues_empty) {
        return gate_.drained(attempt,quiesced,queues_empty);
    }
};
} // namespace betty::pcie
