param(
    [ValidateSet('Model','Hair','Import','All','Faces','Fits','Sample','Props','Study','Garments','Hunter','Materials','Grips')][string]$Pass='All',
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
$env:OPENBLAS_NUM_THREADS='1'
if ($Pass -notin 'Import','Materials') {
    $file=if ($Pass -in 'Fits','Faces') {'WardrobeBoard.py'} elseif ($Pass -eq 'Grips') {'GripBoard.py'} else {'Wardrobe.py'}
    & $Python -u (Join-Path $PSScriptRoot $file) $Pass
    if ($LASTEXITCODE) {throw 'Wardrobe export failed'}
}
if ($Pass -in 'All','Import','Materials') {
    $env:BOROUGH_MATERIALS_ONLY=if ($Pass -eq 'Materials') {'1'} else {'0'}
    if (Test-Path 'D:\BoroughTools') { [Environment]::SetEnvironmentVariable('UE-LocalDataCachePath','D:\BoroughTools\DerivedDataCache','Process') }
    $script=Join-Path $PSScriptRoot 'ImportWardrobe.py'
    $legacy='-ini:Engine:[ConsoleVariables]:Interchange.FeatureFlags.Import.FBX=False,[ConsoleVariables]:Interchange.FeatureFlags.Import.Texture=False,'
    $opts=@(('"'+$project+'"'),'-run=pythonscript',('-script="'+$script+'"'),'-nullrhi','-unattended','-nosound','-nosplash','-NoP4','-NoLiveCoding','-NoAssetRegistryCache',($legacy+$env:BOROUGH_SHADER_BUDGET.Substring(12)),'-log=WardrobeImport.log')
    $p=Start-Process -FilePath "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -WindowStyle Hidden -ArgumentList $opts -Wait -PassThru
    $log=Join-Path (Split-Path $project) 'Saved\Logs\WardrobeImport.log'
    if ($p.ExitCode -ne 0 -or !(Select-String -Path $log -Pattern 'Wardrobe import PASS' -Quiet)) {throw "Import failed. See $log"}
    Write-Output 'Wardrobe import passed'
}
