# SPDX-License-Identifier: MIT
[CmdletBinding()]
param(
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$')][string]$Run='aereg4',
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$')][string]$Scenario='peer2500',
    [string]$Vivado='D:\AMD\2025.2\Vivado\bin\vivado.bat'
)
$ErrorActionPreference='Stop'
$root=(Resolve-Path "$PSScriptRoot\..\..").Path
$parent="$root\build\vivado\$Run"
$dir="$parent\$Scenario"
if (Get-Process vivado -ErrorAction SilentlyContinue) {throw 'Vivado is already running'}
& "$PSScriptRoot\build.ps1" -Run $Run -Revision AE -Spread -Resume -Until report -Vivado $Vivado
if (Test-Path -LiteralPath $dir) {throw 'Choose a new scenario name'}
New-Item -ItemType Directory -Path $dir | Out-Null
Copy-Item "$root\constraints\vivado\peer.xdc" $dir
$proc=[System.Diagnostics.Process]::GetCurrentProcess()
$priority=$proc.PriorityClass
Push-Location $dir
try {
    $proc.PriorityClass='Idle'
    Get-FileHash -LiteralPath '..\route.dcp','peer.xdc',"$PSScriptRoot\step.tcl","$PSScriptRoot\peer.tcl","$PSScriptRoot\report.tcl" |
        Select-Object Path,Hash | ConvertTo-Json | Set-Content inputs.json -Encoding ascii
    foreach ($stage in 'peer','report') {
        & $Vivado -mode batch -log "$stage.log" -journal "$stage.jou" -source "$PSScriptRoot\step.tcl" -tclargs $stage 4
        if ($LASTEXITCODE -ne 0 -or !(Select-String -LiteralPath "$stage.log" -Pattern "^BETTY complete $stage seconds=[0-9]+$" -Quiet)) {
            throw "Check $dir\$stage.log"
        }
        $artifact=if ($stage -eq 'peer') {'route.dcp'} else {'timing.rpt'}
        (Get-FileHash $artifact).Hash.ToLowerInvariant() | Set-Content "$stage.sha256" -Encoding ascii
    }
} finally {
    Pop-Location
    $proc.PriorityClass=$priority
}
