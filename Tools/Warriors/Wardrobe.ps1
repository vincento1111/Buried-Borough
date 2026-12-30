param(
    [ValidateSet('Model','Hair','Import','All','Faces','Fits','Sample','Props','Study','Garments','Hunter','Materials','Grips','Duelist','Finish','Bodies','Portraits','RefitDuelist','RefitWayfarer','RefitHunter',
        'Sweep','Visage','HeadImport','HeadFinish','HeadSource','HeadDraft','HeadProof','HeadCompare','HairAtlas','RefitHair','HairImport','HairProof','HairCompare','HairCuts','HairDraft','HairCutsDraft',
        'Guilder','TailoringImport')][string]$Pass='All',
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
if ($Pass -in 'All','Model','Props','HairAtlas','RefitHair') {
    & $Python -u (Join-Path $PSScriptRoot 'HairAtlas.py')
    if ($LASTEXITCODE) {throw 'Hair texture bake failed'}
    if ($Pass -eq 'HairAtlas') {return}
}
if ($Pass -in 'All','Finish','Guilder') {
    & $Python -u (Join-Path $PSScriptRoot 'Guilder.py')
    if ($LASTEXITCODE) {throw 'Road Duelist material bake failed'}
    if ($Pass -eq 'Guilder') {return}
}
if ($Pass -in 'All','Model','Visage','Finish','HeadFinish') {
    & $Python -u (Join-Path $PSScriptRoot 'Wardrobe.py') Visage
    if ($LASTEXITCODE) {throw 'Visage texture bake failed'}
    if ($Pass -eq 'Visage') {return}
}
if ($Pass -notin 'Import','Materials','Finish','HairImport','HeadImport','HeadFinish','TailoringImport') {
    $file=if ($Pass -in 'Fits','Faces','Portraits') {'WardrobeBoard.py'} elseif ($Pass -eq 'Grips') {'GripBoard.py'} else {'Wardrobe.py'}
    if ($Pass -in 'HairProof','HairCompare','HairCuts','HairDraft','HairCutsDraft','HeadDraft','HeadProof','HeadCompare') {$file='HairProof.py'}
    if ($Pass -eq 'HeadSource') {$file='HeadSource.py'}
    $piece=$Pass -replace '^Refit',''
    & $Python -u (Join-Path $PSScriptRoot $file) $piece
    if ($LASTEXITCODE) {throw 'Wardrobe export failed'}
}
if ($Pass -in 'All','Import','Materials','HairImport','HeadImport','HeadFinish','TailoringImport' -or $Pass.StartsWith('Refit')) {
    $env:BOROUGH_REFIT=if ($Pass -eq 'TailoringImport') {'Tailoring'} elseif ($Pass -eq 'HairImport') {'Hair'} elseif ($Pass -in 'HeadImport','HeadFinish') {'Head'} elseif ($Pass.StartsWith('Refit')) {$piece} else {''}
    $env:BOROUGH_MATERIALS_ONLY=if ($Pass -in 'Materials','HeadFinish') {'1'} else {'0'}
    if (Test-Path 'D:\BoroughTools') { [Environment]::SetEnvironmentVariable('UE-LocalDataCachePath','D:\BoroughTools\DerivedDataCache','Process') }
    $script=Join-Path $PSScriptRoot 'ImportWardrobe.py'
    $legacy='-ini:Engine:[ConsoleVariables]:Interchange.FeatureFlags.Import.FBX=False,[ConsoleVariables]:Interchange.FeatureFlags.Import.Texture=False,'
    $opts=@(('"'+$project+'"'),'-run=pythonscript',('-script="'+$script+'"'),'-nullrhi','-unattended','-nosound','-nosplash','-NoP4','-NoLiveCoding','-NoAssetRegistryCache',($legacy+$env:BOROUGH_SHADER_BUDGET.Substring(12)),'-log=WardrobeImport.log')
    $p=Start-Process -FilePath "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -WindowStyle Hidden -ArgumentList $opts -Wait -PassThru
    $log=Join-Path (Split-Path $project) 'Saved\Logs\WardrobeImport.log'
    if ($p.ExitCode -ne 0 -or !(Select-String -Path $log -Pattern 'Wardrobe import PASS' -Quiet)) {throw "Import failed. See $log"}
    Write-Output 'Wardrobe import passed'
}
