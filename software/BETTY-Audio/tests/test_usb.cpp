// SPDX-License-Identifier: MIT
#include "usb/format.hpp"
#include <cstdio>
#include <cstdlib>
#ifdef BETTY_INTEROP
#include "usb_audio.h"
#endif
using namespace betty;
using namespace betty::usb;
#define CHECK(x) do { if(!(x)) {std::fprintf(stderr,"USB format check failed on line %d\n",__LINE__); std::exit(EXIT_FAILURE);} } while(false)

// Compile the real SDK interface as well as the offline substitute.
template Support betty::usb::query<IAudioClient>(IAudioClient&,const Plan&,AUDCLNT_SHAREMODE);
struct FakeClient {
    HRESULT result;
    HRESULT IsFormatSupported(AUDCLNT_SHAREMODE mode,const WAVEFORMATEX* fmt,
                              WAVEFORMATEX** closest) const {
        CHECK(fmt && fmt->wFormatTag==WAVE_FORMAT_EXTENSIBLE);
        CHECK((mode==AUDCLNT_SHAREMODE_SHARED)==(closest!=nullptr));
        if(closest && result==S_FALSE) {
            *closest=static_cast<WAVEFORMATEX*>(CoTaskMemAlloc(sizeof(WAVEFORMATEX)));
            CHECK(*closest);
            **closest=*fmt;
        }
        return result;
    }
};
int main() {
    for(unsigned rate : {48000u,96000u}) {
        for(unsigned mask=0;mask<4096;++mask) {
            for(auto layout : {Layout::direct,Layout::universal,Layout::stereo}) {
                Config cfg{Path::usb,layout,rate,1,{mask}};
                for(auto direction : {Direction::capture,Direction::playback}) {
                    bool capture=direction==Direction::capture;
                    auto request=plan(cfg,direction);
#ifdef BETTY_INTEROP
                    betty_usb_map map{};
                    const auto profile=layout==Layout::direct ? BETTY_USB_DIRECT :
                        layout==Layout::universal ? BETTY_USB_UNIVERSAL : BETTY_USB_STEREO;
                    CHECK(betty_usb_plan(&map,rate,static_cast<uint16_t>(mask),profile));
                    const auto& side=capture ? map.capture : map.playback;
                    CHECK(bool(request)==(side.count!=0));
                    CHECK(request || (!side.max_bytes && !side.explicit_feedback));
                    if(request) {
                        CHECK(request->logicalChannels==side.count && map.rate==rate);
                        CHECK(request->wave.Format.nChannels==side.wire_channels);
                        CHECK(request->explicitFeedback==side.explicit_feedback);
                        CHECK(request->meanBytes==side.mean_bytes && request->maxBytes==side.max_bytes);
                        for(unsigned i=0;i<side.count;++i) {
                            CHECK(request->slots[i].number==side.slot[i]);
                            CHECK(request->slots[i].enabled==bool(side.enabled & (1u<<i)));
                        }
                    }
#endif
                    if(layout==Layout::direct && mask==(capture ? 0u : 4095u)) {
                        CHECK(!request);
                        continue;
                    }
                    CHECK(request.has_value());
                    const auto& wave=request->wave;
                    const auto& fmt=wave.Format;
                    CHECK(fmt.cbSize==22 && fmt.nSamplesPerSec==rate);
                    CHECK(fmt.wBitsPerSample==32 && wave.Samples.wValidBitsPerSample==24);
                    CHECK(IsEqualGUID(wave.SubFormat,KSDATAFORMAT_SUBTYPE_PCM));
                    CHECK(fmt.nBlockAlign==4*fmt.nChannels && fmt.nAvgBytesPerSec==rate*fmt.nBlockAlign);
                    CHECK(request->explicitFeedback!=capture && request->maxBytes<=1024);
                    CHECK(request->maxBytes==(rate/8000+1)*fmt.nBlockAlign);
                    if(layout==Layout::stereo) {
                        CHECK(wave.dwChannelMask==KSAUDIO_SPEAKER_STEREO && fmt.nChannels==2);
                        CHECK(request->slots[0].source==(capture ? Source::main : Source::return_strip));
                        CHECK(request->slots[1].number==2);
                        continue;
                    }
                    CHECK(wave.dwChannelMask==0);
                    unsigned slot=0;
                    for(unsigned pin=1;pin<=12;++pin) {
                        const bool enabled=bool(mask & (1u<<(pin-1)))==capture;
                        if(layout==Layout::direct && !enabled) continue;
                        const auto& item=request->slots.at(slot++);
                        CHECK(item.enabled==enabled && item.number==pin && item.source==Source::flex);
                    }
                    CHECK(fmt.nChannels==12 && request->logicalChannels==slot);
                    if(layout==Layout::universal)
                        CHECK(request->maxBytes==(rate==48000 ? 336u : 624u));
                }
            }
        }
    }
    Config cfg{Path::usb,Layout::universal,96000,1,{0xff}};
    const auto p=plan(cfg,Direction::playback).value();
    FakeClient fake{S_OK};
    CHECK(query(fake,p,AUDCLNT_SHAREMODE_EXCLUSIVE)==Support::exact);
    fake.result=S_FALSE;
    CHECK(query(fake,p,AUDCLNT_SHAREMODE_SHARED)==Support::conversion_required);
    fake.result=AUDCLNT_E_UNSUPPORTED_FORMAT;
    CHECK(query(fake,p,AUDCLNT_SHAREMODE_EXCLUSIVE)==Support::unsupported);
    fake.result=AUDCLNT_E_DEVICE_INVALIDATED;
    CHECK(query(fake,p,AUDCLNT_SHAREMODE_SHARED)==Support::unavailable);
    cfg.path=Path::network; CHECK(!plan(cfg,Direction::playback));
    cfg.path=Path::usb; cfg.rate=192000; CHECK(!plan(cfg,Direction::capture));
    std::puts("PASS USB 49152 direction/layout cases, PCM, slot identity, USB budget and WASAPI negotiation");
}
