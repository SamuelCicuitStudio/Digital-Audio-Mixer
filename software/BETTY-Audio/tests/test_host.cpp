// SPDX-License-Identifier: MIT
#include "host.hpp"
#include <cstdio>
#include <cstdlib>
using namespace betty;
static void check(bool ok,int line) {
    if(!ok) {
        std::fprintf(stderr,"Contract failure at line %d\n",line);
        std::exit(EXIT_FAILURE);
    }
}
#define CHECK(x) check((x),__LINE__)
int main() {
    static_assert(BETTY_PERIOD_BYTES==2048 && BETTY_CHANNELS==12);
    for(unsigned rate : {48000u,96000u}) {
        Config c{Path::usb,Layout::direct,rate,1,{}};
        for(unsigned mask=0;mask<=4095;++mask) {
            c.inputs[0]=mask;
            unsigned n=0;
            for(unsigned i=0;i<12;++i) n+=(mask>>i)&1u;
            auto a=channels(c);
            CHECK(a && a->capture==n && a->playback==12-n);
        }
        c.layout=Layout::stereo;
        CHECK(channels(c)->capture==2 && channels(c)->playback==2);
        c.path=Path::native;
        CHECK(!channels(c));
        c.layout=Layout::universal;
        CHECK(channels(c)->capture==12 && channels(c)->playback==12);
        c.count=6;
        CHECK(!channels(c));
        c.path=Path::network;
        c.layout=Layout::direct;
        c.inputs.fill(0xff);
        CHECK(channels(c)->capture==48 && channels(c)->playback==24);
        c.inputs.fill(0x555);
        CHECK(channels(c)->capture==36 && channels(c)->playback==36);
        c.inputs[2]=0x1000;
        CHECK(!channels(c));
        c.inputs[2]=0;
        c.count=0; CHECK(!channels(c));
        c.count=7; CHECK(!channels(c));
        c.count=1; c.rate=192000; CHECK(!channels(c));

        uint32_t key=rate==48000 ? 0xb1001234u : 0xb1011234u;
        CHECK(betty_driver_reply(BETTY_ABI_V1,key,3,key,key,rate,true,true,true)==key);
        CHECK(!betty_driver_reply(BETTY_ABI_V1,key,3,key+1,key,rate,true,true,true));
        CHECK(!betty_driver_reply(BETTY_ABI_V1,key,3,key,key,rate,false,true,true));
        Cursor tx{key,0xffffffe0u,0,rate,0x555};
        Cursor rx{key,tx.sequence,0xfffffff0u,rate,0xaaa};
        Period source{},decoded{};
        Packet packet{};
        for(unsigned f=0; f<BETTY_PERIOD; ++f)
            for(unsigned i=0;i<BETTY_CHANNELS;++i)
                source[f][i]=(f%2 ? 8388607 : -8388608)+(f%2 ? -int(i) : int(i));
        CHECK(pack(packet,source,tx) && tx.sequence==0);
        for(unsigned f=0; f<BETTY_PERIOD; ++f) {
            auto p=packet.data()+f*BETTY_FRAME_BYTES;
            CHECK(!betty_get32(p+56) && !betty_get32(p+60));
            for(unsigned i=0;i<12;i+=2) CHECK(!betty_get32(p+8+4*i));
            betty_put32(p+56,rx.position+f);
            betty_put32(p+8,0x7fffff00); // simulate an inactive capture
        }
        const Cursor initial=rx;
        CHECK(unpack(decoded,packet,rx) && rx.sequence==0 && rx.position==16);
        for(unsigned f=0; f<BETTY_PERIOD; ++f)
            for(unsigned i=0;i<BETTY_CHANNELS;++i)
                CHECK(decoded[f][i]==(i%2 ? source[f][i] : 0));
        for(unsigned offset : {0u,4u,8u,56u,60u}) {
            Packet bad=packet;
            bad[31*64+offset]^=1;
            rx=initial;
            decoded=source;
            CHECK(!unpack(decoded,bad,rx) && decoded==Period{});
            CHECK(rx.position==initial.position && rx.sequence==initial.sequence);
        }
        source[31][11]=8388608;
        CHECK(!pack(packet,source,tx) && tx.sequence==0);
    }
    std::puts("PASS two rates, 8192 USB patches, rack profiles, PCIe packet integrity, wrap and silence");
}
