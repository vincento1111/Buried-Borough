param(
    [ValidateSet('Surface','Source','Model','Board','Portrait','Import','Fit','All')][string]$Pass='All',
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
$folder=Join-Path $PSScriptRoot 'Form'
$source=Join-Path $folder 'MakeHuman'
$env:OPENBLAS_NUM_THREADS='1'
if ($Pass -in 'All','Source') {
    New-Item -ItemType Directory -Force -Path $source | Out-Null
    $base='https://raw.githubusercontent.com/makehumancommunity/makehuman/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data'
    foreach ($asset in @('3dobjs/base.obj','rigs/default.mhskel','rigs/default_weights.mhw',
        'eyes/low-poly/low-poly.mhclo',
        'targets/macrodetails/caucasian-male-young.target','targets/macrodetails/african-male-young.target',
        'targets/macrodetails/universal-male-young-maxmuscle-averageweight.target')) {
        $path=Join-Path $source (Split-Path $asset -Leaf)
        if (!(Test-Path $path)) {
            Invoke-WebRequest -Uri "$base/$asset" -OutFile "$path.partial" -TimeoutSec 45
            Move-Item -LiteralPath "$path.partial" -Destination $path
        }
    }
}
$needSurface=!(Test-Path (Join-Path $source 'Aksel_Skin_NRM.png')) -or !(Test-Path (Join-Path $source 'young_lightskinned_male_diffuse_Bronze.png'))
if ($Pass -eq 'Surface' -or ($Pass -eq 'All' -and $needSurface)) {
    New-Item -ItemType Directory -Force -Path $source | Out-Null
    $zip=Join-Path $env:TEMP 'Borough-Skins02-cc0.zip'
    if (!(Test-Path $zip)) {
        Invoke-WebRequest 'https://files.makehumancommunity.org/asset_packs/skins02/skins02_cc0.zip' -OutFile "$zip.partial" -TimeoutSec 120
        Move-Item -LiteralPath "$zip.partial" -Destination $zip
    }
    $pack=[IO.Compression.ZipFile]::OpenRead($zip)
    try {
        foreach ($path in @('mindfront_aksel_skin/Aksel_Skin_NRM.png',
            'toigo_light_skin_male_bronze/young_lightskinned_male_diffuse_Bronze.png')) {
            $entry=$pack.GetEntry("skins/$path")
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,(Join-Path $source $entry.Name),$true)
        }
    }
    finally { $pack.Dispose() }
}
if ($Pass -in 'Model','Fit','Board','Portrait','All') {
    $file=if ($Pass -in 'Board','Portrait') {'StudyBoard.py'} else {'Figure.py'}
    & $Python -u (Join-Path $PSScriptRoot $file) $Pass
    if ($LASTEXITCODE) {throw 'Figure export failed'}
}
if ($Pass -in 'All','Import') {
    if (Test-Path 'D:\BoroughTools') { [Environment]::SetEnvironmentVariable('UE-LocalDataCachePath','D:\BoroughTools\DerivedDataCache','Process') }
    $script=Join-Path $PSScriptRoot 'ImportStudy.py'
    $legacy='-ini:Engine:[ConsoleVariables]:Interchange.FeatureFlags.Import.FBX=False,[ConsoleVariables]:Interchange.FeatureFlags.Import.Texture=False,'
    $opts=@(('"'+$project+'"'),'-run=pythonscript',('-script="'+$script+'"'),'-nullrhi','-unattended','-nosound','-nosplash','-NoP4','-NoLiveCoding','-NoAssetRegistryCache',($legacy+$env:BOROUGH_SHADER_BUDGET.Substring(12)),'-log=FormImport.log')
    $p=Start-Process -FilePath "$EngineRoot\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" -WindowStyle Hidden -ArgumentList $opts -Wait -PassThru
    $log=Join-Path (Split-Path $project) 'Saved\Logs\FormImport.log'
    if ($p.ExitCode -ne 0 -or !(Select-String -Path $log -Pattern 'Form import PASS' -Quiet)) {throw "Import failed. See $log"}
    Write-Output 'Form import passed'
}
