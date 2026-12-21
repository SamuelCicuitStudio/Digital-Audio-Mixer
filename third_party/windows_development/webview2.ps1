# SPDX-License-Identifier: MIT
[CmdletBinding()]
param([switch]$Offline)
$ErrorActionPreference='Stop'
$folder=(New-Item -ItemType Directory -Force (Join-Path $PSScriptRoot 'local')).FullName
$version='1.0.4402.50'
$pkg="microsoft.web.webview2.$version.nupkg"
$path=Join-Path $folder $pkg
if (!(Test-Path -LiteralPath $path)) {
    if ($Offline){throw "Missing $pkg"}
    curl.exe -fsSL --retry 2 --connect-timeout 15 --max-time 400 "https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/$version/$pkg" -o "$path.partial"
    if($LASTEXITCODE){throw "Download failed"}
    Move-Item -LiteralPath "$path.partial" -Destination $path
}
$sha=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
if($sha -ne 'CE932A5FC2E49A050839434EEC3D31F8FF0B7CB8E2FFCC79CB541B256F4B1F2B'){throw "WebView2 SDK hash mismatch"}
Write-Output "$pkg $sha"
if(!$Offline){
    nuget.exe verify -Signatures $path -NonInteractive -Verbosity quiet
    if($LASTEXITCODE){throw "NuGet signature verification failed"}
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$dest=(New-Item -ItemType Directory -Force (Join-Path $folder 'webview2')).FullName
$zip=[IO.Compression.ZipFile]::OpenRead($path)
try{
    foreach($file in 'LICENSE.txt','build/native/include/WebView2.h','build/native/x64/WebView2Loader.dll.lib','build/native/x64/WebView2Loader.dll'){
        $entry=$zip.GetEntry($file)
        if(!$entry){$zip.Entries|Where-Object {$_.FullName -match 'WebView2Loader|LICENSE.txt'}|Select-Object -ExpandProperty FullName;throw "Missing $file"}
        [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,(Join-Path $dest $entry.Name),$true)
    }
}finally{$zip.Dispose()}
