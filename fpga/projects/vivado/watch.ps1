# SPDX-License-Identifier: MIT
# Follow Vivado's actual log files. This observer has no handle to the build process.
param(
    [ValidatePattern('^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$')]
    [string]$Run = 'aereg4',
    [switch]$Once
)
$ErrorActionPreference = 'Stop'
$dir = (Resolve-Path -LiteralPath "$PSScriptRoot\..\..\build\vivado\$Run").Path
$steps = @('project','synth','opt','place','inspect','route','report')
if (!$Once) { $Host.UI.RawUI.WindowTitle = "BETTY - Vivado live log - $Run" }
Write-Host "BETTY   /   Vivado 2025.2   /   $Run" -ForegroundColor Cyan
Write-Host "$dir"
Write-Host 'Read only. Close this window or press Ctrl+C to stop watching. The build continues.'
Write-Host 'WNS = worst setup slack | WHS = worst hold slack | Negative ns = timing missed.'
Write-Host 'During routing, failed nets are connections still to finish. Check the final route status.'
$step = ''
$reader = $null
$heartbeat = Get-Date
try {
    do {
        $ready = @($steps | Where-Object { Test-Path -LiteralPath "$dir\$_.sha256" })
        $next = $steps[$ready.Count]
        if ($next -and $next -ne $step -and (Test-Path -LiteralPath "$dir\$next.log")) {
            if ($reader) { $reader.Dispose() }
            $step = $next
            $file = "$dir\$step.log"
            Write-Host "Verified stages: $($ready -join ' > ')   |   Following $step.log" -ForegroundColor Cyan
            $stream = [IO.File]::Open($file,'Open','Read',([IO.FileShare]::ReadWrite -bor [IO.FileShare]::Delete))
            $reader = [IO.StreamReader]::new($stream)
            $old = $reader.ReadToEnd() -split '\r?\n' | Where-Object { $_.Trim() -and $_ -notmatch '^# ' }
            $old | Select-Object -Last 18 | ForEach-Object { Write-Host $_ }
        }
        if ($reader) {
            while ($null -ne ($line = $reader.ReadLine())) {
                if ($line -match '^(ERROR|CRITICAL WARNING|BETTY failure)') { Write-Host $line -ForegroundColor Red }
                elseif ($line -match 'WNS=|overlaps|^Phase |^WARNING') { Write-Host $line -ForegroundColor Yellow }
                elseif ($line.Trim()) { Write-Host $line }
            }
        }
        if ($ready.Count -eq $steps.Count) {
            Write-Host 'All stages have completion markers. Check timing and coverage before hardware use.' -ForegroundColor Green
            Select-String -LiteralPath "$dir\timing.rpt" -Pattern 'Design Timing Summary' -Context 0,10 |
                ForEach-Object { $_.Context.PostContext }
            break
        }
        if ($Once) { break }
        if (((Get-Date) - $heartbeat).TotalSeconds -ge 30) {
            $heartbeat = Get-Date
            $msg = if ($step) { "Last $step.log update $((Get-Item -LiteralPath $file).LastWriteTime.ToString('HH:mm:ss'))" }
                   else { 'Waiting for the first stage log' }
            Write-Host "[$($heartbeat.ToString('HH:mm:ss'))] $msg" -ForegroundColor DarkGray
        }
        Start-Sleep -Seconds 2
    } while ($true)
} finally {
    if ($reader) { $reader.Dispose() }
}
