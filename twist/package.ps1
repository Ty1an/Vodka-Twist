# Stage only the runtime overlay. Run after the locked release build.
param([Parameter(Mandatory)][string]$ReleaseDir)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$release = (Resolve-Path -LiteralPath $ReleaseDir).Path
$out = 'dist/twist'
$shaders = "$out/shader-replace"
$src = 'dist/twist-hlsl'
if ((Test-Path $out) -or (Test-Path $src)) { throw 'Move the old staging folders out of dist first.' }
New-Item -ItemType Directory -Path $shaders, "$shaders/nvidia-od", $src, "$out/Twist-Licenses" | Out-Null

# Match the upstream release exclusions and omit compiler bookkeeping.
$retired = Get-Content crates/larp-gpu/src/retired_shaders.rs | ForEach-Object {
    if ($_ -match '^\s*"([a-f0-9]{16}\.\w+)"') { $Matches[1] }
}
$files = Get-ChildItem "$release/shader-replace" -File | Where-Object {
    $_.Name -cmatch '^[a-f0-9]{16}\.(compute|vertex|pixel|mesh)\.(dxil|views|interface|cbvs|srvs|tsrvs|tuavs)$' -and $_.BaseName -notin $retired
}
if ($files.Count -ne 181) { throw "Expected 181 active shader files, got $($files.Count)" }
$files | Copy-Item -Destination $shaders
Copy-Item "$release/shader-replace/nvidia-od/191ecaed66eea3b1.compute.dxil" "$shaders/nvidia-od"

foreach ($patch in Get-ChildItem shaders/experiments/rtx3080-*.patch) {
    foreach ($line in Get-Content $patch.FullName) {
        if ($line -match '^\+\+\+ b/(shaders/replace/[a-f0-9]{16}\.compute\.hlsl)$') {
            Copy-Item -LiteralPath $Matches[1] $src
        }
    }
    git apply --ignore-space-change -p3 --directory=$src $patch.FullName
    if ($LASTEXITCODE) { throw "Cannot apply $patch" }
}
$changed = @(Get-ChildItem "$src/*.hlsl")
if ($changed.Count -ne 8) { throw 'Expected eight Twist compute shaders' }
foreach ($file in $changed) {
    $dest = "$shaders/$($file.BaseName).dxil"
    if (!(Test-Path $dest)) { throw "Missing base shader $dest" }
    & $env:DXC -nologo -T cs_6_6 -E main -HV 2021 -O3 -Qstrip_reflect $file.FullName -Fo $dest
    if ($LASTEXITCODE) { throw "Cannot compile $file" }
}
Copy-Item "$release/vodka.exe", 'twist/Start-Twist.cmd', 'twist/INSTALL-TWIST.txt' $out
Copy-Item LICENSE "$out/Twist-Licenses/LICENSE.txt"
Copy-Item crates/larp-gpu/d3d12ma/LICENSE.txt "$out/Twist-Licenses/D3D12MA-LICENSE.txt"
Copy-Item crates/larp-gpu/d3d12ma/NOTICES.txt "$out/Twist-Licenses/D3D12MA-NOTICES.txt"
Copy-Item crates/larp-ultrawide/CREDITS.txt "$out/Twist-Licenses/VI-Ultrawide-CREDITS.txt"
Compress-Archive -Path "$out/*" -DestinationPath dist/Vodka-Twist-Q25-win64.zip
