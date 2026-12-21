// SPDX-License-Identifier: MIT
// Offline desktop preview. No device bridge, microphone or driver privileges.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <shlobj.h>
#include <wrl.h>
#include <WebView2.h>
#include <filesystem>
#include <string>
#include <string_view>

namespace {
using Microsoft::WRL::Callback;
using Microsoft::WRL::ComPtr;
namespace fs = std::filesystem;
constexpr wchar_t origin[] = L"https://betty.invalid/";
constexpr UINT finishMessage=WM_APP+1;
HWND window=nullptr;
bool smoke=false;
fs::path bundle;
ComPtr<ICoreWebView2Environment> environment;
ComPtr<ICoreWebView2Controller> controller;
ComPtr<ICoreWebView2> browser;

HRESULT finish(int code) {
    if(window) PostMessageW(window,finishMessage,static_cast<WPARAM>(code),0);
    return S_OK;
}
bool local(LPWSTR uri) {
    const bool ok=uri && std::wstring_view(uri).find(origin)==0;
    CoTaskMemFree(uri);
    return ok;
}
void resize() {
    if(!controller || !window) return;
    RECT area{};
    GetClientRect(window,&area);
    controller->put_Bounds(area);
}
HRESULT ready(HRESULT result, ICoreWebView2Controller* value) {
    if(!window) return S_OK;
    if(FAILED(result) || !value) return finish(4);
    controller=value;
    if(FAILED(controller->get_CoreWebView2(&browser))) return finish(5);
    ComPtr<ICoreWebView2Settings> settings;
    ComPtr<ICoreWebView2_3> mapping;
    if(FAILED(browser->get_Settings(&settings)) ||
       FAILED(settings->put_AreHostObjectsAllowed(FALSE)) ||
       FAILED(settings->put_IsWebMessageEnabled(FALSE)) ||
       FAILED(settings->put_AreDevToolsEnabled(FALSE)) ||
       FAILED(settings->put_AreDefaultContextMenusEnabled(FALSE)) ||
       FAILED(browser.As(&mapping)) ||
       FAILED(mapping->SetVirtualHostNameToFolderMapping(L"betty.invalid",bundle.c_str(),
           COREWEBVIEW2_HOST_RESOURCE_ACCESS_KIND_DENY))) return finish(6);
    EventRegistrationToken event{};
    if(FAILED(browser->add_NavigationStarting(Callback<ICoreWebView2NavigationStartingEventHandler>(
        [](ICoreWebView2*,ICoreWebView2NavigationStartingEventArgs* args) -> HRESULT {
            LPWSTR uri=nullptr;
            args->get_Uri(&uri);
            return local(uri) ? S_OK : args->put_Cancel(TRUE);
        }).Get(),&event))) return finish(7);
    if(FAILED(browser->add_NewWindowRequested(Callback<ICoreWebView2NewWindowRequestedEventHandler>(
        [](ICoreWebView2*,ICoreWebView2NewWindowRequestedEventArgs* args) -> HRESULT {
            return args->put_Handled(TRUE);
        }).Get(),&event))) return finish(8);
    if(FAILED(browser->add_PermissionRequested(Callback<ICoreWebView2PermissionRequestedEventHandler>(
        [](ICoreWebView2*,ICoreWebView2PermissionRequestedEventArgs* args) -> HRESULT {
            return args->put_State(COREWEBVIEW2_PERMISSION_STATE_DENY);
        }).Get(),&event))) return finish(9);
    if(FAILED(browser->AddWebResourceRequestedFilter(L"*",COREWEBVIEW2_WEB_RESOURCE_CONTEXT_ALL)) ||
       FAILED(browser->add_WebResourceRequested(Callback<ICoreWebView2WebResourceRequestedEventHandler>(
        [](ICoreWebView2*,ICoreWebView2WebResourceRequestedEventArgs* args) -> HRESULT {
            ComPtr<ICoreWebView2WebResourceRequest> request;
            LPWSTR uri=nullptr;
            if(SUCCEEDED(args->get_Request(&request))) request->get_Uri(&uri);
            if(local(uri)) return S_OK;
            ComPtr<ICoreWebView2WebResourceResponse> denied;
            const auto hr=environment->CreateWebResourceResponse(nullptr,403,L"Offline",L"",&denied);
            return FAILED(hr) ? hr : args->put_Response(denied.Get());
        }).Get(),&event))) return finish(10);
    if(FAILED(browser->add_NavigationCompleted(Callback<ICoreWebView2NavigationCompletedEventHandler>(
        [](ICoreWebView2* view,ICoreWebView2NavigationCompletedEventArgs* args) -> HRESULT {
            BOOL ok=FALSE;
            if(FAILED(args->get_IsSuccess(&ok)) || !ok) return finish(11);
            if(!smoke) return S_OK;
            const auto hr=view->ExecuteScript(
                LR"js((() => {
                    const $ = s => document.querySelector(s);
                    return location.origin === "https://betty.invalid"
                        && !!$("#navigation button") && !!$("#workspace .strips")
                        && $(".brand img").naturalWidth > 0 && document.styleSheets.length > 5
                        && typeof window.BettyApp === "undefined";
                })())js",
                Callback<ICoreWebView2ExecuteScriptCompletedHandler>(
                    [](HRESULT status,LPCWSTR answer) -> HRESULT {
                        return finish(SUCCEEDED(status) && answer &&
                            std::wstring_view(answer)==L"true" ? 0 : 12);
                    }).Get());
            return FAILED(hr) ? finish(13) : S_OK;
        }).Get(),&event))) return finish(14);
    resize();
    if(FAILED(browser->Navigate(L"https://betty.invalid/index.html"))) return finish(15);
    return S_OK;
}

LRESULT CALLBACK procedure(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp) {
    switch(msg) {
    case WM_SIZE: resize(); return 0;
    case WM_SETFOCUS:
        if(controller) controller->MoveFocus(COREWEBVIEW2_MOVE_FOCUS_REASON_PROGRAMMATIC);
        return 0;
    case WM_TIMER: return finish(16);
    case finishMessage:
        if(wp && !smoke) MessageBoxW(hwnd,
            L"Check the WebView2 Runtime and the console folder beside the application.",
            L"BETTY Control could not load",MB_OK|MB_ICONERROR);
        PostQuitMessage(static_cast<int>(wp));
        return 0;
    case WM_DESTROY: window=nullptr; PostQuitMessage(smoke ? 17 : 0); return 0;
    }
    return DefWindowProcW(hwnd,msg,wp,lp);
}
} // namespace

int WINAPI wWinMain(HINSTANCE instance,HINSTANCE,LPWSTR command,int show) {
    smoke=std::wstring_view(command)==L"--smoke";
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    if(FAILED(CoInitializeEx(nullptr,COINIT_APARTMENTTHREADED))) return 1;
    wchar_t exe[32768]{};
    if(!GetModuleFileNameW(nullptr,exe,32768)) return 2;
    bundle=fs::path(exe).parent_path()/L"console";
    PWSTR profile=nullptr;
    if(FAILED(SHGetKnownFolderPath(FOLDERID_LocalAppData,0,nullptr,&profile))) return 2;
    const auto data=fs::path(profile)/L"BETTY"/(smoke ? L"ControlTests" : L"Control");
    CoTaskMemFree(profile);
    WNDCLASSW cls{};
    cls.lpszClassName=L"BETTYControlWindow";
    cls.lpfnWndProc=procedure;
    cls.hInstance=instance;
    cls.hCursor=LoadCursorW(nullptr,IDC_ARROW);
    cls.hbrBackground=static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH));
    if(!RegisterClassW(&cls)) return 2;
    window=CreateWindowW(cls.lpszClassName,L"BETTY Control  |  Offline preview  |  Simulated mixer",
        WS_OVERLAPPEDWINDOW,CW_USEDEFAULT,CW_USEDEFAULT,1280,820,nullptr,nullptr,instance,nullptr);
    if(!window) return 2;
    if(smoke) SetTimer(window,1,35000,nullptr);
    else ShowWindow(window,show);
    auto hr=CreateCoreWebView2EnvironmentWithOptions(nullptr,data.c_str(),nullptr,
        Callback<ICoreWebView2CreateCoreWebView2EnvironmentCompletedHandler>(
            [](HRESULT result,ICoreWebView2Environment* env) -> HRESULT {
                if(!window) return S_OK;
                if(FAILED(result) || !env) return finish(3);
                environment=env;
                const auto status=env->CreateCoreWebView2Controller(window,
                    Callback<ICoreWebView2CreateCoreWebView2ControllerCompletedHandler>(ready).Get());
                return FAILED(status) ? finish(4) : S_OK;
            }).Get());
    if(FAILED(hr)) finish(3);
    MSG message{};
    while(GetMessageW(&message,nullptr,0,0)>0) {
        TranslateMessage(&message);
        DispatchMessageW(&message);
    }
    const int code=static_cast<int>(message.wParam);
    if(controller) controller->Close();
    browser.Reset();
    controller.Reset();
    environment.Reset();
    if(window) DestroyWindow(window);
    CoUninitialize();
    return code;
}
