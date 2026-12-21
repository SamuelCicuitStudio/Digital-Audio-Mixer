# Windows development cache

Target Windows 11 x64 and Visual Studio 2026. Follow [Microsoft’s supported kits](https://learn.microsoft.com/en-us/windows-hardware/drivers/download-the-wdk) and [WDK NuGet instructions](https://learn.microsoft.com/en-us/windows-hardware/drivers/install-the-wdk-using-nuget). The first [offline host tests](../../software/README.md) use the existing C++ environment.

## Desktop preview

Run `& ./third_party/windows_development/webview2.ps1` to fetch the pinned [Microsoft WebView2 SDK](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.4402.50). It checks the SHA-256 and NuGet signature before extracting the x64 loader, import library, header and license under `local/webview2`. Use `-Offline` to re-extract an already verified package after checking its digest. The local user interface follows [Microsoft’s local content guidance](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/working-with-local-content). The installed WebView2 Runtime is required to run the preview.

## Driver development

The ignored `local` directory also holds three Microsoft NuGet packages at 10.0.28000.3231. These are the [x64 WDK](https://www.nuget.org/packages/Microsoft.Windows.WDK.x64/10.0.28000.3231), [x64 SDK libraries](https://www.nuget.org/packages/Microsoft.Windows.SDK.CPP.x64/10.0.28000.3231) and [SDK C++ headers and tools](https://www.nuget.org/packages/Microsoft.Windows.SDK.CPP/10.0.28000.3231). Review Microsoft’s package terms before installation or redistribution. The machine’s existing system SDK remains unchanged.

```powershell
& ./third_party/windows_development/fetch.ps1
& ./third_party/windows_development/fetch.ps1 -Offline
```

The first command downloads serially and verifies signatures with NuGet. Both commands check SHA-256 against [packages.csv](packages.csv). The driver project will still require the Visual Studio WDK component, compatible toolset, driver signing and test infrastructure. No system driver, certificate, boot change or ASIO SDK is provisioned. Study the pinned [Microsoft sample selections](../host_transport/README.md) before implementing the audio endpoints.
