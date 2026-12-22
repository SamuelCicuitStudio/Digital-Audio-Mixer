// SPDX-License-Identifier: MIT
#include "usb/wasapi.hpp"
#include "usb/packets.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>

using namespace betty;
using namespace betty::usb;
#define CHECK(x) do { if(!(x)) { std::fprintf(stderr,"WASAPI test failed at line %d\n",__LINE__); std::exit(EXIT_FAILURE); } } while(false)

namespace {
constexpr GUID device_id{0x12345678,2,3,{1,2,3,4,5,6,7,8}};
Selection selection(unsigned rate, Layout layout,unsigned mask,unsigned frames) {
    return {{Path::usb,layout,rate,1,{mask}},frames,73,17,{73}};
}
Binding bind_device(const Selection& s) {
    const auto dirs=channels(s.config);
    return {s.target,device_id,dirs->capture ? L"capture" : L"",dirs->playback ? L"render" : L""};
}
Report grant(const Session& session,const Selection& s) {
    Report r{};
    r.actual=s;
    r.attempt=session.attempt();
    r.sequence=1;
    r.expires_ms=81;
    r.attached=r.clock_locked=r.power_admitted=r.owner_granted=true;
    r.exact_format=r.active=r.usb_device=true;
    return r;
}
struct Wire {
    // Force a nonaligned start and verify that both guard bytes survive.
    std::array<BYTE,256*12*4+2> bytes{};
    DWORD flags=0;
    UINT32 frames=0;
    HRESULT acquire=S_OK, release=S_OK;
    unsigned acquired=0,released=0;
    bool null_packet=false;
    HRESULT GetBuffer(UINT32 n,BYTE** p) {
        ++acquired;
        frames=n;
        *p=null_packet ? nullptr : bytes.data()+1;
        return acquire;
    }
    HRESULT GetBuffer(BYTE** p,UINT32* n,DWORD* f,UINT64* pos,UINT64*) {
        *n=frames; *pos=0x100000013ULL; *f=flags;
        return GetBuffer(frames,p);
    }
    HRESULT ReleaseBuffer(UINT32 n,DWORD f=0) {
        CHECK(n==frames);
        ++released;
        flags=f;
        return release;
    }
};

void packets() {
    unsigned cases=0;
    for(const auto rate:{48000u,96000u}) for(const auto frames:{32u,64u,128u,256u})
    for(const auto layout:{Layout::stereo,Layout::direct,Layout::universal})
    for(const unsigned mask:{0u,0x555u,0x801u,0xfffu}) {
        const auto s=selection(rate,layout,mask,frames);
        const auto b=bind_device(s);
        CHECK(matches(s,b));
        const auto p=plan(s.config,Direction::playback);
        const auto c=plan(s.config,Direction::capture);
        const int32_t samples[]={-8388608,8388607,0,-1,1,-4194304,42};
        Wire w;
        Block src{},dst{};
        src.frames=frames;
        if(p) {
            src.channels=p->logicalChannels;
            w.bytes.fill(0x97);
            for(unsigned i=0;i<frames;++i) for(unsigned j=0;j<src.channels;++j)
                src.pcm[i][j]=samples[(i+j)%7];
            CHECK(send(w,*p,frames,src,false)==S_OK);
            CHECK(w.acquired==1 && w.released==1 && !w.flags);
            const unsigned stride=p->wave.Format.nChannels;
            CHECK(w.bytes.front()==0x97 && w.bytes[1+4*frames*stride]==0x97);
            for(unsigned i=0;i<frames;++i) for(unsigned j=0;j<stride;++j) {
                const auto offset=1+4*(i*stride+j);
                const bool enabled=layout==Layout::stereo || !(mask&(1u<<j));
                unsigned logical=j;
                if(layout==Layout::direct)
                    for(unsigned k=0;k<j;k++) if(mask&(1u<<k)) --logical;
                const auto expected=enabled ? static_cast<uint32_t>(src.pcm[i][logical])<<8 : 0u;
                for(unsigned byte=0;byte<4;++byte)
                    CHECK(w.bytes[offset+byte]==((expected>>(8*byte))&255));
            }
        }
        if(c) {
            const auto n=c->wave.Format.nChannels;
            w.frames=frames;
            for(unsigned i=0;i<frames;++i) for(unsigned j=0;j<n;++j) {
                const uint32_t v=(static_cast<uint32_t>(samples[(i+j)%7])<<8)|0xaa;
                std::memcpy(w.bytes.data()+1+4*(i*n+j),&v,4);
            }
            CHECK(receive(w,*c,dst)==S_OK && dst.position==0x100000013ULL);
            CHECK(dst.frames==frames && dst.channels==c->logicalChannels && !dst.silent);
            for(unsigned i=0;i<frames;++i) {
                unsigned logical=0;
                for(unsigned j=0;j<n;++j) {
                    const bool enabled=layout==Layout::stereo || (mask&(1u<<j));
                    if(layout==Layout::direct && !enabled) continue;
                    CHECK(dst.pcm[i][logical++]==(enabled ? samples[(i+j)%7] : 0));
                }
                CHECK(logical==dst.channels);
            }
        }
        CHECK(w.acquired==w.released);
        ++cases;
    }
    CHECK(cases==96);
    auto s=selection(48000,Layout::stereo,0,128);
    auto p=*plan(s.config,Direction::playback);
    auto c=*plan(s.config,Direction::capture);
    Wire w;
    Block block{};
    block.frames=128; block.channels=2;
    for(int32_t invalid:{-8388609,8388608}) {
        block.pcm[127][1]=invalid;
        CHECK(send(w,p,128,block,false)==E_INVALIDARG);
        CHECK(w.flags==AUDCLNT_BUFFERFLAGS_SILENT && w.acquired==w.released);
    }
    CHECK(send(w,p,128,block,true)==S_OK && w.flags==AUDCLNT_BUFFERFLAGS_SILENT);
    w.null_packet=true;
    w.flags=AUDCLNT_BUFFERFLAGS_SILENT|AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY|AUDCLNT_BUFFERFLAGS_TIMESTAMP_ERROR;
    CHECK(receive(w,c,block)==S_OK && block.silent && block.discontinuity && block.timestamp_error);
    CHECK(block.pcm[127][1]==0);
    w.flags=0;
    CHECK(receive(w,c,block)==E_UNEXPECTED && w.released==5);
    w.frames=257;
    CHECK(receive(w,c,block)==E_UNEXPECTED && w.released==6);
    w.acquire=AUDCLNT_S_BUFFER_EMPTY;
    CHECK(receive(w,c,block)==AUDCLNT_S_BUFFER_EMPTY && w.released==6);
    w.acquire=AUDCLNT_E_DEVICE_INVALIDATED;
    CHECK(send(w,p,128,block,false)==AUDCLNT_E_DEVICE_INVALIDATED && w.released==6);
    w.null_packet=false; w.acquire=S_OK; w.release=E_FAIL;
    CHECK(send(w,p,128,block,true)==E_FAIL && w.released==7);
}

struct Sim final:Driver,Audio {
    uint64_t clock=1;
    unsigned opens=0,starts=0,closes=0,writes=0,reads=0,callbacks=0,advance=0;
    DWORD timeout=0;
    HRESULT opened=S_OK,started=S_OK,read_result=S_OK,write_result=S_OK;
    Event next=Event::idle;
    bool ready=true,muted=false,expire_callback=false;
    uint64_t now() const override { return clock; }
    HRESULT configure(const Selection&,const Binding&) override { ++opens; return opened; }
    HRESULT start() override { ++starts; return started; }
    Event wait(DWORD ms,HANDLE) override { timeout=ms; clock+=advance; return next; }
    HRESULT read(Block& b) override {
        ++reads; b.frames=32; b.channels=2; b.discontinuity=true; b.timestamp_error=true;
        b.pcm[31][0]=789;
        return read_result;
    }
    HRESULT write(const Block& b,bool silent) override {
        CHECK(b.frames==128 && b.channels==2 && b.pcm[0][0]==123);
        muted=silent; ++writes; return write_result;
    }
    HRESULT close() override { ++closes; return S_OK; }
    void capture(const Block& b) noexcept override {
        CHECK(b.frames==32 && b.pcm[31][0]==789); ++callbacks;
    }
    bool playback(Block& b) noexcept override {
        CHECK(b.pcm[0][0]==0 && b.frames==128 && b.channels==2);
        b.pcm[0][0]=123;
        if(expire_callback) clock=81;
        ++callbacks;
        return ready;
    }
};

void sessions() {
    const auto s=selection(96000,Layout::stereo,0xff,128);
    const auto b=bind_device(s);
    auto bad=b;
    bad.serial++;
    Sim sim;
    Session session(sim);
    CHECK(session.prepare(s,bad,30)==Reason::invalid_selection);
    bad=b; bad.container=GUID_NULL;
    CHECK(session.prepare(s,bad,30)==Reason::invalid_selection);
    bad=b; bad.playback=bad.capture;
    CHECK(session.prepare(s,bad,30)==Reason::invalid_selection);
    CHECK(!sim.opens && !sim.starts);
    CHECK(session.prepare(s,b,30)==Reason::none);
    CHECK(session.prepare(s,b,30)==Reason::busy);
    sim.next=Event::playback;
    CHECK(session.service(sim)==Reason::none && !sim.callbacks);
    auto r=grant(session,s);
    r.active=false;
    CHECK(session.observe(r)==Reason::none && !sim.starts);
    r.active=true; ++r.sequence;
    CHECK(session.observe(r)==Reason::none && sim.starts==1);
    CHECK(session.observe(r)==Reason::stale && sim.starts==1);
    CHECK(session.service(sim)==Reason::none && !sim.muted);
    sim.ready=false;
    CHECK(session.service(sim)==Reason::none && sim.muted);
    CHECK(session.stats().rendered==256 && session.stats().underruns==1);
    sim.next=Event::capture;
    CHECK(session.service(sim)==Reason::none && session.stats().captured==32);
    CHECK(session.stats().gaps==1 && session.stats().bad_time==1);
    sim.read_result=AUDCLNT_S_BUFFER_EMPTY;
    CHECK(session.service(sim)==Reason::none && sim.callbacks==3);
    r.owner_granted=false; ++r.sequence;
    CHECK(session.observe(r)==Reason::ownership && sim.closes==1);
    CHECK(session.service(sim)==Reason::stopped && sim.writes==2);
    CHECK(session.prepare(s,b,30)==Reason::none);
    CHECK(session.observe(r)==Reason::stale);
    CHECK(session.observe(grant(session,s))==Reason::none);
    sim.next=Event::playback; sim.clock=80; sim.advance=1;
    CHECK(session.service(sim)==Reason::expired && sim.timeout==1 && sim.writes==2);
    for(unsigned fault=0;fault<8;++fault) {
        Sim d;
        Session run(d);
        if(fault==0) d.opened=AUDCLNT_E_UNSUPPORTED_FORMAT;
        if(fault==1) d.started=AUDCLNT_E_DEVICE_IN_USE;
        const auto prepared=run.prepare(s,b,30);
        if(fault==0) CHECK(prepared==Reason::format);
        else {
            CHECK(prepared==Reason::none);
            const auto active=run.observe(grant(run,s));
            if(fault==1) CHECK(active==Reason::transport && run.error()==d.started);
            else {
                CHECK(active==Reason::none);
                if(fault==2) { d.next=Event::capture; d.read_result=AUDCLNT_E_DEVICE_INVALIDATED; }
                if(fault==3) { d.next=Event::playback; d.write_result=E_FAIL; }
                if(fault==4) { d.next=Event::playback; d.expire_callback=true; }
                if(fault==5) d.next=Event::cancelled;
                if(fault==6) d.next=Event::failed;
                if(fault==7) { d.next=Event::idle; d.advance=80; }
                CHECK(run.service(d)!=Reason::none);
                if(fault==4) CHECK(!d.writes && run.cause()==Reason::expired);
            }
        }
        CHECK(d.closes==1 && run.phase()==Phase::stopped);
        CHECK(run.stop()==Reason::stopped && d.closes==1);
    }
}
} // namespace
int main() {
    packets();
    sessions();
    // Link the real COM implementation but never enumerate, open or start a device.
    auto driver=make_wasapi();
    CHECK(driver->close()==S_OK);
    std::puts("PASS WASAPI 96 packet profiles, capture and render, expiry, revoke, underrun and removal");
}
