# BETTY Control · One interface for the browser and installed apps

**Decision · 21 December 2026.** Build the mixer once in [control-ui](../../control-ui/README.md). Package the same HTML, CSS, JavaScript, fonts and icons for the radio and for **one Flutter project**. Dart runs the installed app shell. Faders, meters, scenes, settings and routing stay in the shared web files. A mixer change should require one edit and two sets of tests.

![Tablet discovery and monitor controls in the shared console](../../control-ui/assets/previews/tablet-guide.png)

Use **Scenes** to [save a session on BETTY, keep a local copy or transfer a file](SESSIONS.md). A browser user can take a show to another computer without installing an app.

The [control protocol](../../protocol/README.md) defines the same bytes over the hotspot, venue LAN, wired Ethernet and USB management. The client sends short edits as Protobuf. A whole session uses a compressed binary record with packed sends. Only the verified connection supplies the ingress and role. Windows and Android builds package the codecs. The connection workflows below describe the intended hardware behavior. Pairing and device control remain open.

## Which version to use

| At the show | What opens | How it reaches the mixer |
| --- | --- | --- |
| A guest brings a tablet | Join BETTY’s protected hotspot and open the local address. No install or internet required. | The ESP32-C5 serves the console. Browser requests go to the same gateway that served the files. |
| An engineer uses a laptop or tablet | Open BETTY Control. Its installed copy starts even before connecting. Select **Find BETTY** and confirm the unit ID. | The app discovers local units, requests permission, authenticates and fetches a current snapshot. Manual address entry covers blocked discovery. |
| The venue provides a network | Open the same app or browser console on the management network. | Use the selected LAN path. Wireless access carries control and meters. Wired audio has its own transport. |
| The radio is off | Open the console over working Ethernet or USB network management on a supported computer. | An authenticated wired administrator can re-enable Wi-Fi. The recessed recovery button remains available without software. |
| A DAW is recording | Close Control if desired. | [BETTY Audio](WINDOWS-AUDIO.md) or the USB class driver keeps the stream running independently. |

An installed copy can show the connection screen offline. Show live controls only after authenticating and receiving the device state. No saved session can grant power, select an audio transport or restore P48 on reconnect.

## One source and two delivery paths

| Owner | Files and responsibilities |
| --- | --- |
| Shared console | Maintain [index.html](../../control-ui/index.html), `css/`, `js/`, `assets/brand/`, `assets/fonts/` and `assets/icons/` under `control-ui/`. Keep font licences. Exclude preview images, test fixtures, design comparisons and development tools. |
| Firmware | Generate a compact resource table from that tree during the [ESP32 build](../../firmware/esp32/README.md). Serve the assets locally in hotspot and station modes. U3 reads the matching SPIFFS partition. Wired recovery has a separate U88 allocation and needs a working STM32 delivery path. Keep the Flutter engine off the device. |
| Installed app | Open the [single Flutter project](../../software/BETTY-Control/README.md). Stage the same files under generated assets and include them in the [Flutter asset bundle](https://docs.flutter.dev/ui/assets/assets-and-images). Package a separate executable per OS. Keep generated copies out of source control. |
| Audio | Keep [Windows BETTY Audio](../../software/BETTY-Audio/README.md) in C and C++. USB, PCIe, Ethernet, ASIO, streaming services and device drivers have their own tests and installer. Flutter handles control only. |

**Windows and Android builds · 21 December 2026.** The release-mode APK uses a development key and targets phones and tablets. The Flutter release executable opened the packaged console in WebView2. Its hidden startup test found the navigation, channel strips, logo and session file bridge. The [control session tests](../../software/BETTY-Control/test/control_session_test.dart) cover route expiry, rejected connections and stale snapshots with simulated devices. The [C++ preview](../../software/BETTY-Control/tools/windows-preview/README.md) remains a test fixture until the Flutter app covers its session and permission cases. Live discovery, authentication, embedded network service activation, production signing and hardware control remain open.

## Platform work inside the single Flutter project

| Target | Rendering and build plan | Acceptance check |
| --- | --- | --- |
| Windows first | Use Edge [WebView2 local content](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/working-with-local-content) in a Windows runner or verified Windows plugin. Connect Dart via a [platform bridge](https://docs.flutter.dev/platform-integration/platform-channels). | Validate local asset paths, runtime availability offline, high DPI, keyboard, resizing and plugin lifecycle. |
| Android phones and tablets first | Use Android WebView through [flutter_inappwebview](https://pub.dev/packages/flutter_inappwebview/versions/6.1.5). Package assets and handle local network permissions in the shell. | Validate multitouch, rotation, background and resume, and discovery on a hotspot with no internet. |
| macOS, iPhone and iPad | Use WKWebView through the same Flutter package. Produce separate builds with Apple tooling on a Mac. | Check local network permission, Bonjour, window or tablet layout, signing and suspend recovery. A Mac is still required for qualification. |

The project uses flutter_inappwebview to reach WebView2 on Windows and the system web renderer on mobile and macOS. Use a web view to render the existing console in each installed app. There is no second mixer implemented as Dart widgets and no Flutter Web build to fit into flash. Sharing the source reduces duplicated UI work. The installed app still carries the Flutter engine and uses a platform web renderer. Measure memory, startup and frame pacing on the smallest supported tablet.

## Package and connect

1. Produce one sorted list of relative file paths, byte counts and SHA-256 digests. Verify every local dependency with internet access blocked. Compare the decoded firmware files and installed assets byte-for-byte against the same manifest for each release.
2. Serve each resource with its correct media type and encoding. Keep the entry page and dependencies from the same release. Give the bundle a version and declare compatible control protocol versions. Update firmware assets together with the signed image so rollback also restores its console.
3. For installed clients expose the [BettyApp bridge](../../control-ui/tools/README.md#phone-and-tablet-bridge) only to the packaged local origin. Restrict navigation and accepted methods. The browser uses its gateway directly. Both modes share the same command schema, meters, scenes, roles and error messages. Keep credentials out of the web files.
4. Authenticate the selected device, compare capabilities and request a fresh snapshot. When firmware and app versions differ, disable incompatible actions and explain the required update. Discard late replies after switching units. STM32 enforces access and safety on every write.
5. Run the same workflow on the browser and app. Find a unit, select a monitor, move two faders, save a scene, interrupt the network, reconnect and verify the resulting state. Test two clients with different roles. Measure update size and peak RAM, demonstrate rollback, then close Control during a DAW session and check for discontinuities.

## Build once from control-ui

Run [console_bundle.py](../../control-ui/tools/console_bundle.py) from the repository root. Choose a new build destination outside the source tree. The tool creates the directory and refuses to replace a previous build.

```powershell
python -B control-ui/tools/console_bundle.py --out fpga/build/ui-review
python -B control-ui/tools/console_bundle.py --check fpga/build/ui-review
```

Edit the shared screen only in `control-ui/`. The [Flutter staging tool](../../software/BETTY-Control/prepare.py) produces the installed console. The [radio generator](../../firmware/esp32/web_assets.py) packs the same paths into `resources.bin` in SPIFFS, with an index of paths, MIME types, encodings and byte ranges in the paired firmware. The build manifest supports [asset parity checks](../../control-ui/tools/README.md).

## Radio size budget

The shared console has **44 files, 356,119 bytes raw**. The packed payload is **163,737 bytes**. The 8,820-byte build manifest stays on the build machine. Each [SPIFFS slot](../../firmware/esp32/README.md#console-and-update-slots) is 320 KiB. Each application gets 1,664 KiB separately. Verify the signed release, network buffers, TLS and active connection count before deployment.

[Software overview](../../software/README.md) · [Firmware](../../firmware/README.md) · [Connection policy](../decisions/ADR-005.md#tablet-and-computer-control) · [Test plan](../validation/TEST-PLAN.md)
