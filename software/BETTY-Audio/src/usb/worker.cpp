// SPDX-License-Identifier: MIT
#include "worker.hpp"
#include <avrt.h>
#include <stdexcept>
#include <utility>

namespace betty::usb {
namespace {
Driver& required(const std::unique_ptr<Driver>& driver) {
    if(!driver) throw std::invalid_argument("USB driver required");
    return *driver;
}
}
Worker::Worker():Worker(make_wasapi()) {}
Worker::Worker(std::unique_ptr<Driver> driver,bool multimedia)
    :driver_(std::move(driver)),session_(required(driver_)),enable_mmcss_(multimedia) {
    cancel_=CreateEventW(nullptr,TRUE,FALSE,nullptr);
    changed_=CreateEventW(nullptr,FALSE,FALSE,nullptr);
    prepared_=CreateEventW(nullptr,FALSE,FALSE,nullptr);
    if(!cancel_ || !changed_ || !prepared_) {
        for(auto handle:{cancel_,changed_,prepared_}) if(handle) CloseHandle(handle);
        throw std::runtime_error("USB worker event allocation failed");
    }
}
Worker::~Worker() {
    stop();
    for(auto handle:{cancel_,changed_,prepared_}) CloseHandle(handle);
}

Reason Worker::start(const Selection& s,const Binding& b,uint64_t deadline,Audio& audio) {
    if(thread_.joinable()) return Reason::busy;
    if(!matches(s,b)) return Reason::invalid_selection;
    ResetEvent(cancel_);
    ResetEvent(changed_);
    ResetEvent(prepared_);
    result_={};
    head_=tail_=0;
    overflow_=false;
    thread_=std::thread(&Worker::run,this,s,b,deadline,std::ref(audio));
    if(WaitForSingleObject(prepared_,INFINITE)!=WAIT_OBJECT_0) {
        stop();
        return Reason::transport;
    }
    if(initial_!=Reason::none) thread_.join();
    return initial_;
}
bool Worker::post(const Report& report) {
    if(!running() || report.attempt!=attempt_) return false;
    const unsigned head=head_.load(std::memory_order_relaxed);
    if(head-tail_.load(std::memory_order_acquire)>=reports_.size()) {
        // Do not skip any pending revocation in order to accept a newer lease.
        overflow_.store(true,std::memory_order_release);
        SetEvent(cancel_);
        return false;
    }
    reports_[head%reports_.size()]=report;
    head_.store(head+1,std::memory_order_release);
    SetEvent(changed_);
    return true;
}
Summary Worker::stop() {
    if(thread_.joinable()) {
        SetEvent(cancel_);
        thread_.join();
    }
    return result_;
}
void Worker::run(const Selection& s,const Binding& b,uint64_t deadline,Audio& audio) noexcept {
    const auto com=CoInitializeEx(nullptr,COINIT_MULTITHREADED);
    if(FAILED(com)) {
        result_.reason=initial_=Reason::transport;
        result_.result=com;
        SetEvent(prepared_);
        return;
    }
    HANDLE priority=nullptr;
    bool notified=false;
    try {
        initial_=session_.prepare(s,b,deadline);
        attempt_=session_.attempt();
        running_.store(initial_==Reason::none,std::memory_order_release);
        SetEvent(prepared_);
        notified=true;
        if(initial_==Reason::none && enable_mmcss_) {
            DWORD task=0;
            priority=AvSetMmThreadCharacteristicsW(L"Pro Audio",&task);
            result_.multimedia=priority!=nullptr;
        }
        const HANDLE wake[]={cancel_,changed_};
        while(session_.phase()!=Phase::stopped) {
            if(WaitForSingleObject(cancel_,0)!=WAIT_TIMEOUT) break;
            auto tail=tail_.load(std::memory_order_relaxed);
            // Consume a bounded snapshot of the queue before the next packet.
            const unsigned end=head_.load(std::memory_order_acquire);
            while(tail!=end && session_.phase()!=Phase::stopped) {
                session_.observe(reports_[tail%reports_.size()]);
                tail_.store(++tail,std::memory_order_release);
            }
            if(session_.phase()==Phase::preparing) {
                if(WaitForMultipleObjects(2,wake,FALSE,2)==WAIT_FAILED) break;
                session_.poll();
            } else if(session_.phase()==Phase::running) {
                session_.service(audio,cancel_,2);
            }
        }
        session_.stop();
        result_.reason=initial_!=Reason::none ? initial_ :
            (overflow_ ? Reason::interrupted : session_.cause());
        if(initial_==Reason::none || initial_==Reason::format || initial_==Reason::transport) {
            result_.result=session_.error();
            result_.stats=session_.stats();
        }
    } catch(...) {
        session_.stop();
        result_.reason=Reason::transport;
        result_.result=E_FAIL;
        if(!notified) { initial_=Reason::transport; SetEvent(prepared_); }
    }
    running_.store(false,std::memory_order_release);
    if(priority) AvRevertMmThreadCharacteristics(priority);
    CoUninitialize();
}
} // namespace betty::usb
