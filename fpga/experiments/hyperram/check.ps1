# SPDX-License-Identifier: MIT
# Run sequentially from Windows with Vivado simulation tools. No board or programmer.
param([string]$Bin = "D:/AMD/2025.2/Vivado/bin")
$ErrorActionPreference = "Stop"
$work = Join-Path $PSScriptRoot "../../build/hyperram-$([guid]::NewGuid().ToString('N'))"
$run = New-Item -ItemType Directory -Path $work
Push-Location -LiteralPath $run.FullName
try {
    & "$Bin/xvlog.bat" "$PSScriptRoot/betty_hyperram.v" "$PSScriptRoot/tb_burst.v" "$PSScriptRoot/tb_hyperram.v"
    if ($LASTEXITCODE) { throw "Verilog compile failed" }
    foreach ($top in @("tb_burst", "tb_hyperram", "tb_variable")) {
        & "$Bin/xelab.bat" -mt off $top -s $top
        if ($LASTEXITCODE) { throw "Elaboration failed for $top" }
        $file = Join-Path $run.FullName "$top.sim.log"
        & "$Bin/xsim.bat" $top -runall | Tee-Object -FilePath $file
        if ($LASTEXITCODE -or !(Select-String -Path $file -Quiet -Pattern "^PASS") -or
            (Select-String -Path $file -Quiet -Pattern "^FAIL")) { throw "Simulation failed for $top" }
        if ($top -eq "tb_burst") {
            foreach ($line in @("bytes=2 write=28 read=35 max_cs=26",
                                 "bytes=64 write=59 read=66 max_cs=57",
                                 "bytes=128 write=91 read=98 max_cs=89")) {
                if (!(Select-String -Path $file -Quiet -SimpleMatch "SERVICE $line")) {
                    throw "Update the memory service model before using this result"
                }
            }
        }
    }
    Write-Output "Verified logs in $($run.FullName)"
} finally {
    Pop-Location
}
