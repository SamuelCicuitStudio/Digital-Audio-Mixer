// SPDX-License-Identifier: MIT
#pragma once
#include "stream.hpp"
#include "usb/format.hpp"
#include <chrono>
#include <string>

namespace betty::usb {
// Endpoint IDs come from MMDevice. Only the authenticated control path can
// associate a serial with a PnP container. Never pick by friendly name.
struct Binding {
    uint64_t serial{};
    GUID container{};
    std::wstring capture, playback;
};
inline bool matches(const Selection& s, const Binding& b) {
    auto n=channels(s.config);
    return valid_selection(s) && s.config.path==Path::usb && s.target==b.serial &&
        !IsEqualGUID(b.container,GUID_NULL) &&
        (n->capture!=0)==!b.capture.empty() && (n->playback!=0)==!b.playback.empty() &&
        b.capture!=b.playback;
}

// Samples are signed 24-bit values in int32_t. The array follows DAW order,
// compact in Direct, fixed in Universal. Valid for this callback only.
struct Block {
    std::array<Frame,256> pcm{};
    unsigned frames{}, channels{};
    uint64_t position{};
    bool silent{}, discontinuity{}, timestamp_error{};
};
struct Audio {
    virtual void capture(const Block& data) noexcept=0;
    // Return false for an underrun. No partial buffer will be sent.
    virtual bool playback(Block& data) noexcept=0;
protected:
    ~Audio()=default;
};
struct Stats {
    uint64_t captured{}, rendered{}, gaps{}, bad_time{}, underruns{};
};
enum class Event { capture, playback, idle, cancelled, failed };
struct Driver {
    virtual HRESULT configure(const Selection&,const Binding&)=0;
    virtual HRESULT start()=0;
    virtual Event wait(DWORD timeout_ms,HANDLE cancel)=0;
    virtual HRESULT read(Block&)=0;
    virtual HRESULT write(const Block&,bool silence)=0;
    virtual HRESULT close()=0;
    virtual uint64_t now() const {
        using namespace std::chrono;
        return static_cast<uint64_t>(duration_cast<milliseconds>(
            steady_clock::now().time_since_epoch()).count());
    }
    virtual ~Driver()=default;
};

// Use a single audio worker for the lifetime of both objects. The owner
// posts reports to that worker and signals cancel on shutdown or revoke.
class Session {
    Driver& driver_;
    Stream gate_;
    Block block_{};
    Stats stats_{};
    unsigned frames_{}, outputs_{};
    uint64_t deadline_{};
    HRESULT error_=S_OK;
    Reason cause_=Reason::none;
    Reason finish(Reason why,HRESULT hr=S_OK) {
        cause_=why;
        error_=hr;
        gate_.stop();
        const auto closed=driver_.close();
        if(FAILED(closed) && SUCCEEDED(error_)) error_=closed;
        // close() releases both clients and event handles, even on removal.
        gate_.drained(gate_.attempt(),true,true);
        block_={};
        return cause_;
    }
public:
    explicit Session(Driver& driver):driver_(driver) {}
    Session(const Session&)=delete;
    Session& operator=(const Session&)=delete;
    ~Session() { stop(); }
    uint64_t attempt() const { return gate_.attempt(); }
    Phase phase() const { return gate_.phase(); }
    HRESULT error() const { return error_; }
    Reason cause() const { return cause_; }
    const Stats& stats() const { return stats_; }
    Reason prepare(const Selection& s,const Binding& b,uint64_t expires_ms) {
        if(phase()!=Phase::stopped) return Reason::busy;
        if(!matches(s,b)) return Reason::invalid_selection;
        const auto reason=gate_.begin(s,driver_.now(),expires_ms);
        if(reason!=Reason::none) return reason;
        stats_={};
        error_=S_OK;
        cause_=Reason::none;
        frames_=s.frames;
        outputs_=channels(s.config)->playback;
        deadline_=expires_ms;
        const auto hr=driver_.configure(s,b);
        if(FAILED(hr)) return finish(hr==AUDCLNT_E_UNSUPPORTED_FORMAT ?
            Reason::format : Reason::transport,hr);
        return poll();
    }
    Reason observe(const Report& r) {
        const auto before=phase();
        const auto d=gate_.observe(r,driver_.now());
        if(d.teardown) return finish(d.reason);
        if(d.reason!=Reason::none) return d.reason;
        if(d.deliver) deadline_=r.expires_ms;
        if(d.deliver && before==Phase::preparing) {
            const auto hr=driver_.start();
            if(FAILED(hr)) return finish(Reason::transport,hr);
            return poll();
        }
        return Reason::none;
    }
    Reason poll() {
        const auto d=gate_.tick(driver_.now());
        return d.teardown ? finish(d.reason) : d.reason;
    }
    Reason stop() {
        return phase()==Phase::stopped ? Reason::stopped : finish(Reason::stopped);
    }
    // Service at most one packet. Return to the control queue between
    // packets even if the capture device has a backlog.
    Reason service(Audio& audio,HANDLE cancel=nullptr,DWORD limit_ms=5) {
        const auto now=driver_.now();
        const auto d=gate_.tick(now);
        if(d.teardown) return finish(d.reason);
        if(!d.deliver) return d.reason;
        const auto remaining=deadline_-now;
        const auto event=driver_.wait(remaining<limit_ms ?
            static_cast<DWORD>(remaining) : limit_ms,cancel);
        if(event==Event::cancelled) return stop();
        if(event==Event::failed) return finish(Reason::disconnected,E_FAIL);
        if(const auto reason=poll();reason!=Reason::none) return reason;
        if(event==Event::idle) return Reason::none;
        block_={};
        if(event==Event::capture) {
            const auto hr=driver_.read(block_);
            if(hr==AUDCLNT_S_BUFFER_EMPTY) return Reason::none;
            if(FAILED(hr)) return finish(Reason::disconnected,hr);
            if(const auto reason=poll();reason!=Reason::none) return reason;
            stats_.captured+=block_.frames;
            if(block_.discontinuity) ++stats_.gaps;
            if(block_.timestamp_error) ++stats_.bad_time;
            audio.capture(block_);
        } else {
            block_.frames=frames_;
            block_.channels=outputs_;
            block_.position=stats_.rendered;
            const bool ready=audio.playback(block_);
            if(const auto reason=poll();reason!=Reason::none) return reason;
            if(cancel && WaitForSingleObject(cancel,0)!=WAIT_TIMEOUT) return stop();
            if(!ready) ++stats_.underruns;
            const auto hr=driver_.write(block_,!ready || block_.silent);
            if(FAILED(hr)) return finish(Reason::transport,hr);
            stats_.rendered+=frames_;
        }
        return Reason::none;
    }
};
} // namespace betty::usb
