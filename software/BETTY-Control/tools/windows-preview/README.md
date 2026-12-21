# BETTY Control · Windows preview

**Optional Windows preview for BETTY Control** · Open [CMakeLists.txt](CMakeLists.txt) in this folder. Run `test.cmd` to configure and test this project on Windows x64. Build output stays in the local ignored `build` folder.

## Technology

The [production plan](../../../../docs/architecture/BETTY-CONTROL.md) packages the browser mixer and firmware assets in one Flutter project. Dart will manage discovery, permissions, connection and lifecycle. Windows requires a WebView2 integration. This folder currently builds the C++17 Win32 and WebView2 preview. Preserve its tests and offline asset selection during migration. The separate [BETTY Audio package](../../../BETTY-Audio/README.md) handles the DAW connection.

## Open the desktop preview

Run `software\BETTY-Control\tools\windows-preview\build\BETTY Control.exe` after building. Keep `WebView2Loader.dll`, its license and the `console` folder beside the executable. The window displays a simulated mixer. It does not require BETTY hardware or an audio driver. Closing the window closes the preview.

![Offline mixer preview and tablet controls](../../../../control-ui/assets/previews/tablet-guide.png)

The [Win32 application](src/desktop.cpp) loads local HTML, scripts, fonts and artwork in the existing WebView2 Runtime. The test launches it hidden with `--smoke` and checks the mixer strips, navigation, styles and branding. A new workstation needs the [WebView2 SDK download](../../../../third_party/windows_development/README.md) and the Runtime.

| Part | Location or plan |
| --- | --- |
| Session and discovery | [src/session.hpp](src/session.hpp) groups observations by serial, keeps the active control path and rejects late replies from previous connections. |
| Permissions | The offline session requires authentication and a current snapshot. Only an administrator connected through NETWORK or USB management may request Wi-Fi shutdown. The STM32 must verify every request independently. |
| Tests | [tests/test_session.cpp](tests/test_session.cpp) covers discovery, three roles on three paths, stale snapshots and disconnect. |
| Mixer UI | Reuse the [browser console](../../../../control-ui/README.md) and its local assets in the installed client. Add real discovery, transport, pairing, meters, scenes, patch review, device status and approved update upload. |

The shell, console and independent `betty_control_test.exe` are available offline. Connecting the session code to live discovery, authentication and mixer commands remains open. The DAW must keep recording when this application closes.

[Back to BETTY Control](../../README.md) · [BETTY Audio](../../../BETTY-Audio/README.md)
