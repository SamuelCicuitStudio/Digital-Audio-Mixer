// SPDX-License-Identifier: MIT
#include "ethernet/session.hpp"
#include <cstdio>
#include <cstdlib>
using namespace betty;
using namespace betty::ethernet;
#define CHECK(x) do { if(!(x)) {std::fprintf(stderr,"UDP failure at line %d\n",__LINE__); std::exit(EXIT_FAILURE);} } while(false)
namespace {
constexpr auto local="127.0.0.1";
constexpr auto remote="127.0.0.2";
Report grant(const Selection& s,const Session& session) {
    Report r{};
    r.actual=s;
    r.attempt=session.attempt();
    r.sequence=1;
    r.expires_ms=now_ms()+5000;
    r.attached=r.clock_locked=r.power_admitted=r.owner_granted=r.exact_format=true;
    r.active=r.wired_network=r.service_ready=r.group_synchronized=r.all_ac=true;
    return r;
}
void exercise(unsigned rate,unsigned units) {
    Udp peer;
    CHECK(peer.open(remote,local));
    Selection s{{Path::network,Layout::direct,rate,units,{}},128,19,7,{}};
    Route route{local,remote,15,UINT64_MAX,{}};
    for(unsigned i=0;i<units;++i) {
        s.serials[i]=19+i;
        s.config.inputs[i]=0xff;
        route.blocks[i]=units-i-1;
    }
    Session session;
    if(units>1) {
        auto dup=route;
        dup.blocks[0]=dup.blocks[1];
        CHECK(session.prepare(s,dup,now_ms()+5000)==Reason::invalid_selection);
    }
    CHECK(session.prepare(s,route,now_ms()+5000)==Reason::none);
    Samples raw{},daw{};
    for(unsigned i=0;i<maxSlots;++i) raw[i]=500+i;
    CHECK(session.send(raw,0,13)==Result::inactive);
    auto r=grant(s,session);
    CHECK(session.observe(r,route.generation)==Reason::none);
    Datagram packet{};
    auto send=[&](uint32_t gen,uint64_t stamp) {
        CHECK(encode(packet,{gen,rate,maxSlots},Direction::capture,stamp,raw));
        CHECK(peer.send(packet)==Io::success);
    };
    send(14,UINT64_MAX);
    send(15,0);
    send(15,0);
    send(15,UINT64_MAX);
    const auto end=now_ms()+2000;
    while(session.stats().received+session.stats().refused<4 && now_ms()<end) {
        CHECK(session.receive()==Result::ok);
        Sleep(1);
    }
    CHECK(session.stats().received==2 && session.stats().refused==2);
    for(unsigned frame=0;frame<2;++frame) {
        CHECK(session.pop(daw)==Result::ok);
        for(unsigned i=0;i<maxSlots;++i)
            CHECK(daw[i]==(i<units*8 ? raw[route.blocks[i/8]*12+i%8] : 0));
    }
    CHECK(session.pop(daw)==Result::silent && daw==Samples{} && session.stats().missing==1);
    CHECK(session.send(raw,10,10)==Result::late);
    CHECK(session.send(raw,10,266)==Result::late);
    CHECK(session.send(raw,UINT64_MAX-4,3)==Result::ok);
    CHECK(session.send(raw,UINT64_MAX-4,3)==Result::late);
    CHECK(session.send(raw,0,2)==Result::late);
    const auto deadline=now_ms()+2000;
    Io result=Io::would_block;
    while(result==Io::would_block && now_ms()<deadline) {
        result=peer.receive(packet);
        if(result==Io::would_block) Sleep(1);
    }
    CHECK(result==Io::success && packet.size==312);
    const auto p=packet.bytes.data();
    CHECK(read32(p)==0x42500102u && read32(p+4)==15 && read32(p+16)==3);
    for(unsigned i=0;i<maxSlots;++i) {
        const auto value=read32(p+headerBytes+4*i);
        const bool enabled=i/12<units && i%12>=8;
        const unsigned slot=enabled ? (units-1-i/12)*4+i%12-8 : 0;
        CHECK(value==(enabled ? static_cast<uint32_t>(raw[slot])<<8 : 0u));
    }
    ++r.sequence;
    CHECK(session.observe(r,16)==Reason::changed);
    CHECK(session.pop(daw)==Result::inactive && daw==Samples{});
    CHECK(session.send(raw,10,11)==Result::inactive);
    CHECK(session.prepare(s,route,now_ms()+5000)==Reason::none);
    CHECK(session.observe(r,15)==Reason::stale);
    r=grant(s,session);
    r.wired_network=false;
    CHECK(session.observe(r,15)==Reason::transport);
    CHECK(session.phase()==Phase::stopped);
}
}
int main() {
    Udp bad;
    CHECK(!bad.open("0.0.0.0",remote) && !bad.open(local,"224.0.0.1") && !bad.open(local,local));
    for(unsigned rate:{48000u,96000u}) for(unsigned units:{1u,2u,6u}) exercise(rate,units);
    std::puts("PASS Winsock BP1 loopback, 72 slots, 1/2/6 units, both rates, expiry window, reorder, gaps and restart");
}
