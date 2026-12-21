// SPDX-License-Identifier: MIT
#pragma once
#include "wasapi.hpp"
#include <atomic>
#include <thread>

namespace betty::usb {
struct Summary {
    Reason reason=Reason::stopped;
    HRESULT result=S_OK;
    Stats stats{};
    bool multimedia=false;
};

// One control producer, one dedicated COM/audio thread. Never call start,
// post or stop from a callback. The service must own Audio until stop returns.
class Worker {
    std::unique_ptr<Driver> driver_;
    Session session_;
    std::thread thread_;
    HANDLE cancel_=nullptr, changed_=nullptr, prepared_=nullptr;
    std::array<Report,32> reports_{};
    std::atomic<unsigned> head_{0},tail_{0};
    std::atomic<bool> running_{false},overflow_{false};
    Summary result_{};
    Reason initial_=Reason::stopped;
    uint64_t attempt_=0;
    bool enable_mmcss_=true;
    void run(const Selection&,const Binding&,uint64_t,Audio&) noexcept;
public:
    Worker();
    explicit Worker(std::unique_ptr<Driver> driver,bool multimedia=true);
    ~Worker();
    Worker(const Worker&)=delete;
    Worker& operator=(const Worker&)=delete;

    // Blocks for endpoint preparation on the service control thread only.
    // A successful start still needs a fresh, matching active device report.
    Reason start(const Selection&,const Binding&,uint64_t deadline_ms,Audio&);
    uint64_t attempt() const { return attempt_; }
    bool running() const { return running_.load(std::memory_order_acquire); }
    bool post(const Report&);
    Summary stop();
};
} // namespace betty::usb
