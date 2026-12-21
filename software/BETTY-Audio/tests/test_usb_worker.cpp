// SPDX-License-Identifier: MIT
#include "usb/worker.hpp"
#include <cstdio>
#include <cstdlib>
using namespace betty;
using namespace betty::usb;
#define CHECK(x) do { if(!(x)) {std::fprintf(stderr,"USB worker failure at line %d\n",__LINE__); std::exit(EXIT_FAILURE);} } while(false)
namespace {
struct DeviceDouble final:Driver {
    DWORD thread_id=0;
    unsigned closes=0;
    unsigned packets=0;
    HANDLE sent=CreateEventW(nullptr,FALSE,FALSE,nullptr);
    ~DeviceDouble() override { CloseHandle(sent); }
    HRESULT configure(const Selection&,const Binding&) override {
        thread_id=GetCurrentThreadId();
        packets=0;
        return S_OK;
    }
    HRESULT start() override {
        CHECK(thread_id==GetCurrentThreadId());
        return S_OK;
    }
    HRESULT close() override {
        CHECK(thread_id==GetCurrentThreadId());
        ++closes;
        return S_OK;
    }
    Event wait(DWORD ms,HANDLE cancel) override {
        CHECK(thread_id==GetCurrentThreadId() && cancel);
        if(!packets) return Event::capture;
        if(packets==1) return Event::playback;
        return WaitForSingleObject(cancel,ms)==WAIT_OBJECT_0 ? Event::cancelled : Event::idle;
    }
    HRESULT read(Block& block) override {
        ++packets;
        block.frames=64; block.channels=2; block.pcm[3][1]=230;
        return S_OK;
    }
    HRESULT write(const Block& block,bool silent) override {
        ++packets;
        CHECK(!silent && block.frames==64 && block.channels==2 && block.pcm[5][0]==230);
        SetEvent(sent);
        return S_OK;
    }
};
struct Client final:Audio {
    int32_t sample=0;
    void capture(const Block& b) noexcept override { sample=b.pcm[3][1]; }
    bool playback(Block& b) noexcept override { b.pcm[5][0]=sample; return true; }
};
void await_stop(Worker& worker,const Driver& driver) {
    const auto timeout=driver.now()+4000;
    while(worker.running() && driver.now()<timeout) Sleep(1);
    CHECK(!worker.running());
}
}
int main() {
    const Selection s{{Path::usb,Layout::stereo,48000,1,{0xff}},64,18,2,{18}};
    const Binding b{18,{0x12345678,0,0,{}},L"input",L"output"};
    Client client;
    auto mock=std::make_unique<DeviceDouble>();
    auto& d=*mock;
    Worker worker(std::move(mock),false);
    CHECK(worker.start(s,b,d.now()+5000,client)==Reason::none);
    CHECK(worker.running() && worker.attempt()==1 && d.thread_id!=GetCurrentThreadId());
    Report r{};
    r.actual=s;
    r.sequence=1;
    r.attached=r.clock_locked=r.power_admitted=r.owner_granted=r.exact_format=true;
    r.active=r.usb_device=true;
    r.expires_ms=d.now()+5000;
    CHECK(!worker.post(r));
    r.attempt=worker.attempt();
    CHECK(worker.post(r));
    CHECK(WaitForSingleObject(d.sent,4000)==WAIT_OBJECT_0);
    r.owner_granted=false; ++r.sequence;
    CHECK(worker.post(r));
    await_stop(worker,d);
    auto result=worker.stop();
    CHECK(result.reason==Reason::ownership && result.stats.captured==64 &&
          result.stats.rendered==64 && d.closes==1);
    CHECK(worker.start(s,b,d.now()+100,client)==Reason::none);
    CHECK(!worker.post(r) && worker.attempt()==2);
    await_stop(worker,d);
    result=worker.stop();
    CHECK(result.reason==Reason::expired && d.closes==2 && d.packets==0);
    CHECK(worker.start(s,b,d.now()+5000,client)==Reason::none);
    CHECK(worker.stop().reason==Reason::stopped && d.closes==3);
    CHECK(worker.start(s,b,0,client)==Reason::expired);
    CHECK(worker.stop().reason==Reason::expired && d.closes==3);
    std::puts("PASS Windows USB worker, one COM thread, callbacks, grant loss, cancel, expiry and restart");
}
