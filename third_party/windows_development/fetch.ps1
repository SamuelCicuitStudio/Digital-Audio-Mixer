# SPDX-License-Identifier: MIT
# Download only. Do not install the WDK, VS extensions or any drivers.
[CmdletBinding()]
param([switch]$Offline)
$ErrorActionPreference = 'Stop'
$version = '10.0.28000.3231'
$cache = (New-Item -Force -ItemType Directory "$PSScriptRoot/local").FullName
$manifest = "$PSScriptRoot/packages.csv"
foreach ($name in 'microsoft.windows.wdk.x64','microsoft.windows.sdk.cpp.x64','microsoft.windows.sdk.cpp') {
    $base = "$name.$version.nupkg"
    $file = Join-Path $cache $base
    if (!(Test-Path -LiteralPath $file)) {
        if ($Offline) { throw "Missing $base" }
        $url = "https://api.nuget.org/v3-flatcontainer/$name/$version/$base"
        curl.exe -fsSL --retry 2 --connect-timeout 15 --max-time 1500 -o "$file.partial" $url
        if ($LASTEXITCODE) {throw "Failed to download $url"}
        Move-Item -LiteralPath "$file.partial" -Destination $file
    }
    $sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash
    if (Test-Path -LiteralPath $manifest) {
        $row = @(Import-Csv $manifest | Where-Object { $_.file -eq $base })
        if ($row.Count -ne 1 -or $sha -ne $row[0].sha256) {throw "Hash mismatch for $base"}
    }
    if (!$Offline) {
        nuget.exe verify -Signatures $file -NonInteractive -Verbosity quiet
        if ($LASTEXITCODE) {throw "NuGet signature failed for $base"}
    }
    Write-Output "$base $sha"
}
