# SPDX-License-Identifier: MIT
# Fetch reviewed upstream files serially. Never invoke upstream code.
[CmdletBinding()]
param([switch]$Offline, [switch]$DocumentsOnly, [switch]$ProjectsOnly)
$ErrorActionPreference="Stop"
$ref=$PSScriptRoot
$trees=(New-Item -ItemType Directory -Force "$ref/local/trees").FullName
function Test-ReferenceBlob($File,$Record) {
    if (!(Test-Path -LiteralPath $File -PathType Leaf)) {return $false}
    if ((Get-Item -LiteralPath $File).Length -ne $Record.size) {return $false}
    $payload=[IO.File]::ReadAllBytes($File)
    $id=[Security.Cryptography.SHA1]::Create()
    try {
        $header=[Text.Encoding]::ASCII.GetBytes("blob $($payload.Length)`0")
        [void]$id.TransformBlock($header,0,$header.Length,$header,0)
        [void]$id.TransformFinalBlock($payload,0,$payload.Length)
        return ([BitConverter]::ToString($id.Hash).Replace("-","").ToLowerInvariant() -eq $Record.sha)
    } finally {$id.Dispose()}
}
if (!$DocumentsOnly) {
foreach($item in (Get-Content -Raw "$ref/projects.json"|ConvertFrom-Json)){
    $name=$item.name
    $repo=$item.repository
    $sha=$item.commit
    $index=Join-Path $trees "$sha.json"
    $folder=if($name -in 'openchips','openchips-v2','pd-test','antmicro','rethunder'){
        Join-Path (Split-Path -Parent $ref) ($repo.Split('/')[-1])
    } else {
        Join-Path $ref "sources/$name"
    }
    if (!(Test-Path -LiteralPath $index)) {
        if ($Offline){throw "Missing $index"}
        curl.exe -fsSL --retry 2 "https://api.github.com/repos/$repo/git/trees/${sha}?recursive=1" -o "$index.partial"
        if ($LASTEXITCODE){throw "Cannot read $repo tree"}
        Move-Item -LiteralPath "$index.partial" -Destination $index
    }
    $tree=Get-Content -Raw $index|ConvertFrom-Json
    if ($tree.truncated -or $tree.sha -ne $sha){throw "Check tree for $repo"}
    $count=0
    foreach($f in ($tree.tree|Where-Object {$_.type -eq "blob" -and $_.path -match $item.select}|Sort-Object size)){
        $sub=$f.path
        $dst=[IO.Path]::GetFullPath((Join-Path $folder $sub))
        if(!$dst.StartsWith($folder+[IO.Path]::DirectorySeparatorChar)){throw $dst}
        [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dst))
        if(!(Test-Path -LiteralPath $dst) -and !$Offline){
            $encoded=($sub.Split('/') | ForEach-Object { [Uri]::EscapeDataString($_) }) -join '/'
            $url="https://raw.githubusercontent.com/$repo/$sha/$encoded"
            curl.exe -fsSL --connect-timeout 15 --max-time 480 --retry 1 -o "$dst.partial" $url
            if($LASTEXITCODE -or !(Test-ReferenceBlob "$dst.partial" $f)){throw "Failed upstream blob $url"}
            Move-Item -LiteralPath "$dst.partial" -Destination $dst
        }
        if(!(Test-ReferenceBlob $dst $f)){throw "Modified or missing $dst"}
        $count++
    }
    if(!$count){throw "Empty selection for $name"}
    Write-Output "$name $count upstream files verified"
}
}
if ($Offline -or $ProjectsOnly){return}
$folder=(New-Item -ItemType Directory -Force "$ref/local/documents").FullName; $files=Get-Content -Raw "$ref/documents.json"|ConvertFrom-Json
$pagePattern=@{
    'Intel-JHL9440-ordering'='SRPNP'
    'Intel-Thunderbolt-Portal'='Thunderbolt.{0,25}Developer Portal'
    'TI-TPS25751-product'='Alternate mode'
    'ASMedia-ASM2464PDX'='100MHz Differential'
    'ASMedia-USB4-devices'='ASM2464PDX'
    'ADT-UT4G'='ASM2464PDX'
    'Intel-Certification'='logo or icon'
    'Espressif-SDIO'='sdio_slave_read_reg'
    'Intel-Thunderbolt'='Thunderbolt.{0,35}4'
    'Texas-TPS25751'='TPS25751 .*TI.com'
    'Texas-TPS65987DDK'='631605'
    'USB-PD'='USB Power Delivery'
    'Hirose-FH41-30'='FH41-30S'
    'Amphenol-J1'='12401610E4'
    'Satechi-Slim-Hub'='Thunderbolt 4 Slim Hub'
    'Linux-ALSA'='Writing an ALSA Driver'
    'Microsoft-USB-Audio'='USB Audio 2.0'
    'Microsoft-WDK'='Windows Driver Kit'
    'Microsoft-WDK-NuGet'='WDK using NuGet'
    'Microsoft-Audio-Samples'='Sample Audio Drivers'
    'Microsoft-Signing'='Driver Signing'
    'Microsoft-Wave-Format'='WAVEFORMATEXTENSIBLE'
    'Microsoft-WASAPI-Support'='IsFormatSupported'
    'Microsoft-Direct-Out'='DSSPEAKER_DIRECTOUT'
    'WebView2-local'='[Ll]ocal [Cc]ontent'
    'WebView2-Win32'='Win32'
    'WebView2-security'='[Ss]ecurity'
    'Microsoft-ACX'='ACX Audio Class Extensions'
    'Microsoft-DMA'='DMA remapping'
    'Apple-AudioDriverKit'='AudioDriverKit'
    'Apple-PCIDriverKit'='PCIDriverKit'
}
foreach($row in $files.psobject.Properties){
 $slug=$row.Name;$url=$row.Value;$isPage=$pagePattern.ContainsKey($slug) -or $url.EndsWith(".html")
 $ext=if($url.EndsWith(".json")){"json"}elseif($isPage){"html"}else{"pdf"}
 $pattern=if($pagePattern.ContainsKey($slug)){$pagePattern[$slug]}else{'Tunneling capabilities|Ordering and Spec Information|<title>Intel.{1,6} JHL9440 Thunderbolt'}
 $dst=Join-Path $folder "$slug.$ext";if(Test-Path -LiteralPath $dst){continue}
 $http=curl.exe --write-out '%{http_code}' -sL --connect-timeout 12 --max-time 460 -o "$dst.partial" $url
 if($LASTEXITCODE -or $http -eq '000'){
    try {
        $reply=Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 35 -ErrorAction Stop
        [IO.File]::WriteAllBytes("$dst.partial",$reply.RawContentStream.ToArray())
        $http=[string]$reply.StatusCode
    } catch { $http='000' }
 }
 if($http -ne '200'){if(Test-Path -LiteralPath "$dst.partial"){Remove-Item -LiteralPath "$dst.partial"};"$slug unavailable (HTTP $http)";continue}
 $data=[IO.File]::ReadAllBytes("$dst.partial");$txt=[Text.Encoding]::ASCII.GetString($data)
 if(($ext -eq "pdf" -and $txt.StartsWith('%PDF-') -and $txt.Contains('%%EOF')) -or ($isPage -and $txt.Length -gt 1500 -and $txt -match $pattern -and $txt -notmatch '<title>Access Denied' -and ($ext -ne 'json' -or $txt.StartsWith('{')))){
 Move-Item -LiteralPath "$dst.partial" -Destination $dst; "$slug $($data.Length)"
 }else{Remove-Item -LiteralPath "$dst.partial";"skipped $slug unexpected response"}
}
