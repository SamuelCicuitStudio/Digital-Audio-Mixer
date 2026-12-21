// SPDX-License-Identifier: MIT
#include "wasapi.hpp"
#include "packets.hpp"
#include <mmdeviceapi.h>
#include <wrl/client.h>
#include <initguid.h>
#include <functiondiscoverykeys_devpkey.h>

namespace betty::usb {
using Microsoft::WRL::ComPtr;
namespace {
HRESULT registry(ComPtr<IMMDeviceEnumerator>& result) {
    return CoCreateInstance(__uuidof(MMDeviceEnumerator),nullptr,CLSCTX_INPROC_SERVER,
                            IID_PPV_ARGS(result.GetAddressOf()));
}

HRESULT describe(IMMDevice& device, Device& info) {
    DWORD state=0;
    auto hr=device.GetState(&state);
    if(FAILED(hr)) return hr;
    if(!(state&DEVICE_STATE_ACTIVE)) return AUDCLNT_E_DEVICE_INVALIDATED;
    ComPtr<IMMEndpoint> endpoint;
    hr=device.QueryInterface(IID_PPV_ARGS(endpoint.GetAddressOf()));
    if(FAILED(hr)) return hr;
    EDataFlow flow=eAll;
    hr=endpoint->GetDataFlow(&flow);
    if(FAILED(hr)) return hr;
    if(flow!=eCapture && flow!=eRender) return E_INVALIDARG;
    info.direction=flow==eCapture ? Direction::capture : Direction::playback;
    LPWSTR id=nullptr;
    hr=device.GetId(&id);
    if(FAILED(hr)) return hr;
    info.id=id;
    CoTaskMemFree(id);
    ComPtr<IPropertyStore> props;
    hr=device.OpenPropertyStore(STGM_READ,props.GetAddressOf());
    if(FAILED(hr)) return hr;
    PROPVARIANT value{};
    if(SUCCEEDED(props->GetValue(PKEY_Device_FriendlyName,&value)) &&
       value.vt==VT_LPWSTR && value.pwszVal) info.name=value.pwszVal;
    PropVariantClear(&value);
    if(SUCCEEDED(props->GetValue(PKEY_Device_ContainerId,&value)) &&
       value.vt==VT_CLSID && value.puuid) info.container=*value.puuid;
    PropVariantClear(&value);
    return S_OK;
}

HRESULT activate(const std::wstring& id, Direction direction,const GUID& expected,
                 ComPtr<IAudioClient>& client) {
    if(id.empty() || IsEqualGUID(expected,GUID_NULL)) return E_INVALIDARG;
    ComPtr<IMMDeviceEnumerator> devices;
    auto hr=registry(devices);
    if(FAILED(hr)) return hr;
    ComPtr<IMMDevice> device;
    hr=devices->GetDevice(id.c_str(),device.GetAddressOf());
    if(FAILED(hr)) return hr;
    Device actual{};
    hr=describe(*device.Get(),actual);
    if(FAILED(hr)) return hr;
    if(actual.id!=id || actual.direction!=direction || !IsEqualGUID(actual.container,expected))
        return AUDCLNT_E_DEVICE_INVALIDATED;
    return device->Activate(__uuidof(IAudioClient),CLSCTX_INPROC_SERVER,nullptr,
                            reinterpret_cast<void**>(client.GetAddressOf()));
}

struct Port {
    ComPtr<IAudioClient> client;
    Plan format{};
    HANDLE event=nullptr;
    bool started=false;
    HRESULT open(const Config& cfg,Direction direction,const std::wstring& id,
                 const GUID& container,unsigned frames) {
        const auto request=plan(cfg,direction);
        if(!request) return id.empty() ? S_OK : E_INVALIDARG;
        format=*request;
        auto hr=activate(id,direction,container,client);
        if(FAILED(hr)) return hr;
        if(query(*client.Get(),format,AUDCLNT_SHAREMODE_EXCLUSIVE)!=Support::exact)
            return AUDCLNT_E_UNSUPPORTED_FORMAT;
        const auto period=static_cast<REFERENCE_TIME>(
            (10000000ULL*frames+cfg.rate/2)/cfg.rate);
        hr=client->Initialize(AUDCLNT_SHAREMODE_EXCLUSIVE,AUDCLNT_STREAMFLAGS_EVENTCALLBACK,
                              period,period,&format.wave.Format,nullptr);
        // A rounded or unaligned period requires another explicit selection.
        if(FAILED(hr)) return hr;
        UINT32 actual=0;
        hr=client->GetBufferSize(&actual);
        if(FAILED(hr)) return hr;
        if(actual!=frames) return AUDCLNT_E_BUFFER_SIZE_NOT_ALIGNED;
        event=CreateEventW(nullptr,FALSE,FALSE,nullptr);
        if(!event) return HRESULT_FROM_WIN32(GetLastError());
        return client->SetEventHandle(event);
    }
    HRESULT start() {
        if(!client) return S_OK;
        const auto hr=client->Start();
        started=SUCCEEDED(hr);
        return hr;
    }
    HRESULT stop() {
        if(!started) return S_OK;
        started=false;
        const auto hr=client->Stop();
        return FAILED(hr) ? hr : client->Reset();
    }
    void release() {
        client.Reset();
        if(event) CloseHandle(event);
        event=nullptr;
    }
};

class Wasapi final : public Driver {
    Port input_,output_;
    ComPtr<IAudioCaptureClient> reader_;
    ComPtr<IAudioRenderClient> writer_;
    unsigned frames_=0;
    bool prefer_playback_=false;
public:
    ~Wasapi() override { close(); }
    HRESULT configure(const Selection& s,const Binding& b) override {
        if(input_.client || output_.client || !matches(s,b)) return E_INVALIDARG;
        frames_=s.frames;
        auto hr=input_.open(s.config,Direction::capture,b.capture,b.container,frames_);
        if(FAILED(hr)) return hr;
        hr=output_.open(s.config,Direction::playback,b.playback,b.container,frames_);
        if(FAILED(hr)) return hr;
        if(input_.client) {
            hr=input_.client->GetService(IID_PPV_ARGS(reader_.GetAddressOf()));
            if(FAILED(hr)) return hr;
        }
        if(output_.client)
            return output_.client->GetService(IID_PPV_ARGS(writer_.GetAddressOf()));
        return S_OK;
    }
    HRESULT start() override {
        if(writer_) {
            // Exclusive event playback requires a complete buffer even at startup.
            const auto hr=send(*writer_.Get(),output_.format,frames_,Block{},true);
            if(FAILED(hr)) return hr;
        }
        auto hr=input_.start();
        if(FAILED(hr)) return hr;
        return output_.start();
    }
    Event wait(DWORD timeout,HANDLE cancel) override {
        HANDLE events[3]{};
        Event which[3]{};
        DWORD n=0;
        auto append=[&](HANDLE h,Event kind) {
            if(h) { events[n]=h; which[n++]=kind; }
        };
        append(cancel,Event::cancelled);
        // WaitForMultipleObjects gives priority to the lowest ready index.
        if(prefer_playback_) append(output_.event,Event::playback);
        append(input_.event,Event::capture);
        if(!prefer_playback_) append(output_.event,Event::playback);
        if(!n) return Event::failed;
        const auto rc=WaitForMultipleObjects(n,events,FALSE,timeout);
        if(rc==WAIT_TIMEOUT) return Event::idle;
        if(rc-WAIT_OBJECT_0>=n) return Event::failed;
        const auto event=which[rc-WAIT_OBJECT_0];
        prefer_playback_=event==Event::capture;
        return event;
    }
    HRESULT read(Block& out) override {
        return reader_ ? receive(*reader_.Get(),input_.format,out) : E_UNEXPECTED;
    }
    HRESULT write(const Block& in,bool silent) override {
        return writer_ ? send(*writer_.Get(),output_.format,frames_,in,silent) : E_UNEXPECTED;
    }
    HRESULT close() override {
        const auto play=output_.stop();
        const auto capture=input_.stop();
        writer_.Reset();
        reader_.Reset();
        output_.release();
        input_.release();
        prefer_playback_=false;
        return FAILED(play) ? play : capture;
    }
};
} // namespace

HRESULT enumerate(std::vector<Device>& devices) {
    devices.clear();
    ComPtr<IMMDeviceEnumerator> host;
    auto hr=registry(host);
    if(FAILED(hr)) return hr;
    ComPtr<IMMDeviceCollection> collection;
    hr=host->EnumAudioEndpoints(eAll,DEVICE_STATE_ACTIVE,collection.GetAddressOf());
    if(FAILED(hr)) return hr;
    UINT count=0;
    hr=collection->GetCount(&count);
    if(FAILED(hr)) return hr;
    for(UINT i=0;i<count;++i) {
        ComPtr<IMMDevice> device;
        hr=collection->Item(i,device.GetAddressOf());
        if(FAILED(hr)) return hr;
        Device d{};
        hr=describe(*device.Get(),d);
        if(hr==AUDCLNT_E_DEVICE_INVALIDATED) continue;
        if(FAILED(hr)) return hr;
        devices.push_back(std::move(d));
    }
    return S_OK;
}

HRESULT probe(const Device& device,const Plan& request,Probe& result) {
    ComPtr<IAudioClient> client;
    auto hr=activate(device.id,device.direction,device.container,client);
    if(FAILED(hr)) return hr;
    hr=client->GetDevicePeriod(&result.normal,&result.minimum);
    if(FAILED(hr)) return hr;
    result.shared=query(*client.Get(),request,AUDCLNT_SHAREMODE_SHARED);
    result.exclusive=query(*client.Get(),request,AUDCLNT_SHAREMODE_EXCLUSIVE);
    return S_OK;
}
std::unique_ptr<Driver> make_wasapi() { return std::make_unique<Wasapi>(); }
} // namespace betty::usb
