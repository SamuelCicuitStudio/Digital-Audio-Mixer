# BETTY software

Open one of the **two project folders** in VS Code. Each has its own build, tests and dependencies.

The [control protocol](../protocol/README.md) is a shared specification and codec for Control and both firmware builds. The DAW audio transport stays in BETTY Audio.

| Project | Open this folder | What it does |
| --- | --- | --- |
| [BETTY Control](BETTY-Control/README.md) | `software/BETTY-Control` | The Flutter mixer app for Windows and Android first. It hosts the same console as the hotspot page. Today the console runs with simulated devices and supports session file import and export. |
| [BETTY Audio](BETTY-Audio/README.md) | `software/BETTY-Audio` | Windows C and C++ audio package. WASAPI, Ethernet and diagnostics build locally. ASIO and an installable network soundcard remain planned. |

Control can close while the DAW records. This is a requirement of the [Windows audio design](../docs/architecture/WINDOWS-AUDIO.md). The driver belongs to Audio, independently of the technology used to draw the mixer.

## Where to make changes

- Edit the mixer in [control-ui](../control-ui/README.md) once. The [asset packer](../docs/architecture/BETTY-CONTROL.md#build-once-from-control-ui) supplies the installed app and firmware. See [session storage](../docs/architecture/SESSIONS.md) for portable files and the planned on-mixer library.
- Edit the app shell under [BETTY-Control/lib](BETTY-Control/lib/main.dart). The `windows`, `android`, `macos` and `ios` folders inside Control belong to Flutter. Apple builds need a Mac. The optional [Win32 preview](BETTY-Control/tools/windows-preview/README.md) stays under Control’s tools for comparison.
- Edit the audio package under [BETTY-Audio](BETTY-Audio/README.md). Its [CMake entry point](BETTY-Audio/CMakeLists.txt) builds the Windows tests. The [development kits](../third_party/windows_development/README.md) stay outside the project.
- Device code lives in [firmware](../firmware/README.md) and [fpga](../fpga/README.md).

## Run from the repository root

Follow the [Flutter build steps](BETTY-Control/README.md#build-and-check) for Control. Run the Windows audio tests with Visual Studio C++, CMake and Ninja. The optional interoperability run also needs Python 3.

```powershell
.\software\BETTY-Audio\test.cmd
.\software\BETTY-Audio\test.cmd interop
```
