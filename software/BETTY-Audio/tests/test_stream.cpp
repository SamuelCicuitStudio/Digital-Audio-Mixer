// SPDX-License-Identifier: MIT
#include "stream.hpp"
#include "channel_map.hpp"
#include <cstdio>
#include <cstdlib>

using namespace betty;
#define CHECK(x) do { if (!(x)) { std::fprintf(stderr,"Failure on line %d\n",__LINE__); \
    std::exit(EXIT_FAILURE); } } while(false)

static Selection choose(Path path,unsigned count=1) {
    Selection s{{path,path==Path::network ? Layout::direct : Layout::universal,
                 48000,count,{}},128,count==1 ? 100u : 900u,4,{}};
    for(unsigned i=0;i<count;++i) {
        s.serials[i]=100+i;
        s.config.inputs[i]=255;
    }
    return s;
}
static Report ready(const Selection& s,const Stream& stream) {
    Report r{};
    r.actual=s;
    r.attempt=stream.attempt();
    r.sequence=1;
    r.expires_ms=25;
    r.attached=r.clock_locked=r.power_admitted=r.owner_granted=r.exact_format=true;
    r.active=s.config.path!=Path::native;
    r.usb_device=s.config.path==Path::usb;
    r.wired_network=r.service_ready=s.config.path==Path::network;
    r.all_ac=r.group_synchronized=s.config.count>1;
    r.local_ac=r.tunnel_authorized=r.native_budget_verified=r.sai_stopped=s.config.path==Path::native;
    const uint32_t token=(s.config.rate==48000 ? 0xb1000000u : 0xb1010000u) | 99u;
    r.native_session=99;
    r.endpoint={BETTY_ABI_V1,token,3,token,true,true};
    return r;
}
static void check_stopped(const Decision& d,Reason reason) {
    CHECK(!d.deliver && d.reason==reason && d.teardown && !d.heartbeat);
}
static void lifecycle(Selection s) {
    Stream stream;
    CHECK(stream.begin(s,0,10)==Reason::none);
    CHECK(!stream.tick(1).deliver);
    auto r=ready(s,stream);
    auto d=stream.observe(r,2);
    if (s.config.path==Path::native) {
        CHECK(!d.deliver && !d.teardown && d.heartbeat==r.endpoint.token);
        ++r.sequence;
        r.endpoint.flags=7;
        d=stream.observe(r,3);
        CHECK(!d.deliver && d.heartbeat==r.endpoint.token);
        ++r.sequence;
        r.active=true;
        r.endpoint.flags=23;
        d=stream.observe(r,4);
        CHECK(d.heartbeat==r.endpoint.token);
    } else CHECK(!d.heartbeat);
    CHECK(d.deliver && stream.phase()==Phase::running);
    CHECK(stream.begin(choose(Path::usb),4,30)==Reason::busy);
    CHECK(stream.observe(r,5).reason==Reason::stale);
    CHECK(stream.tick(24).deliver);
    check_stopped(stream.tick(25),Reason::expired);
    CHECK(!stream.drained(r.attempt+1,true,true));
    CHECK(!stream.drained(r.attempt,false,true));
    CHECK(!stream.drained(r.attempt,true,false));
    CHECK(stream.begin(s,25,30)==Reason::busy);
    CHECK(stream.drained(r.attempt,true,true));
    CHECK(!stream.tick(26).deliver);
    CHECK(stream.begin(s,26,50)==Reason::none);
    ++r.sequence;
    r.expires_ms=1000;
    CHECK(stream.observe(r,27).reason==Reason::stale);
    CHECK(stream.phase()==Phase::preparing);
    if (s.config.path==Path::native) {
        auto repeated=ready(s,stream);
        repeated.expires_ms=50;
        check_stopped(stream.observe(repeated,28),Reason::native_token);
    } else check_stopped(stream.stop(),Reason::stopped);
}
template<class Edit>
static void fail_after_start(Selection s, Edit edit, Reason reason) {
    Stream stream;
    CHECK(stream.begin(s,0,15)==Reason::none);
    auto r=ready(s,stream);
    stream.observe(r,1);
    ++r.sequence;
    r.active=true;
    r.endpoint.flags=23;
    CHECK(stream.observe(r,2).deliver);
    edit(r);
    ++r.sequence;
    check_stopped(stream.observe(r,3),reason);
    CHECK(stream.phase()==Phase::draining && stream.cause()==reason);
    check_stopped(stream.observe(ready(choose(Path::usb),stream),4),reason);
}
static void channel_order() {
    using namespace betty::routing;
    auto rack=choose(Path::network,6);
    auto capture=map(rack.config,Direction::capture);
    auto playback=map(rack.config,Direction::playback);
    CHECK(capture && capture->count==48 && playback && playback->count==24);
    CHECK(capture->slots[8].member==1 && capture->slots[8].number==1);
    CHECK(playback->slots[23].member==5 && playback->slots[23].number==12);
    for(unsigned mask=0;mask<4096;++mask) {
        for(unsigned member=0;member<6;++member)
            rack.config.inputs[member]=((mask<<member)|(mask>>(12-member)))&4095u;
        capture=map(rack.config,Direction::capture);
        playback=map(rack.config,Direction::playback);
        unsigned inputs=0, outputs=0;
        for(unsigned member=0;member<6;++member) for(unsigned pin=1;pin<=12;++pin) {
            bool input=(rack.config.inputs[member]&(1u<<(pin-1)))!=0;
            const auto& layout=input ? capture : playback;
            unsigned index=input ? inputs++ : outputs++;
            CHECK(layout && index<layout->count);
            const auto& slot=layout->slots[index];
            CHECK(slot.source==Source::flex && slot.enabled && slot.member==member && slot.number==pin);
        }
        CHECK((capture ? capture->count : 0)==inputs);
        CHECK((playback ? playback->count : 0)==outputs);
        auto local=choose(Path::native);
        local.config.inputs[0]=mask;
        capture=map(local.config,Direction::capture);
        playback=map(local.config,Direction::playback);
        CHECK(capture && playback && capture->count==12 && playback->count==12);
        for(unsigned pin=0;pin<12;++pin) {
            CHECK(capture->slots[pin].enabled==bool(mask&(1u<<pin)));
            CHECK(playback->slots[pin].enabled!=capture->slots[pin].enabled);
            CHECK(capture->slots[pin].number==pin+1 && playback->slots[pin].number==pin+1);
        }
    }
}
int main() {
    channel_order();
    for(auto path:{Path::usb,Path::network,Path::native}) {
        auto s=choose(path);
        for(auto frames:{32u,64u,128u,256u}) for(auto rate:{48000u,96000u}) {
            s.frames=frames;
            s.config.rate=rate;
            lifecycle(s);
        }
        fail_after_start(s,[](Report& r){r.actual.revision++;},Reason::changed);
        fail_after_start(s,[](Report& r){r.actual.config.inputs[0]^=1;},Reason::changed);
        fail_after_start(s,[](Report& r){r.actual.serials[0]++;},Reason::changed);
        fail_after_start(s,[](Report& r){r.attached=false;},Reason::disconnected);
        fail_after_start(s,[](Report& r){r.power_admitted=false;},Reason::power);
        fail_after_start(s,[](Report& r){r.clock_locked=false;},Reason::clock);
        fail_after_start(s,[](Report& r){r.exact_format=false;},Reason::format);
        fail_after_start(s,[](Report& r){r.owner_granted=false;},Reason::ownership);
        fail_after_start(s,[](Report& r){r.active=false;},Reason::interrupted);
        fail_after_start(s,[](Report& r){r.expires_ms=3;},Reason::expired);
    }
    auto rack=choose(Path::network,6);
    lifecycle(rack);
    fail_after_start(rack,[](Report& r){r.service_ready=false;},Reason::transport);
    fail_after_start(rack,[](Report& r){r.all_ac=false;},Reason::transport);
    fail_after_start(rack,[](Report& r){r.wired_network=false;},Reason::transport);
    fail_after_start(rack,[](Report& r){r.group_synchronized=false;},Reason::transport);
    rack.serials[4]=rack.serials[2];
    CHECK(!valid_selection(rack));
    CHECK(!valid_selection(choose(Path::usb,2)));
    CHECK(!valid_selection(choose(Path::native,2)));
    auto usb=choose(Path::usb);
    fail_after_start(usb,[](Report& r){r.usb_device=false;},Reason::transport);
    usb.config.layout=Layout::stereo;
    lifecycle(usb);
    usb.config.layout=Layout::direct;
    lifecycle(usb);
    usb.frames=31;
    CHECK(!valid_selection(usb));
    auto pcie=choose(Path::native);
    fail_after_start(pcie,[](Report& r){r.native_budget_verified=false;},Reason::power);
    fail_after_start(pcie,[](Report& r){r.local_ac=false;},Reason::power);
    fail_after_start(pcie,[](Report& r){r.tunnel_authorized=false;},Reason::transport);
    fail_after_start(pcie,[](Report& r){r.sai_stopped=false;},Reason::transport);
    fail_after_start(pcie,[](Report& r){r.endpoint.capture_posted=false;},Reason::native_token);
    fail_after_start(pcie,[](Report& r){r.endpoint.reread++;},Reason::native_token);
    fail_after_start(pcie,[](Report& r){r.native_session=0;},Reason::native_token);
    fail_after_start(pcie,[](Report& r){r.native_session++;},Reason::native_token);
    fail_after_start(pcie,[](Report& r){r.endpoint.flags=7;},Reason::interrupted);
    Stream stream;
    CHECK(stream.begin(pcie,5,15)==Reason::none);
    auto r=ready(pcie,stream);
    r.expires_ms=10;
    CHECK(stream.observe(r,6).heartbeat);
    ++r.sequence;
    r.expires_ms=50;
    CHECK(stream.observe(r,9).heartbeat);
    CHECK(!stream.tick(10).teardown);
    check_stopped(stream.tick(15),Reason::expired);
    std::puts("PASS stream lifecycle, transport loss, stale callbacks, 4096 rack and native maps");
}
