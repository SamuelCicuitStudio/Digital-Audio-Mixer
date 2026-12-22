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
    r.local_ac=r.tunnel_authorized=r.native_budget_verified=r.sai_stopped=true;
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

    Periods host;
    auto request=offer(host,96000,32,0xfff);
    activate(host,request);
    std::array<int32_t,32> left{},right{};
    Planes<int32_t> ports{};
    ports.attempt=request.attempt;
    ports.channels[0]={left.data(),32};
    ports.channels[11]={right.data(),32};
    uint64_t position=0;
    CHECK(host.accept_planar(c2h,ports,position,5)==Result::ready);
    CHECK(position==betty_get32(c2h.data()+56));
    for(unsigned i=0;i<32;++i) {
        CHECK(left[i]==(i<16 ? 0 : sample(i+10,0)*256));
        CHECK(right[i]==(i<16 ? 0 : sample(i+10,11)*256));
    }
}

void planar(unsigned rate,unsigned frames) {
    Periods engine;
    auto r=offer(engine,rate,frames,0x555);
    activate(engine,r);
    Planes<const int32_t> play{};
    Planes<int32_t> record{};
    std::array<int32_t,256> a{},b{},blank{},left{},right{};
    constexpr int32_t pattern[]={INT32_MIN,-257,-256,-1,0,255,256,INT32_MAX};
    for(unsigned i=0;i<frames;++i) {
        a[i]=pattern[i%8];
        b[i]=static_cast<int32_t>(i)*256;
    }
    play.channels[0]={a.data(),frames};  // input-only socket
    play.channels[1]={a.data(),frames};
    play.channels[11]={b.data(),frames};
    record.channels[0]={left.data(),frames};
    record.channels[1]={blank.data(),frames}; // output-only socket
    record.channels[10]={right.data(),frames};
    Packet packet{};
    uint64_t position=99;
    left.fill(7);
    CHECK(engine.submit_planar(play,5)==Result::stale);
    CHECK(engine.accept_planar(packet,record,position,5)==Result::stale);
    CHECK(left[0]==7 && position==99 && engine.phase()==Phase::running);
    play.attempt=record.attempt=r.attempt;
    CHECK(engine.submit_planar(play,5)==Result::ok);
    CHECK(engine.submit_planar(play,5)==Result::busy);
    a.fill(0); // buffer returned to the DAW
    for(unsigned p=0;p<engine.periods();++p) {
        CHECK(engine.next(packet,6)==Result::ok);
        for(unsigned i=0;i<BETTY_PERIOD;++i) {
            const auto* f=packet.data()+i*BETTY_FRAME_BYTES;
            CHECK(betty_get32(f+4)==BETTY_PERIOD*(p+1)+i);
            CHECK(betty_get32(f+8)==0 && betty_get32(f+20)==0);
            CHECK(betty_get32(f+12)==(static_cast<uint32_t>(pattern[i%8])&0xffffff00u));
            CHECK(betty_get32(f+52)==static_cast<uint32_t>(b[p*BETTY_PERIOD+i]));
        }
    }
    // Two consecutive DAW blocks straddle the FPGA's 32-bit counter wrap.
    Cursor cursor{r.endpoint.token,0,0,rate,0};
    Period pcm{};
    for(auto& f:pcm) { f[0]=-8388608; f[1]=1; f[10]=8388607; }
    constexpr uint64_t origin=0xfffffff0ULL;
    for(unsigned block=0;block<3;++block) {
        left.fill(7); right.fill(7); blank.fill(7); position=99;
        for(unsigned p=0;p<engine.periods();++p) {
            CHECK(pack(packet,pcm,cursor));
            for(unsigned i=0;i<BETTY_PERIOD;++i)
                betty_put32(packet.data()+i*BETTY_FRAME_BYTES+56,
                    static_cast<uint32_t>(origin+block*frames+p*BETTY_PERIOD+i));
            const bool last=p+1==engine.periods();
            if(last && block==2) packet.back()=1;
            const auto got=engine.accept_planar(packet,record,position,7);
            if(!last) {
                CHECK(got==Result::more && left[0]==7 && right[frames-1]==7 && position==99);
            } else if(block==2) {
                CHECK(got==Result::corrupt && position==0);
                CHECK(engine.phase()==Phase::draining);
            } else {
                CHECK(got==Result::ready && position==origin+block*frames);
            }
        }
        for(unsigned i=0;i<frames;++i) {
            CHECK(left[i]==(block==2 ? 0 : INT32_MIN));
            CHECK(right[i]==(block==2 ? 0 : 2147483392));
            CHECK(blank[i]==0);
        }
        if(frames<256) CHECK(left[frames]==7 && blank[frames]==7);
    }
    Periods short_buffer;
    auto other=offer(short_buffer,rate,frames,0x555);
    activate(short_buffer,other);
    record.attempt=other.attempt;
    record.channels[0].frames=frames-1;
    left.fill(42);
    CHECK(short_buffer.accept_planar(packet,record,position,6)==Result::invalid);
    CHECK(left[0]==42 && short_buffer.phase()==Phase::draining);
    Periods malformed;
    other=offer(malformed,rate,frames,0x555);
    activate(malformed,other);
    play.attempt=other.attempt;
    play.channels[11].frames=frames-1;
    CHECK(malformed.submit_planar(play,6)==Result::invalid);
    CHECK(malformed.phase()==Phase::draining);
    Periods late;
    other=offer(late,rate,frames,0x555);
    activate(late,other);
    record.attempt=other.attempt;
    record.channels[0].frames=frames;
    CHECK(late.accept_planar(packet,record,position,19)==Result::expired);
    CHECK(left[0]==0 && left[frames-1]==0 && late.phase()==Phase::draining);
    CHECK(late.drained(other.attempt,true,true));
    left.fill(42);
    CHECK(late.accept_planar(packet,record,position,20)==Result::inactive);
    CHECK(left[0]==42);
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
    for(unsigned rate:{48000u,96000u}) for(unsigned frames:{32u,64u,128u,256u}) {
        exercise(rate,frames);
        planar(rate,frames);
    }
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
    std::puts("PASS PCIe periods, 4096 RTL bytes, planar PCM, counter wrap, 48/96 kHz, 32-256 frames, warmup, sequence, grant and expiry");
}
