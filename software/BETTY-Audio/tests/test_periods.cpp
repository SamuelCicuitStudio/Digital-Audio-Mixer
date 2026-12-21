// SPDX-License-Identifier: MIT
#include "pcie/periods.hpp"
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iomanip>
using namespace betty;
using namespace betty::pcie;
#define CHECK(x) do { if(!(x)) { std::fprintf(stderr,"PCIe period failure at line %d\n",__LINE__); std::exit(EXIT_FAILURE); } } while(false)

namespace {
Report offer(Periods& engine,unsigned rate,unsigned frames,unsigned mask) {
    const Selection s{{Path::native,Layout::universal,rate,1,{mask}},frames,42,7,{42}};
    CHECK(engine.begin(s,1,30)==Reason::none);
    Report r{};
    r.actual=s;
    r.attempt=engine.attempt();
    r.sequence=1;
    r.expires_ms=45;
    r.attached=r.clock_locked=r.power_admitted=r.owner_granted=r.exact_format=true;
    r.tunnel_authorized=r.native_budget_verified=r.sai_stopped=true;
    const uint32_t token=rate==96000 ? 0xb1010002u : 0xb1000002u;
    r.native_session=2;
    r.endpoint={BETTY_ABI_V1,token,3,token,true,true};
    auto d=engine.observe(r,2);
    CHECK(!d.deliver && d.heartbeat==token);
    return r;
}
void activate(Periods& engine,Report& r) {
    Packet packet{};
    CHECK(engine.prime(packet,3)==Result::ok);
    for(unsigned f=0;f<BETTY_PERIOD;++f) {
        const auto* p=packet.data()+f*BETTY_FRAME_BYTES;
        CHECK(betty_get32(p)==r.endpoint.token && betty_get32(p+4)==f);
        for(unsigned byte=8;byte<64;++byte) CHECK(p[byte]==0);
    }
    CHECK(engine.prime(packet,3)==Result::busy);
    ++r.sequence;
    r.endpoint.flags=23;
    r.active=true;
    CHECK(engine.observe(r,4).deliver);
}
void packet_from_rtl(std::ifstream& f,Packet& packet) {
    for(unsigned i=0;i<packet.size();i+=8) {
        uint64_t beat;
        CHECK(f>>std::hex>>beat);
        for(unsigned j=0;j<8;++j) packet[i+j]=static_cast<uint8_t>(beat>>(8*j));
    }
}
int32_t sample(unsigned f,unsigned lane) { return -8388608+0x123+int32_t(f*128+lane); }
void fixture(const char* file) {
    std::ifstream f(file);
    Packet h2c{},c2h{},expected{};
    packet_from_rtl(f,h2c);
    packet_from_rtl(f,c2h);
    f>>std::ws;
    CHECK(f.eof());
    Period source{};
    for(unsigned i=0;i<32;++i) for(unsigned j=0;j<12;++j) source[i][j]=sample(i,j);
    Cursor cursor{0xb1010002u,0,0,96000,0};
    CHECK(pack(expected,source,cursor) && expected==h2c);
    Periods engine;
    auto r=offer(engine,96000,32,0xfff);
    activate(engine,r);
    Block out{};
    CHECK(engine.accept(c2h,out,5)==Result::ready);
    for(unsigned i=0;i<32;++i) for(unsigned j=0;j<12;++j)
        CHECK(out[0][i][j]==(i<16 ? 0 : sample(i+10,j)));
    CHECK(engine.accept(c2h,out,6)==Result::corrupt && out==Block{});
    CHECK(engine.phase()==Phase::draining);
    CHECK(!engine.drained(r.attempt,true,false) && engine.drained(r.attempt,true,true));
}
void exercise(unsigned rate,unsigned frames) {
    Periods engine;
    auto r=offer(engine,rate,frames,0xff);
    Block block{},received{};
    CHECK(engine.submit(block,2)==Result::inactive);
    activate(engine,r);
    const unsigned count=frames/BETTY_PERIOD;
    CHECK(engine.periods()==count);
    for(unsigned part=0;part<count;++part) for(auto& frame:block[part]) frame.fill(333);
    CHECK(engine.submit(block,5)==Result::ok);
    CHECK(engine.submit(block,5)==Result::busy);
    Cursor capture{r.endpoint.token,0,0,rate,0};
    Packet packet{};
    for(unsigned part=0;part<count;++part) {
        CHECK(engine.next(packet,6)==Result::ok);
        CHECK(betty_get32(packet.data()+4)==32*(part+1));
        CHECK(betty_get32(packet.data()+8)==0 && betty_get32(packet.data()+40)==(333<<8));
        CHECK(pack(packet,block[part],capture));
        for(unsigned i=0;i<32;++i) betty_put32(packet.data()+64*i+56,0xfffffff5u+part*32+i);
        CHECK(engine.accept(packet,received,7)==(part+1==count ? Result::ready : Result::more));
    }
    for(unsigned part=0;part<count;++part) for(const auto& frame:received[part])
        for(unsigned j=0;j<12;++j) CHECK(frame[j]==(j<8 ? 333 : 0));
    CHECK(engine.next(packet,8)==Result::starved && packet==Packet{});
    CHECK(engine.phase()==Phase::draining && engine.drained(r.attempt,true,true));
}
}
int main(int argc,char** argv) {
    CHECK(argc==2);
    fixture(argv[1]);
    for(unsigned rate:{48000u,96000u}) for(unsigned frames:{32u,64u,128u,256u})
        exercise(rate,frames);
    Periods missing;
    auto r=offer(missing,48000,64,0);
    ++r.sequence; r.active=true; r.endpoint.flags=23;
    CHECK(missing.observe(r,3).teardown);
    Periods timeout;
    r=offer(timeout,96000,64,0);
    activate(timeout,r);
    Packet p{};
    CHECK(timeout.next(p,19)==Result::expired && p==Packet{});
    Periods corrupt;
    r=offer(corrupt,48000,256,0);
    activate(corrupt,r);
    Block bad{};
    bad[7][31][11]=8388608;
    CHECK(corrupt.submit(bad,5)==Result::corrupt);
    std::puts("PASS PCIe periods, 4096 RTL bytes, 48/96 kHz, 32-256 frames, warmup, sequence, grant and expiry");
}
