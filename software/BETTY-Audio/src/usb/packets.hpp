// SPDX-License-Identifier: MIT
#pragma once
#include "session.hpp"
#include <cstring>

namespace betty::usb {
// WASAPI PCM has 24 significant bits at the top of each 32-bit slot.
// Access as bytes to avoid assuming alignment of an endpoint buffer.
template<class Reader>
HRESULT receive(Reader& reader,const Plan& plan,Block& out) {
    BYTE* data=nullptr;
    UINT32 count=0;
    DWORD flags=0;
    UINT64 position=0;
    const auto hr=reader.GetBuffer(&data,&count,&flags,&position,nullptr);
    if(hr!=S_OK) return hr;
    out.frames=count;
    out.channels=plan.wave.Format.nChannels;
    out.position=position;
    out.silent=(flags&AUDCLNT_BUFFERFLAGS_SILENT)!=0;
    out.discontinuity=(flags&AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY)!=0;
    out.timestamp_error=(flags&AUDCLNT_BUFFERFLAGS_TIMESTAMP_ERROR)!=0;
    const bool valid=count && count<=out.pcm.size() && out.channels &&
        out.channels<=BETTY_CHANNELS && (data || out.silent);
    if(valid) {
        for(unsigned i=0;i<count;++i) {
            for(unsigned c=0;c<out.channels;++c) {
                int32_t sample=0;
                if(!out.silent && plan.slots[c].enabled) {
                    const BYTE* p=data+4*(i*out.channels+c);
                    sample=int32_t(p[1])+(int32_t(p[2])<<8)+(int32_t(p[3])<<16);
                    if(sample>=0x800000) sample-=0x1000000;
                }
                out.pcm[i][c]=sample;
            }
        }
    }
    const auto release=reader.ReleaseBuffer(count);
    if(FAILED(release)) return release;
    return valid ? S_OK : E_UNEXPECTED;
}

template<class Writer>
HRESULT send(Writer& writer,const Plan& plan,unsigned frames,const Block& in,bool silent) {
    const unsigned n=plan.wave.Format.nChannels;
    if(!frames || frames>in.pcm.size() || !n || n>BETTY_CHANNELS) return E_INVALIDARG;
    BYTE* data=nullptr;
    const auto hr=writer.GetBuffer(frames,&data);
    if(FAILED(hr)) return hr;
    bool valid=data && (silent || (in.frames==frames && in.channels==n));
    for(unsigned i=0;!silent && valid && i<frames;++i) {
        for(unsigned c=0;c<n;++c) {
            const int32_t sample=plan.slots[c].enabled ? in.pcm[i][c] : 0;
            if(sample<-8388608 || sample>8388607) { valid=false; break; }
            const uint32_t value=static_cast<uint32_t>(sample)<<8;
            std::memcpy(data+4*(i*n+c),&value,sizeof(value));
        }
    }
    const auto release=writer.ReleaseBuffer(frames,(silent || !valid) ?
        AUDCLNT_BUFFERFLAGS_SILENT : 0);
    if(FAILED(release)) return release;
    return valid ? S_OK : E_INVALIDARG;
}
} // namespace betty::usb
