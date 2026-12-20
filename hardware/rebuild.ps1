# SPDX-License-Identifier: MIT
# Only Studio writes schematic, hierarchy, electrical and review artifacts.
[CmdletBinding()]
param(
    [string]$TraceForge,
    [string]$Destination,
    [string]$KiCad = 'C:\Program Files\KiCad\10.0',
    [switch]$Draft
)
$ErrorActionPreference = 'Stop'
# Windows PowerShell can bind -File defaults before setting the script root.
if (-not $TraceForge) { $TraceForge = Join-Path $PSScriptRoot '..\..\TraceForgerouter' }
if (-not $Destination) { $Destination = Join-Path $PSScriptRoot '..\fpga\build\schematic-review' }
$studio = (Resolve-Path -LiteralPath (Join-Path $TraceForge 'schematic-authoring')).Path
$venv = (Resolve-Path -LiteralPath (Join-Path $TraceForge '.venv')).Path
$python = (Get-Content -LiteralPath (Join-Path $venv 'pyvenv.cfg') |
    Where-Object { $_ -match '^executable = ' }) -replace '^executable = ',''
if (-not $python -or -not (Test-Path -LiteralPath $python)) { throw 'TraceForge Python base executable unavailable' }
$output = [System.IO.Path]::GetFullPath($Destination)
if ((Test-Path -LiteralPath $output) -or (Test-Path -LiteralPath "$output.svg")) { throw "Select a fresh destination for $output and its plan" }
$manifest = Join-Path $PSScriptRoot 'source\BETTY.json'
$adapter = Join-Path $PSScriptRoot 'forge.py'
$pcbPython = Join-Path $KiCad 'bin\python.exe'
$cli = Join-Path $KiCad 'bin\kicad-cli.exe'
$proc = [System.Diagnostics.Process]::GetCurrentProcess()
$prior = $proc.PriorityClass
$envBefore = @{}
$envPlan = @{
    PYTHONPATH = "$studio;$(Join-Path $venv 'Lib\site-packages')"
    KICAD10_FOOTPRINT_DIR = (Join-Path $KiCad 'share\kicad\footprints')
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
    Invoke-BettyStudioPython (Join-Path $PSScriptRoot 'audit.py') --source-only --footprints $env:KICAD10_FOOTPRINT_DIR
    Invoke-BettyStudioPython -m studio plan $manifest --map "$output.svg" --brief
    if ($Draft) {
        Invoke-BettyStudioPython $adapter author $manifest --brief --draft -o $output
    } else {
        Invoke-BettyStudioPython $adapter author $manifest --brief -o $output
        Invoke-BettyStudioPython (Join-Path $PSScriptRoot 'audit.py') --folder $output
    }
    Invoke-BettyStudioPython -m studio inspect $output --max-paper A0
    if (-not $Draft) {
        # Use KiCad's own Python runtime for pcbnew. Keep Studio's venv off its path.
        $env:PYTHONPATH = ''
        foreach ($board in 'HP','USB','NET','TOP','BOT','MAIN') {
            $dir = Join-Path $output $board
            & $pcbPython -B (Join-Path $PSScriptRoot 'pcb.py') $board $dir
            if ($LASTEXITCODE -ne 0) { throw "$board placement failed" }
            $extra = @()
            if ($board -ne 'MAIN') { $extra += '--schematic-parity' }
            & $cli pcb drc (Join-Path $dir "BETTY-$board.kicad_pcb") --severity-error --format json -o (Join-Path $dir 'placement-drc.json') @extra
            if ($LASTEXITCODE -ne 0) { throw "$board DRC failed" }
        }
        # wxWidgets registers its image handlers again for each LoadBoard.
        # Windows PowerShell otherwise promotes that diagnostic to an error
        # when a caller saves the command log. Preserve other stderr and exits.
        foreach ($task in 'check_boards.py','pcb_view.py') {
            try {
                $ErrorActionPreference = 'Continue'
                & $pcbPython -B (Join-Path $PSScriptRoot $task) $output 2>&1 |
                    Where-Object { $_ -notmatch '^Adding duplicate image handler for ' }
            } finally { $ErrorActionPreference = 'Stop' }
            if ($LASTEXITCODE -ne 0) { throw "Review the preceding output from $task" }
        }
    }
} finally {
    foreach ($key in $envBefore.Keys) { [Environment]::SetEnvironmentVariable($key, $envBefore[$key]) }
    $proc.PriorityClass = $prior
    Pop-Location
}
