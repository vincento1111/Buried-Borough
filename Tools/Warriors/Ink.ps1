param(
    [ValidateSet('Moves','Import','Paint','All')][string]$Pass='All',
    [string]$EngineRoot='D:\Epic Games\UE_5.7'
)
$ErrorActionPreference='Stop'
$tools=Split-Path $PSScriptRoot -Parent
if ($env:BOROUGH_LIMITED -ne '1') {
    & (Join-Path $tools 'RunLimited.ps1') -File $PSCommandPath -Parameters $PSBoundParameters
    return
}
$project=Join-Path (Split-Path $tools -Parent) 'Borough\Borough.uproject'
if ($Pass -in 'Moves','All') {
    & 'D:\BoroughTools\blend\Scripts\python.exe' -u (Join-Path $PSScriptRoot 'Footwork.py')
    if ($LASTEXITCODE) {throw 'Could not generate the movement clips'}
}
if ($Pass -eq 'Moves') {return}
$env:BOROUGH_LOAD_MOVEMENT=if($Pass -eq 'Paint'){'0'}else{'1'}
$env:TOLL_MATERIALS_ONLY='1'
if (Test-Path 'D:\BoroughTools') { [Environment]::SetEnvironmentVariable('UE-LocalDataCachePath','D:\BoroughTools\DerivedDataCache','Process') }
$script=Join-Path $PSScriptRoot 'ImportInk.py'
$legacy='-ini:Engine:[ConsoleVariables]:Interchange.FeatureFlags.Import.FBX=False,[ConsoleVariables]:Interchange.FeatureFlags.Import.Texture=False,'
$opts=@(('"'+$project+'"'),'-run=pythonscript',('-script="'+$script+'"'),'-nullrhi','-unattended','-nosound','-nosplash','-NoP4','-NoLiveCoding','-NoAssetRegistryCache',($legacy+$env:BOROUGH_SHADER_BUDGET.Substring(12)),'-log=InkImport.log')
$p=Start-Process -FilePath "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -WindowStyle Hidden -ArgumentList $opts -Wait -PassThru
$log=Join-Path (Split-Path $project) 'Saved\Logs\InkImport.log'
if ($p.ExitCode -ne 0 -or !(Select-String -Path $log -Pattern 'Ink import PASS' -Quiet)) {throw "Ink import failed. See $log"}
Write-Output 'Ink import passed'
