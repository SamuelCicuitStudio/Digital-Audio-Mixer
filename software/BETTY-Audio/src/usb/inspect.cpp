// SPDX-License-Identifier: MIT
#include "wasapi.hpp"
#include <cstdio>
#include <cwchar>

namespace {
using namespace betty;
using namespace betty::usb;
const wchar_t* label(Support s) {
    switch(s) {
    case Support::exact: return L"exact";
    case Support::conversion_required: return L"conversion";
    case Support::unsupported: return L"unsupported";
    default: return L"unavailable";
    }
}
int inspect(const wchar_t* id) {
    std::vector<Device> devices;
    auto hr=enumerate(devices);
    if(FAILED(hr)) { std::fwprintf(stderr,L"Enumeration failed 0x%08lX\n",static_cast<ULONG>(hr)); return 1; }
    for(const auto& d:devices) {
        if(id && d.id!=id) continue;
        wchar_t guid[40]{};
        StringFromGUID2(d.container,guid,40);
        std::wprintf(L"%ls  %ls\n  ID %ls\n  Container %ls\n",
                     d.direction==Direction::capture ? L"Capture" : L"Playback",
                     d.name.c_str(),d.id.c_str(),guid);
        if(!id) continue;
        // Format capabilities are endpoint-local. Do not infer ownership,
        // measured latency or simultaneous duplex support from this query.
        for(const unsigned rate:{48000u,96000u}) {
            for(const auto layout:{Layout::stereo,Layout::universal}) {
                const auto p=plan({Path::usb,layout,rate,1,{0xffu}},d.direction);
                if(!p) return 1;
                Probe result{};
                hr=probe(d,*p,result);
                if(FAILED(hr)) {
                    std::fwprintf(stderr,L"Probe failed 0x%08lX\n",static_cast<ULONG>(hr));
                    return 1;
                }
                std::wprintf(L"  %u Hz %u channels  shared %ls  exclusive %ls  minimum %.3f ms  default %.3f ms\n",
                             rate,unsigned(p->wave.Format.nChannels),label(result.shared),
                             label(result.exclusive),double(result.minimum)/10000.0,double(result.normal)/10000.0);
            }
        }
        return 0;
    }
    if(id) { std::fwprintf(stderr,L"No active endpoint matches that ID.\n"); return 1; }
    return 0;
}
} // namespace

int wmain(int argc,wchar_t** argv) {
    const bool list=argc==2 && !std::wcscmp(argv[1],L"--list");
    const bool probeOne=argc==3 && !std::wcscmp(argv[1],L"--probe") && *argv[2];
    if(!list && !probeOne) {
        std::wprintf(L"BETTY Audio for Windows\n  betty_audio --list\n  betty_audio --probe \"endpoint ID\"\n"
                     L"Lists active Windows audio endpoints or checks one explicit format target. No streaming.\n");
        return (argc==2 && !std::wcscmp(argv[1],L"--help")) ? 0 : 2;
    }
    const auto hr=CoInitializeEx(nullptr,COINIT_APARTMENTTHREADED);
    if(FAILED(hr)) return 1;
    const auto result=inspect(probeOne ? argv[2] : nullptr);
    CoUninitialize();
    return result;
}
