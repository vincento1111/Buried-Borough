param(
  [ValidateSet('Model','Hound','Hero','Import','Paint','All','Refit')][string]$Pass='All',
  [string]$EngineRoot='D:\Epic Games\UE_5.7'
)
$ErrorActionPreference='Stop'
$tools=Split-Path $PSScriptRoot -Parent
if ($env:BOROUGH_LIMITED -ne '1') {
  & (Join-Path $tools 'RunLimited.ps1') -File $PSCommandPath -Parameters $PSBoundParameters
  return
}
$project=Join-Path (Split-Path $tools -Parent) 'Borough\Borough.uproject'
$env:OPENBLAS_NUM_THREADS='1'
if ($Pass -notin 'Import','Paint') {
  $piece=if ($Pass -eq 'Refit') {'Hero'} else {$Pass}
  & 'D:\BoroughTools\blend\Scripts\python.exe' -u (Join-Path $PSScriptRoot 'Toll.py') $piece
  if ($LASTEXITCODE) {throw 'Toll geometry export failed'}
}
if ($Pass -in 'All','Import','Paint','Refit') {
  $env:TOLL_HERO_ONLY=if ($Pass -eq 'Refit') {'1'} else {'0'}
  $env:TOLL_MATERIALS_ONLY=if($Pass -eq 'Paint'){'1'}else{'0'}
  if (Test-Path 'D:\BoroughTools') { [Environment]::SetEnvironmentVariable('UE-LocalDataCachePath','D:\BoroughTools\DerivedDataCache','Process') }
  $script=Join-Path $PSScriptRoot 'ImportToll.py'
  $legacy='-ini:Engine:[ConsoleVariables]:Interchange.FeatureFlags.Import.FBX=False,[ConsoleVariables]:Interchange.FeatureFlags.Import.Texture=False,'
  $opts=@(('"'+$project+'"'),'-run=pythonscript',('-script="'+$script+'"'),'-nullrhi','-unattended','-nosound','-nosplash','-NoP4','-NoLiveCoding','-NoAssetRegistryCache',($legacy+$env:BOROUGH_SHADER_BUDGET.Substring(12)),'-log=FirstTollImport.log')
  $p=Start-Process -FilePath "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -WindowStyle Hidden -ArgumentList $opts -Wait -PassThru
  $log=Join-Path (Split-Path $project) 'Saved\Logs\FirstTollImport.log'
  if ($p.ExitCode -ne 0 -or !(Select-String -Path $log -Pattern 'Toll import PASS' -Quiet)) {throw "Import failed. See $log"}
  Write-Output 'Toll import passed'
}
