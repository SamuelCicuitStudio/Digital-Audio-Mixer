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
    static_assert(BETTY_CHANNELS==12);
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

    }
    std::puts("PASS two rates, 8192 USB patches and rack profiles");
}
