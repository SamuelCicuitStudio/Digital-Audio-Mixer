# SPDX-License-Identifier: MIT
param([string]$Studio="$PSScriptRoot\..\..\TraceForgerouter\schematic-authoring",
      [string]$Run="interfaces")
$ErrorActionPreference="Stop"
if ($Run -notmatch '^[a-zA-Z0-9_-]+$') {throw "Invalid run label"}
$target=New-Item -ItemType Directory -Path "$PSScriptRoot\..\fpga\build\$Run"
$proc=[System.Diagnostics.Process]::GetCurrentProcess()
$priority=$proc.PriorityClass
Push-Location $Studio
try {
    $proc.PriorityClass="Idle"
    foreach ($inputFile in Get-ChildItem "$PSScriptRoot\studio\*.json" -Exclude ports.json) {
        $out=Join-Path $target.FullName $inputFile.BaseName
        & ..\.venv\Scripts\python.exe -B -m studio author $inputFile.FullName --brief --draft --no-publish -o $out
        if ($LASTEXITCODE) {throw $inputFile}
        $summary=Get-Content "$out\summary.json" -Raw | ConvertFrom-Json
        if ($summary.drawing -ne "verified" -or $summary.sourcePinsChecked -ne $summary.terminals) {
            throw "Review $out"
        }
    }
} finally {
    Pop-Location
    $proc.PriorityClass=$priority
}
