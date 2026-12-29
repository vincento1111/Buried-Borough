param(
    [string]$EngineRoot = 'D:\Epic Games\UE_5.7',
    [string]$Stage = 'E:\BoroughDemo\Wardrobe'
)
$ErrorActionPreference = 'Stop'
if ($env:BOROUGH_LIMITED -ne '1') {
    & (Join-Path $PSScriptRoot 'RunLimited.ps1') -File $PSCommandPath -Parameters $PSBoundParameters
    return
}
$root = Split-Path $PSScriptRoot -Parent
$project = Join-Path $root 'Borough\Borough.uproject'
$executable = Join-Path $stage 'Windows\Borough\Binaries\Win64\Borough.exe'
if (Get-Process Borough -ErrorAction SilentlyContinue | Where-Object Path -EQ $executable) {
    throw 'Close the running demo before updating it.'
}
if (Test-Path 'D:\BoroughTools') {
    ${env:UE-LocalDataCachePath} = 'D:\BoroughTools\DerivedDataCache'
}
& (Join-Path $PSScriptRoot 'Verify.ps1') -EngineRoot $EngineRoot -BuildOnly

# Always regenerate IoStore containers. Stage away from the playable build to preserve
# its settings and screenshots, then publish the finished files together.
$buildStage = Join-Path $stage 'BuildStage'
# As in Verify.ps1, avoid trying to rename a transient discovery file under OneDrive.
& "$EngineRoot\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=$project" -noP4 -utf8output -unattended -platform=Win64 -clientconfig=Development -build -cook "-AdditionalCookerOptions=-NoAssetRegistryCache $env:BOROUGH_SHADER_BUDGET" -map=/Engine/Maps/Entry -stage -pak -iostore -nodebuginfo "-stagingdirectory=$buildStage" -NoCompileEditor -ubtargs="-NoUBA -MaxParallelActions=1"
if ($LASTEXITCODE -or !(Test-Path "$buildStage\Windows\Borough\Binaries\Win64\Borough.exe") -or
    !(Test-Path "$buildStage\Windows\Borough\Content\Paks\Borough-Windows.utoc")) { throw 'Demo packaging failed' }
if (Get-Process Borough -ErrorAction SilentlyContinue | Where-Object Path -EQ $executable) {
    throw 'The demo started during packaging. Close it before publishing the build.'
}
$live = Join-Path $stage 'Windows'
New-Item -ItemType Directory -Path $live -Force | Out-Null
Copy-Item -Path "$buildStage\Windows\*" -Destination $live -Recurse -Force
Write-Output "Built $executable"
