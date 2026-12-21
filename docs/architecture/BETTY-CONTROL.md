# BETTY Control · One interface for the browser and installed apps

**Decision · 21 December 2026.** Build the mixer once in [control-ui](../../control-ui/README.md). Package the same HTML, CSS, JavaScript, fonts and icons for the radio and for **one Flutter project**. Dart runs the installed app shell. Faders, meters, scenes, settings and routing stay in the shared web files. A mixer change should require one edit and two sets of tests.

![Tablet discovery and monitor controls in the shared console](../../control-ui/assets/previews/tablet-guide.png)

Use **Scenes** to [save a session on BETTY, keep a local copy or transfer a file](SESSIONS.md). A browser user can take a show to another computer without installing an app.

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
| Firmware | Generate a compact resource table from that tree during the [ESP32 build](../../firmware/esp32/README.md). Serve the assets locally in hotspot and station modes. The wired management gateway must serve the same version when Wi-Fi is disabled. Prove how it obtains those bytes with the radio disabled. Keep the Flutter engine off the device. |
| Installed app | Open the [single Flutter project](../../software/BETTY-Control/README.md). Stage the same files under generated assets and include them in the [Flutter asset bundle](https://docs.flutter.dev/ui/assets/assets-and-images). Package a separate executable per OS. Keep generated copies out of source control. |
| Audio | Keep [Windows BETTY Audio](../../software/BETTY-Audio/README.md) in C and C++. USB, PCIe, Ethernet, ASIO, streaming services and device drivers have their own tests and installer. Flutter handles control only. |

**Windows build checked on 21 December 2026.** The Flutter release executable opened the packaged console in WebView2. Its hidden startup test found the navigation, channel strips, logo and session file bridge. The [control session tests](../../software/BETTY-Control/test/control_session_test.dart) cover route expiry, rejected connections and stale snapshots with simulated devices. The [C++ preview](../../software/BETTY-Control/tools/windows-preview/README.md) remains a test fixture until the Flutter app covers its session and permission cases. Live discovery, authentication, the embedded web server, signed packages and hardware control remain open.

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

Only edit `control-ui/`. Feed the generated `console/` tree to the Flutter build. Feed `resources.bin` and `manifest.json` to the embedded web server build. The manifest gives the relative path, MIME type, encoding, offset, lengths and checksum. Keep the raw tree on the build machine. Only the packed resources and index belong on the board. Each project can run the same packer into its own ignored build directory when built separately. A release compares them to a single approved manifest. The [offline check](../../control-ui/tools/README.md) validates file parity. [prepare.py](../../software/BETTY-Control/prepare.py) stages and verifies the app assets. Embedded server integration remains open.

## Radio size budget

The current [Windows asset selection](../../software/BETTY-Control/tools/windows-preview/CMakeLists.txt) contains **42 files, 343,046 bytes raw**. Selecting the smaller of raw and gzip level 9 for each file gives **158,959 bytes** before the resource table, alignment and signing. The generated manifest adds **8,413 bytes** for **167,372 bytes** combined. This measurement covers the preview assets only. The [ESP32 partition table](../../firmware/esp32/partitions.csv) has two application slots of 1,966,080 bytes **each**. Require the complete signed image with networking, TLS, update support and the console to fit either slot independently. Never add the two capacities together. Budget browser connections, streaming buffers and TLS separately in RAM.

[Software overview](../../software/README.md) · [Firmware](../../firmware/README.md) · [Connection policy](../decisions/ADR-005.md#tablet-and-computer-control) · [Test plan](../validation/TEST-PLAN.md)
