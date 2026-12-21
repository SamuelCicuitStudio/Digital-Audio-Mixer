@echo off
setlocal
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
if not exist "%VSWHERE%" exit /b 1
for /f "usebackq delims=" %%D in (`"%VSWHERE%" -products * -prerelease -latest -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "BETTY_VS=%%D"
if not defined BETTY_VS exit /b 1
call "%BETTY_VS%\Common7\Tools\VsDevCmd.bat" -host_arch=x64 -arch=x64 -no_logo
if errorlevel 1 exit /b 1
set "PATH=%BETTY_VS%\Common7\IDE\CommonExtensions\Microsoft\CMake\Ninja;%PATH%"
set "OUT=%~dp0build"
cmake -S "%~dp0." -B "%OUT%" -G Ninja -DCMAKE_CXX_COMPILER=cl -DCMAKE_BUILD_TYPE=Release
if errorlevel 1 exit /b 1
cmake --build "%OUT%" --parallel 1
if errorlevel 1 exit /b 1
ctest --test-dir "%OUT%" --verbose
exit /b %errorlevel%
