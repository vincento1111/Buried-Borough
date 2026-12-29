param(
    [ValidateSet('Surfaces','Models','Import','Board','Flight','JumpBoard','All')][string]$Pass='All',
    [string]$Python='D:\BoroughTools\blend\Scripts\python.exe',
    [string]$EngineRoot='D:\Epic Games\UE_5.7'
)
$ErrorActionPreference='Stop'
$tools=Split-Path $PSScriptRoot -Parent
if ($env:BOROUGH_LIMITED -ne '1') {
    & (Join-Path $tools 'RunLimited.ps1') -File $PSCommandPath -Parameters $PSBoundParameters
    return
}
$project=Join-Path (Split-Path $tools -Parent) 'Borough\Borough.uproject'
if ($Pass -in 'All','Surfaces') {
    & $Python -u (Join-Path $PSScriptRoot 'Patina.py')
    if ($LASTEXITCODE) {throw 'Surface generation failed'}
}
if ($Pass -in 'All','Flight') {
    & $Python -u (Join-Path $PSScriptRoot 'Flight.py')
    if ($LASTEXITCODE) {throw 'Jump export failed'}
}
if ($Pass -in 'All','Models') {
    & $Python -u (Join-Path $PSScriptRoot 'Tailor.py')
    if ($LASTEXITCODE) {throw 'Costume export failed'}
}
if ($Pass -eq 'Board') {
    & $Python -u (Join-Path $PSScriptRoot 'Board.py')
    if ($LASTEXITCODE) {throw 'Costume proof failed'}
}
if ($Pass -eq 'JumpBoard') {
    & $Python -u (Join-Path $PSScriptRoot 'Board.py') --jump
    if ($LASTEXITCODE) {throw 'Jump proof failed'}
}
if ($Pass -in 'All','Import') {
    if (Test-Path 'D:\BoroughTools') { [Environment]::SetEnvironmentVariable('UE-LocalDataCachePath','D:\BoroughTools\DerivedDataCache','Process') }
    $script=Join-Path $PSScriptRoot 'ImportFalcon.py'
    $legacy='-ini:Engine:[ConsoleVariables]:Interchange.FeatureFlags.Import.FBX=False,[ConsoleVariables]:Interchange.FeatureFlags.Import.Texture=False,'
    $opts=@(('"'+$project+'"'),'-run=pythonscript',('-script="'+$script+'"'),'-nullrhi','-unattended','-nosound','-nosplash','-NoP4','-NoLiveCoding','-NoAssetRegistryCache',($legacy+$env:BOROUGH_SHADER_BUDGET.Substring(12)),'-log=FalconImport.log')
    $p=Start-Process -FilePath "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -WindowStyle Hidden -ArgumentList $opts -Wait -PassThru
    $log=Join-Path (Split-Path $project) 'Saved\Logs\FalconImport.log'
    if ($p.ExitCode -ne 0 -or !(Select-String -Path $log -Pattern 'Falcon import PASS' -Quiet)) {throw "Import failed. See $log"}
    Write-Output 'Falcon import passed'
}
