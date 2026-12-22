// SPDX-License-Identifier: MIT
#pragma once
#include "channel_map.hpp"
#include <windows.h>
#include <audioclient.h>
#include <ks.h>
#include <ksmedia.h>

namespace betty::usb {
using routing::Direction;
using routing::Source;
using routing::Slot;
struct Plan {
    WAVEFORMATEXTENSIBLE wave{};
    std::array<Slot,BETTY_CHANNELS> slots{};
    unsigned logicalChannels{}, meanBytes{}, maxBytes{};
    bool explicitFeedback{};
};

// A plan is a request, never evidence that the OS or device accepts a format.
// Stereo uses left and right. Numbered sockets are discrete tracks and must
// not inherit speaker remapping. A disabled direction has no audio endpoint.
inline std::optional<Plan> plan(const Config& cfg, Direction direction) {
    if(cfg.path!=Path::usb) return {};
    const auto mapping=routing::map(cfg,direction);
    if(!mapping || mapping->count>BETTY_CHANNELS) return {};
    const bool capture=direction==Direction::capture;
    const unsigned count=mapping->count;
    Plan result{};
    result.logicalChannels=count;
    for(unsigned i=0;i<count;++i) result.slots[i]=mapping->slots[i];
    auto& wave=result.wave;
    auto& fmt=wave.Format;
    fmt.wFormatTag=WAVE_FORMAT_EXTENSIBLE;
    // Direct is a DAW mapping over the fixed twelve-slot FX3 endpoint.
    fmt.nChannels=static_cast<WORD>(cfg.layout==Layout::stereo ? 2 : BETTY_CHANNELS);
    fmt.nSamplesPerSec=cfg.rate;
    fmt.wBitsPerSample=32;
    fmt.nBlockAlign=static_cast<WORD>(fmt.nChannels*4);
    fmt.nAvgBytesPerSec=fmt.nBlockAlign*cfg.rate;
    fmt.cbSize=static_cast<WORD>(sizeof(wave)-sizeof(fmt));
    wave.Samples.wValidBitsPerSample=24;
    wave.dwChannelMask=cfg.layout==Layout::stereo ?
        KSAUDIO_SPEAKER_STEREO : KSAUDIO_SPEAKER_DIRECTOUT;
    wave.SubFormat=KSDATAFORMAT_SUBTYPE_PCM;
    result.meanBytes=fmt.nAvgBytesPerSec/8000;
    result.maxBytes=result.meanBytes+fmt.nBlockAlign;
    result.explicitFeedback=!capture;
    return result;
}

enum class Support { exact, conversion_required, unsupported, unavailable };
// Do not silently substitute a nearby format or treat S_FALSE as success.
inline Support classify(HRESULT code) {
    if(code==S_OK) return Support::exact;
    if(code==S_FALSE) return Support::conversion_required;
    if(code==AUDCLNT_E_UNSUPPORTED_FORMAT) return Support::unsupported;
    return Support::unavailable;
}

// Called with an already activated client by the probe and streaming backend.
// No enumeration, activation, stream initialisation or hardware writes here.
template<class Client>
Support query(Client& client, const Plan& request, AUDCLNT_SHAREMODE mode) {
    if(mode!=AUDCLNT_SHAREMODE_SHARED && mode!=AUDCLNT_SHAREMODE_EXCLUSIVE)
        return Support::unavailable;
    WAVEFORMATEX* closest=nullptr;
    auto hr=client.IsFormatSupported(mode,&request.wave.Format,
        mode==AUDCLNT_SHAREMODE_SHARED ? &closest : nullptr);
    if(closest) CoTaskMemFree(closest);
    return classify(hr);
}
} // namespace betty::usb
