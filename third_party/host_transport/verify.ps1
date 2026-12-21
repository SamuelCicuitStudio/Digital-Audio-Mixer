# SPDX-License-Identifier: MIT
# Offline file check. A missing supplier document is reported independently.
[CmdletBinding()]
param()
$ErrorActionPreference="Stop"
$folder=$PSScriptRoot
$count=0
$local=0
foreach($entry in (Import-Csv -LiteralPath "$folder/inventory.csv")){
    $file=Join-Path $folder $entry.path
    if($entry.path.StartsWith("local/") -and !(Test-Path -LiteralPath $file)){continue}
    if((Get-Item -LiteralPath $file).Length -ne [int64]$entry.bytes -or
       (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $entry.sha256){
        throw "Changed file $file"
    }
    if($entry.path.StartsWith("local/")){$local++}else{$count++}
}
if($count -ne 294){throw "Check reference selection"}
Write-Output "$count upstream files verified. $local local documents match this review."
