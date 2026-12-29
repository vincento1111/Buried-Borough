# Publish one packaged, checked build to the two playtest entry points.
param([string]$Stage='E:\BoroughDemo\Ink')
$ErrorActionPreference='Stop'
if ($env:BOROUGH_LIMITED -ne '1') {
    & (Join-Path $PSScriptRoot 'RunLimited.ps1') -File $PSCommandPath -Parameters $PSBoundParameters
    return
}
$source=Join-Path $Stage 'BuildStage\Windows'
$checked=Join-Path $Stage 'Windows\Borough\Saved\Logs'
$container=Get-Item (Join-Path $source 'Borough\Content\Paks\Borough-Windows.utoc')
if (Test-Path (Join-Path $source 'Borough\Saved')) {throw 'Expected clean stage without local saves'}
foreach ($pair in @(@('CombatCheck144.log','Borough smoke PASS'),@('FirstTollTest144.log','Toll encounter PASS'),@('Gaits144.log','Gait test PASS'))) {
    $log=Get-Item (Join-Path $checked $pair[0])
    if ($log.LastWriteTime -lt $container.LastWriteTime -or !(Select-String -Path $log.FullName -Pattern $pair[1] -SimpleMatch -Quiet)) {
        throw "Missing passing check $log"
    }
}
foreach ($name in 'FirstToll','Wardrobe') {
    $live="E:\BoroughDemo\$name\Windows"
    if (Get-Process Borough -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$live\*" }) {
        Write-Output "Running instance left intact at $live"
        continue
    }
    if (!(Test-Path (Join-Path $live 'Borough.exe'))) { throw "Missing previous demo at $live" }
    Copy-Item -Path "$source\*" -Destination $live -Recurse -Force
    foreach ($path in 'Borough.exe','Borough\Binaries\Win64\Borough.exe','Borough\Content\Paks\Borough-Windows.utoc','Borough\Content\Paks\Borough-Windows.ucas','Borough\Content\Paks\Borough-Windows.pak') {
        $src=Get-Item (Join-Path $source $path)
        $dst=Get-Item (Join-Path $live $path)
        if ($src.Length -ne $dst.Length -or $src.LastWriteTimeUtc -ne $dst.LastWriteTimeUtc) {throw "Mismatch $path"}
    }
    Write-Output "Published $live"
}
