// SPDX-License-Identifier: MIT
#pragma once
#include "host.hpp"

namespace betty {

// A single DAW selection. IDs are opaque handles to verified serials in the
// discovery registry, never transient OS endpoint indexes or IP addresses.
struct Selection {
    Config config{};
    unsigned frames{};
    uint64_t target{}; // physical unit for local audio, group ID for a rack
    uint64_t revision{};
    std::array<uint64_t,6> serials{};
};
inline bool valid_selection(const Selection& s) {
    if (!channels(s.config) || !s.target || !s.revision) return false;
    if (s.frames!=32 && s.frames!=64 && s.frames!=128 && s.frames!=256) return false;
    for (unsigned i=0;i<s.serials.size();++i) {
        if (i>=s.config.count) {
            if (s.serials[i] || s.config.inputs[i]) return false;
            continue;
        }
        if (!s.serials[i]) return false;
        for (unsigned j=0;j<i;++j) if (s.serials[j]==s.serials[i]) return false;
    }
    return s.config.count!=1 || s.serials[0]==s.target;
}
inline bool same_selection(const Selection& a,const Selection& b) {
    return a.target==b.target && a.serials==b.serials && a.revision==b.revision &&
        a.frames==b.frames && a.config.path==b.config.path && a.config.rate==b.config.rate &&
        a.config.layout==b.config.layout && a.config.count==b.config.count &&
        a.config.inputs==b.config.inputs;
}

enum class Phase { stopped, preparing, running, draining };
enum class Reason {
    none, busy, invalid_selection, stale, changed, expired, clock, power, ownership,
    disconnected, format, transport, native_token, interrupted, stopped
};

struct Endpoint {
    uint32_t abi{}, token{}, flags{}, reread{};
    bool playback_posted{}, capture_posted{};
};
struct Report {
    Selection actual{};
    uint64_t attempt{}, sequence{}, expires_ms{}; // host monotonic time
    bool attached{}, clock_locked{}, power_admitted{}, owner_granted{}, exact_format{};
    bool active{}; // device acknowledgement, independent of OS readiness
    bool usb_device{}, wired_network{}, service_ready{}, group_synchronized{}, all_ac{};
    bool local_ac{}, tunnel_authorized{}, native_budget_verified{}, sai_stopped{};
    uint16_t native_session{}; // independent supervisor observation, never copied from the BAR
    Endpoint endpoint{};
};

struct Decision {
    Reason reason{};
    uint32_t heartbeat{}; // only a candidate reply for the matching offer
    bool deliver{};       // allow this callback to consume the current period
    bool teardown{};      // stop submitting, silence, drain and clear
};

// Drive from one serialized control queue. No device access, allocation,
// locks or UI lifecycle calls. Timeouts are checked even without new reports.
class Stream {
    Phase phase_=Phase::stopped;
    Selection selection_{};
    uint64_t attempt_{}, sequence_{}, deadline_{}, start_deadline_{};
    uint32_t token_{}, previous_token_{};
    uint64_t previous_target_{};
    Reason cause_=Reason::none;

    Decision revoke(Reason reason) {
        cause_=reason;
        phase_=Phase::draining;
        return {reason,0,false,true};
    }
public:
    Phase phase() const { return phase_; }
    Reason cause() const { return cause_; }
    uint64_t attempt() const { return attempt_; }
    Reason begin(const Selection& selection,uint64_t now_ms,uint64_t deadline_ms) {
        if (phase_!=Phase::stopped) return Reason::busy;
        if (!valid_selection(selection)) return Reason::invalid_selection;
        if (deadline_ms<=now_ms || attempt_==UINT64_MAX) return Reason::expired;
        selection_=selection;
        ++attempt_;
        start_deadline_=deadline_=deadline_ms;
        sequence_=0;
        token_=0;
        phase_=Phase::preparing;
        cause_=Reason::none;
        return cause_;
    }
    Decision tick(uint64_t now_ms) {
        if (phase_==Phase::draining) return {cause_,0,false,true};
        if (phase_==Phase::stopped) return {Reason::stopped};
        if (now_ms>=deadline_) return revoke(Reason::expired);
        return {Reason::none,0,phase_==Phase::running,false};
    }
    Decision observe(const Report& r,uint64_t now_ms) {
        const auto current=tick(now_ms);
        if (current.reason!=Reason::none) return current;
        if (r.attempt!=attempt_ || r.sequence<=sequence_) return {Reason::stale};
        if (r.expires_ms<=now_ms) return revoke(Reason::expired);
        if (!same_selection(selection_,r.actual)) return revoke(Reason::changed);
        if (!r.attached) return revoke(Reason::disconnected);
        if (!r.clock_locked) return revoke(Reason::clock);
        if (!r.power_admitted) return revoke(Reason::power);
        if (!r.owner_granted) return revoke(Reason::ownership);
        if (!r.exact_format) return revoke(Reason::format);
        uint32_t reply=0;
        bool active=r.active;
        switch (selection_.config.path) {
        case Path::usb:
            if (!r.usb_device) return revoke(Reason::transport);
            break;
        case Path::network:
            if (!r.wired_network || !r.service_ready ||
                (selection_.config.count>1 && (!r.group_synchronized || !r.all_ac)))
                return revoke(Reason::transport);
            break;
        case Path::native: {
            if (!r.local_ac || !r.native_budget_verified) return revoke(Reason::power);
            if (!r.tunnel_authorized || !r.sai_stopped) return revoke(Reason::transport);
            const auto& e=r.endpoint;
            if (!r.native_session || static_cast<uint16_t>(e.token)!=r.native_session)
                return revoke(Reason::native_token);
            if (!token_ && (e.flags!=3u ||
                (selection_.target==previous_target_ && e.token==previous_token_)))
                return revoke(Reason::native_token);
            reply=betty_driver_reply(e.abi,e.token,e.flags,e.reread,
                token_ ? token_ : e.token,selection_.config.rate,e.playback_posted,e.capture_posted,true);
            if (!reply) return revoke(Reason::native_token);
            token_=reply;
            previous_token_=reply;
            previous_target_=selection_.target;
            active=active && (e.flags&16u)!=0;
            break;
        }
        }
        if (!active && phase_==Phase::running) return revoke(Reason::interrupted);
        sequence_=r.sequence;
        // A valid offer alone must not extend the operator's start timeout.
        if (active) {
            phase_=Phase::running;
            deadline_=r.expires_ms;
        } else deadline_=r.expires_ms<start_deadline_ ? r.expires_ms : start_deadline_;
        return {Reason::none,reply,active,false};
    }
    Decision stop() {
        if (phase_==Phase::stopped) return {Reason::stopped};
        if (phase_==Phase::draining) return {cause_,0,false,true};
        return revoke(Reason::stopped);
    }
    bool drained(uint64_t attempt,bool quiesced,bool queues_empty) {
        if (phase_!=Phase::draining || attempt!=attempt_ || !quiesced || !queues_empty)
            return false;
        phase_=Phase::stopped;
        return true;
    }
};
} // namespace betty
