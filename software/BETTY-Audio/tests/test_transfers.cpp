// SPDX-License-Identifier: MIT
#include "pcie/transfers.hpp"
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iomanip>

using namespace betty;
using namespace betty::pcie;
#define CHECK(x) do { if(!(x)) { std::fprintf(stderr,"PCIe transfer failure at line %d\n",__LINE__); std::exit(EXIT_FAILURE); } } while(false)

namespace {
Report start(Transfers& io,unsigned rate,unsigned frames,uint16_t session=2) {
    const Selection s{{Path::native,Layout::universal,rate,1,{1}},frames,42,7,{42}};
    CHECK(io.begin(s,1,45)==Reason::none);
    Report r{};
    r.actual=s;
    r.attempt=io.attempt();
    r.sequence=1;
    r.expires_ms=40;
    r.attached=r.clock_locked=r.power_admitted=r.owner_granted=r.exact_format=true;
    r.local_ac=r.tunnel_authorized=r.native_budget_verified=r.sai_stopped=true;
    const auto token=(rate==96000 ? 0xb1010000u : 0xb1000000u)|session;
    r.native_session=session;
    r.endpoint={BETTY_ABI_V1,token,3,token,true,true};
    CHECK(io.observe(r,2).heartbeat==token);
    Ticket prime{},empty{};
    Packet p{};
    CHECK(io.playback(prime,p,12,3)==Result::ok);
    CHECK(betty_get32(p.data())==token && betty_get32(p.data()+4)==0);
    CHECK(io.playback(empty,p,12,3)==Result::busy && !empty.number);
    CHECK(io.played(prime,p.size(),true,3)==Result::ok);
    r.endpoint.flags=23;
    r.active=true;
    ++r.sequence;
    CHECK(io.observe(r,4).deliver);
    return r;
}

Packet make_packet(uint32_t token,unsigned offset) {
    Packet data{};
    for(unsigned i=0;i<BETTY_PERIOD;++i) {
        auto* p=data.data()+i*BETTY_FRAME_BYTES;
        betty_put32(p,token);
        betty_put32(p+4,offset+i);
        betty_put32(p+8,(offset+i+1)<<8);
        betty_put32(p+56,0xffffffe0u+offset+i);
    }
    return data;
}

void ordered(unsigned rate,unsigned frames) {
    Transfers io;
    auto r=start(io,rate,frames);
    std::array<int32_t,256> left{},right{};
    Planes<int32_t> output{};
    Planes<const int32_t> input{};
    output.attempt=input.attempt=r.attempt;
    output.channels[0]={left.data(),frames};
    input.channels[1]={right.data(),frames};
    for(unsigned i=0;i<frames;++i) right[i]=int32_t((i+1)*256);
    Ticket old{};
    uint64_t first=0;
    for(unsigned batch=0;batch<3;++batch) {
        std::array<Ticket,8> rx{},tx{};
        Packet data{};
        for(unsigned i=0;i<8;++i) {
            if((i*32)%frames==0) CHECK(io.submit(input,14)==Result::ok);
            CHECK(io.playback(tx[i],data,18,14)==Result::ok);
            CHECK(betty_get32(data.data()+4)==(batch*8+i+1)*32);
            CHECK(betty_get32(data.data()+12)==uint32_t(right[(i*32)%frames]));
            CHECK(io.capture(rx[i],18,14)==Result::ok);
        }
        Ticket extra{};
        CHECK(io.pending()==16);
        CHECK(io.playback(extra,data,18,14)==Result::busy && !extra.number && data==Packet{});
        CHECK(io.capture(extra,18,14)==Result::busy && !extra.number);
        if(batch) CHECK(io.recorded(old,nullptr,0,false,14)==Result::stale);
        CHECK(io.recorded(tx[0],nullptr,0,false,14)==Result::stale);
        CHECK(io.played(rx[0],0,false,14)==Result::stale && io.pending()==16);
        left.fill(-1);
        for(unsigned i=8;i>0;--i) {
            data=make_packet(r.endpoint.token,(batch*8+i-1)*32);
            CHECK(io.recorded(rx[i-1],&data,data.size(),true,14)==Result::ok);
            data={}; // The OS is allowed to recycle the returned buffer.
            CHECK(io.played(tx[i-1],data.size(),true,14)==Result::ok);
            CHECK(io.played(tx[i-1],data.size(),true,14)==Result::stale);
            if(i>1) CHECK(io.read(output,first,14)==Result::more && left[0]==-1);
        }
        CHECK(!io.pending());
        CHECK(io.capture(extra,18,14)==Result::busy); // completed but still unread
        old=rx[0];
        for(unsigned off=0;off<256;off+=frames) {
            CHECK(io.read(output,first,14)==Result::ready);
            CHECK(first==0xffffffe0ull+batch*256+off);
            for(unsigned i=0;i<frames;++i)
                CHECK(left[i]==int32_t((batch*256+off+i+1)*256));
        }
        CHECK(io.read(output,first,14)==Result::more);
    }
    io.stop();
    CHECK(!io.drained(r.attempt,false) && io.drained(r.attempt,true));
}

void withdrawal(const char* path) {
    std::ifstream file(path);
    Packet p{};
    for(int packet=0;packet<2;++packet) for(unsigned i=0;i<p.size();i+=8) {
        uint64_t word;
        CHECK(file>>std::hex>>word);
        for(unsigned k=0;k<8;++k) p[i+k]=uint8_t(word>>(8*k));
    }
    Transfers io;
    auto r=start(io,96000,32);
    Ticket a{},b{},c{};
    CHECK(io.capture(a,12,5)==Result::ok);
    CHECK(io.capture(b,12,5)==Result::ok);
    CHECK(io.capture(c,12,5)==Result::ok);
    CHECK(io.recorded(a,&p,p.size(),true,6)==Result::ok);
    Planes<int32_t> out{};
    out.attempt=r.attempt;
    std::array<int32_t,32> left{};
    out.channels[0]={left.data(),32};
    uint64_t first=0;
    CHECK(io.read(out,first,6)==Result::ready && first==betty_get32(p.data()+56));
    CHECK(left[16]!=0);
    CHECK(io.recorded(b,&p,p.size(),true,6)==Result::ok);
    ++r.sequence;
    r.owner_granted=false;
    const auto d=io.observe(r,7);
    CHECK(d.teardown && !d.heartbeat && !d.deliver);
    left.fill(-1);
    CHECK(io.read(out,first,7)==Result::inactive && left[0]==-1);
    CHECK(io.pending()==1 && !io.drained(r.attempt,true));
    CHECK(io.recorded(c,nullptr,0,false,8)==Result::inactive);
    CHECK(!io.pending() && io.drained(r.attempt,true));

    const auto next=start(io,96000,32,3);
    Ticket fresh{};
    CHECK(io.capture(fresh,10,5)==Result::ok && fresh.number==a.number);
    CHECK(io.recorded(a,&p,p.size(),true,6)==Result::stale);
    CHECK(io.read(out,first,6)==Result::stale && left[0]==-1);
    CHECK(io.pending()==1 && io.phase()==Phase::running);
    CHECK(io.recorded(fresh,&p,p.size()-1,true,7)==Result::corrupt);
    CHECK(!io.pending() && io.drained(next.attempt,true));
}

void fail_closed() {
    for(int fault=0;fault<7;++fault) {
        Transfers io;
        auto r=start(io,48000,64);
        Ticket t{};
        Packet p{};
        CHECK(io.capture(t,5,5)==Result::invalid && !io.pending());
        if(fault==0) {
            CHECK(io.poll(19)==Result::expired); // No completions or reports
        } else if(fault==1) {
            Planes<const int32_t> silence{};
            silence.attempt=io.attempt();
            CHECK(io.submit(silence,6)==Result::ok);
            CHECK(io.playback(t,p,9,6)==Result::ok);
            CHECK(io.played(t,p.size(),false,7)==Result::corrupt);
        } else {
            CHECK(io.capture(t,9,6)==Result::ok);
            if(fault==2) CHECK(io.recorded(t,&p,p.size(),true,9)==Result::expired);
            if(fault==3) CHECK(io.recorded(t,nullptr,p.size(),true,7)==Result::corrupt);
            if(fault==4) {
                CHECK(io.recorded(t,&p,p.size(),true,7)==Result::ok);
                ++r.sequence;
                const auto d=io.observe(r,9);
                CHECK(d.teardown && d.reason==Reason::expired && !d.heartbeat);
            }
            if(fault==5) {
                CHECK(io.poll(10)==Result::expired);
                CHECK(!io.drained(r.attempt,true));
                CHECK(io.recorded(t,nullptr,0,false,11)==Result::inactive);
            }
            if(fault==6) {
                CHECK(io.recorded(t,&p,p.size(),true,7)==Result::ok);
                Planes<int32_t> output{};
                output.attempt=io.attempt();
                uint64_t first=0;
                CHECK(io.read(output,first,8)==Result::corrupt); // invalid wire token
            }
        }
        CHECK(!io.pending() && io.phase()==Phase::draining && io.drained(r.attempt,true));
    }
}
}
int main(int argc,char** argv) {
    CHECK(argc==2);
    for(unsigned rate:{48000u,96000u}) for(unsigned frames:{32u,64u,128u,256u})
        ordered(rate,frames);
    withdrawal(argv[1]);
    fail_closed();
    std::puts("PASS PCIe transfer order, bounded queues, RTL capture, expiry, withdrawal and late completion");
}
