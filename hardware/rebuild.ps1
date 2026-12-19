# SPDX-License-Identifier: MIT
# Only Studio writes schematic, hierarchy, electrical and review artifacts.
[CmdletBinding()]
param(
    [string]$TraceForge = (Join-Path $PSScriptRoot '..\..\TraceForgerouter'),
    [string]$Destination = (Join-Path $PSScriptRoot '..\fpga\build\schematic-review'),
    [switch]$Draft
)
$ErrorActionPreference = 'Stop'
$studio = (Resolve-Path -LiteralPath (Join-Path $TraceForge 'schematic-authoring')).Path
$venv = (Resolve-Path -LiteralPath (Join-Path $TraceForge '.venv')).Path
$python = (Get-Content -LiteralPath (Join-Path $venv 'pyvenv.cfg') |
    Where-Object { $_ -match '^executable = ' }) -replace '^executable = ',''
if (-not $python -or -not (Test-Path -LiteralPath $python)) { throw 'TraceForge Python base executable unavailable' }
$output = [System.IO.Path]::GetFullPath($Destination)
if ((Test-Path -LiteralPath $output) -or (Test-Path -LiteralPath "$output.svg")) { throw "Select a fresh destination for $output and its plan" }
$manifest = Join-Path $PSScriptRoot 'source\BETTY.json'
$proc = [System.Diagnostics.Process]::GetCurrentProcess()
$prior = $proc.PriorityClass
$envBefore = @{}
$envPlan = @{
    PYTHONPATH = "$studio;$(Join-Path $venv 'Lib\site-packages')"
    PYTHONDONTWRITEBYTECODE = '1'
    PYTHONHASHSEED = '0'
    PYTHONUTF8 = '1'
    OPENBLAS_NUM_THREADS = '1'
    OMP_NUM_THREADS = '1'
    MKL_NUM_THREADS = '1'
    NUMEXPR_NUM_THREADS = '1'
}
function Invoke-BettyStudioPython {
    & $python -B @args
    if ($LASTEXITCODE -ne 0) { throw "Review the preceding output from $($args[0]) (status $LASTEXITCODE)" }
}
Push-Location -LiteralPath $studio
try {
    $proc.PriorityClass = 'Idle'
    foreach ($key in $envPlan.Keys) {
        $envBefore[$key] = [Environment]::GetEnvironmentVariable($key)
        [Environment]::SetEnvironmentVariable($key, $envPlan[$key])
    }
    Invoke-BettyStudioPython -m studio describe --brief
    Invoke-BettyStudioPython (Join-Path $PSScriptRoot 'design.py')
    Invoke-BettyStudioPython (Join-Path $PSScriptRoot 'audit.py') --source-only
    Invoke-BettyStudioPython -m studio plan $manifest --map "$output.svg" --brief
    if ($Draft) {
        Invoke-BettyStudioPython -m studio author $manifest --brief --draft -o $output
    } else {
        Invoke-BettyStudioPython -m studio author $manifest --brief -o $output
        Invoke-BettyStudioPython (Join-Path $PSScriptRoot 'audit.py') --folder $output
    }
    Invoke-BettyStudioPython -m studio inspect $output --max-paper A0
} finally {
    foreach ($key in $envBefore.Keys) { [Environment]::SetEnvironmentVariable($key, $envBefore[$key]) }
    $proc.PriorityClass = $prior
    Pop-Location
}
