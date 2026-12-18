# SPDX-License-Identifier: MIT
param([ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Name='audio_limits',
      [string]$Vivado='D:\AMD\2025.2\Vivado\bin\vivado.bat')
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot\..\..").Path
$parent="$root\build\vivado\aereg4"
$expected=Get-Content "$root\reports\audit\vivado-AE-peer.json" -Raw | ConvertFrom-Json
if ((Get-FileHash "$parent\peer2500\route.dcp").Hash -ne $expected.checkpoint_sha256) {throw 'Changed parent'}
if (Get-Process vivado -ErrorAction SilentlyContinue) {throw 'Vivado is already running'}
$dir=New-Item -ItemType Directory -Path "$parent\$Name"
$proc=[System.Diagnostics.Process]::GetCurrentProcess()
$priority=$proc.PriorityClass
Push-Location $dir.FullName
try {
    $proc.PriorityClass='Idle'
    Copy-Item "$PSScriptRoot\audio_limits.tcl" .
    & $Vivado -mode batch -source audio_limits.tcl
    if ($LASTEXITCODE) {throw "Check $dir\vivado.log"}
} finally {
    Pop-Location
    $proc.PriorityClass=$priority
}
