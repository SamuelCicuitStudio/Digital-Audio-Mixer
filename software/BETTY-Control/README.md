# BETTY Control · Shared Flutter project

Open this folder for the installed app. Keep [BETTY Audio](../BETTY-Audio/README.md) separate. Edit mixer layouts, faders and [session files](../../docs/architecture/SESSIONS.md) in [control-ui](../../control-ui/README.md). The screen still runs the mixer simulation. Device discovery, authentication, remote storage on hardware and live commands are open.

| Module | Role |
| --- | --- |
| [prepare.py](prepare.py) | Stage the shared runtime from the [asset packer](../../control-ui/tools/console_bundle.py) and verify every file. The generated bundle is ignored. |
| [main.dart](lib/main.dart) | Start the Flutter shell with app-local Windows WebView2 data. |
| [console.dart](lib/console.dart) | Host the offline console. Restrict the platform file bridge to the packaged page. |
| [session_files.dart](lib/session_files.dart) | Open a user-selected session, bound its size, check its envelope and use the system save dialog. The shared console checks mixer values and asks for confirmation. |
| [Control session](lib/control_session.dart) | Merge route advertisements by device serial, expire each route, reject previous connection attempts and check role and snapshot revision. No live discovery or device authentication transport yet. |
| [Session tests](test/session_test.dart) | Check packaged resources, bridge origin and file boundaries. |

## Build and check

Use Flutter with Dart 3.11 or later. From the repository root run the steps in order. Regenerate the bundle after changing the web files. The [WebView plugin](https://pub.dev/packages/flutter_inappwebview/versions/6.1.5) needs WebView2 and NuGet on Windows. The [file picker](https://pub.dev/packages/file_selector/versions/1.1.0) uses the operating system dialogs. Android export uses the system document picker.

```powershell
python -B software/BETTY-Control/prepare.py
python -B control-ui/tests/session_files.py
Set-Location software/BETTY-Control
flutter pub get
dart analyze lib test
flutter test --concurrency=1
flutter build windows --release
$exe = (Resolve-Path build/windows/x64/runner/Release/betty_control.exe).Path
$process = Start-Process -FilePath $exe -ArgumentList '--smoke' -WindowStyle Hidden -PassThru -Wait
if ($process.ExitCode) { throw "BETTY Control startup failed with code $($process.ExitCode)" }
```

Windows and Android are first. Use `flutter build apk --debug` for an Android development package. Apple runners need a Mac and platform testing. iOS export is still open. The Windows executable accepts `--smoke` for a hidden startup test of navigation, mixer strips, branding and the file bridge. Build identifiers and icons are development defaults. No installer or hardware validation is implied. The [Windows preview](tools/windows-preview/README.md) remains available until the Flutter builds pass the same tests.

[Software overview](../README.md) · [Delivery and platform plan](../../docs/architecture/BETTY-CONTROL.md)
