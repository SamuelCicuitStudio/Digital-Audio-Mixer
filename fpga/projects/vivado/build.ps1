# SPDX-License-Identifier: MIT
# Native Windows, Vivado 2025.2. No ISE state, hardware connection or bitstream.
[CmdletBinding()]
param(
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$')]
    [string]$Run = 'y4',
    [ValidateRange(1,8)][int]$Threads = 4,
    [ValidateSet('inputs','project','synth','opt','place','inspect','route','report')]
    [string]$Until = 'report',
    [switch]$Resume,
    [string]$Vivado = 'D:\AMD\2025.2\Vivado\bin\vivado.bat'
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath "$PSScriptRoot\..\..").Path
$dir = Join-Path $root "build\vivado\$Run"
if ($Until -ne 'inputs') {$Vivado = (Get-Item -LiteralPath $Vivado).FullName}
$expected = (Get-Content -LiteralPath "$root\reports\audit\regression-Y.json" -Raw | ConvertFrom-Json).sha256
# The simulation reference covers the RTL and manifest. Pin the two clock files too.
$expected | Add-Member -NotePropertyMembers @{
    'constraints/ise/system.ucf' = '9ce9c0fd2f136999f00617da17836f09d1c9d29b0bea8ac6dd4ff7962230c427'
    'constraints/vivado/system.xdc' = '1a5f9d46b9eff4099d1dd17837aea02bd835f7df3650fa63dc1c25482fa4f40f'
}

function Get-BettyDigest([string]$File) {
    (Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Get-BettySources([string]$Base) {
    $list = 'simulation/system.f'
    if ((Get-BettyDigest "$Base\$list") -ne $expected.$list) {throw 'Expected the revision Y source list'}
    $rtl = @(Get-Content -LiteralPath "$Base\$list" | Where-Object { $_ -like 'rtl/*' })
    if ($rtl.Count -ne 31) {throw 'Expected 31 RTL sources'}
    $hashes = [ordered]@{}
    foreach ($path in ($rtl + @($list,'constraints/ise/system.ucf','constraints/vivado/system.xdc'))) {
        $actual = Get-BettyDigest "$Base\$path"
        if ($actual -ne $expected.$path) {
            throw "Revision Y mismatch in $path"
        }
        $hashes[$path] = $actual
    }
    return $hashes
}

if (!$Resume) {
    if (Test-Path -LiteralPath $dir) {throw "Run $Run exists. Use -Resume or a new -Run name."}
    $manifest = Get-BettySources $root
    New-Item -ItemType Directory -Path $dir | Out-Null
    foreach ($path in $manifest.Keys) {
        $target = Join-Path "$dir\inputs" $path
        [void][System.IO.Directory]::CreateDirectory((Split-Path -Parent $target))
        [System.IO.File]::Copy((Join-Path $root $path),$target)
    }
    $manifest | ConvertTo-Json | Set-Content -LiteralPath "$dir\inputs.json" -Encoding ascii
}

# Do not overwrite the progress of another invocation in the same directory.
$lock = [System.IO.File]::Open("$dir\build.lock",'OpenOrCreate','ReadWrite','None')
Push-Location -LiteralPath $dir
try {
    $record = Get-Content -LiteralPath 'inputs.json' -Raw | ConvertFrom-Json
    $snapshot = Get-BettySources "$dir\inputs"
    foreach ($path in $snapshot.Keys) {
        if ($record.$path -ne $snapshot[$path]) {throw "Changed input snapshot: $path"}
    }
    Write-Output "Verified revision Y in $dir (31 RTL sources, system.f, UCF and XDC)"
    if ($Until -eq 'inputs') {return}
    $startedNew = $false
    foreach ($stage in @('project','synth','opt','place','inspect','route','report')) {
        $stamp = "$stage.sha256"
        $artifact = switch ($stage) {
            'inspect' {'place_core_max.tsv'}
            'report'  {'timing.rpt'}
            'project' {'gui\betty.xpr'}
            default   {"$stage.dcp"}
        }
        $scripts = Get-FileHash -LiteralPath "$PSScriptRoot\step.tcl","$PSScriptRoot\$stage.tcl" |
            Select-Object Path,Hash
        if (Test-Path -LiteralPath $stamp) {
            if ($startedNew) {throw "Stale downstream checkpoint at $stage. Use a new -Run."}
            $previous = Get-Content -LiteralPath "$stage.scripts.json" -Raw | ConvertFrom-Json
            if (($scripts.Hash -join ',') -ne ($previous.Hash -join ',') -or
                (Get-BettyDigest $artifact) -ne (Get-Content -LiteralPath $stamp -Raw).Trim()) {
                throw "Changed $stage script or output. Use a new -Run."
            }
            Write-Output "Verified $artifact"
        } else {
            if ($stage -notin 'project','inspect') { $startedNew = $true }
            $scripts | ConvertTo-Json | Set-Content -LiteralPath "$stage.scripts.json" -Encoding ascii
            & $Vivado -mode batch -log "$stage.log" -journal "$stage.jou" -source "$PSScriptRoot\step.tcl" -tclargs $stage $Threads
            if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath $artifact) -or
                !(Select-String -LiteralPath "$stage.log" -Pattern "^BETTY complete $stage seconds=[0-9]+$" -Quiet)) {
                throw "Incomplete $stage. Inspect $dir\$stage.log before resuming."
            }
            Get-BettyDigest $artifact | Set-Content -LiteralPath $stamp -Encoding ascii
        }
        if ($stage -eq $Until) {break}
    }
    if (Test-Path -LiteralPath 'report.sha256') {
        Select-String -LiteralPath 'timing.rpt' -Pattern 'Design Timing Summary' -Context 0,10 |
            ForEach-Object { $_.Context.PostContext }
    }
    Write-Output "Completed through $Until in $dir. Completion does not imply timing closure."
} finally {
    Pop-Location
    $lock.Dispose()
}
