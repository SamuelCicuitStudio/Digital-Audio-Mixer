// SPDX-License-Identifier: MIT
#include "ethernet/pcm.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <fstream>
using namespace betty::ethernet;
#define CHECK(x) do { if(!(x)) {std::fprintf(stderr,"Ethernet failure at line %d\n",__LINE__); std::exit(EXIT_FAILURE);} } while(false)

int main(int argc,char** argv) {
    Capture<4> queue;
    Datagram packet{};
    Samples input{},out{};
    unsigned cases=0;
    std::ifstream reference;
    if(argc==2) {
        reference.open(argv[1],std::ios::binary);
        CHECK(reference);
    }
    for(unsigned rate:{48000u,96000u}) {
        for(unsigned count=1;count<=maxSlots;++count) {
            const Profile cfg{7,rate,count};
            for(auto dir:{Direction::capture,Direction::playback}) {
                for(uint64_t sample:{0ull,1ull,0xffffffffull,0x100000000ull,0xffffffffffffffffull}) {
                    input={};
                    for(unsigned i=0;i<count;++i)
                        input[i]=int32_t((uint8_t(dir)*631337u + sample*41237u + i*3181u)&0xffffffu)-8388608;
                    CHECK(encode(packet,cfg,dir,sample,input));
                    CHECK(packet.size==24+4*count);
                    if(argc==2) {
                        Datagram expected{};
                        CHECK(reference.read(reinterpret_cast<char*>(expected.bytes.data()),packet.size));
                        CHECK(std::equal(packet.bytes.begin(),
                              packet.bytes.begin()+packet.size,expected.bytes.begin()));
                    }
                    CHECK(queue.start(cfg,sample));
                    CHECK(queue.insert(packet.bytes.data(),packet.size)==(dir==Direction::capture));
                    CHECK(queue.pop(out)==(dir==Direction::capture));
                    CHECK(out==(dir==Direction::capture ? input : Samples{}));
                    ++cases;
                }
            }
        }
    }
    if(argc==2) CHECK(reference.peek()==std::char_traits<char>::eof());
    Profile cfg{83,96000,12};
    input={-8388608,8388607,-1};
    CHECK(queue.start(cfg,UINT64_MAX));
    auto send=[&](uint64_t id) {
        CHECK(encode(packet,cfg,Direction::capture,id,input));
        return queue.insert(packet.bytes.data(),packet.size);
    };
    CHECK(send(0) && !send(0) && !send(3) && send(UINT64_MAX));
    CHECK(queue.pop(out) && out==input);
    CHECK(queue.pop(out) && out==input);
    CHECK(!queue.pop(out) && out==Samples{} && queue.missing==1);
    CHECK(!send(1) && queue.refused==3);
    CHECK(send(2));
    cfg.generation++;
    CHECK(queue.start(cfg,2) && !queue.insert(packet.bytes.data(),packet.size));
    CHECK(!queue.pop(out) && out==Samples{});
    CHECK(encode(packet,cfg,Direction::capture,3,input));
    CHECK(!queue.insert(nullptr,packet.size));
    for(std::size_t n=0;n<packet.size;++n) CHECK(!queue.insert(packet.bytes.data(),n));
    for(unsigned i:{0u,2u,3u,4u,8u,12u,16u,20u,21u,22u,23u,27u,71u}) {
        packet.bytes[i]^=1;
        CHECK(!queue.insert(packet.bytes.data(),packet.size));
        packet.bytes[i]^=1;
    }
    CHECK(send(3) && queue.pop(out) && out==input);
    input[0]=8388608;
    CHECK(!encode(packet,cfg,Direction::playback,4,input) && !packet.size);
    CHECK(!queue.start({7,192000,12},0) && !queue.pop(out));
    CHECK(!queue.start({7,48000,73},0) && !queue.start({7,48000,0},0));
    std::printf("PASS Ethernet %u payloads, reorder, gap silence, generation and rollover%s\n",
                cases,argc==2 ? ", FPGA software reference" : "");
}
