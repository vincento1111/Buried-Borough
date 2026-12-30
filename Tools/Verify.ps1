param(
    [string]$EngineRoot = 'D:\Epic Games\UE_5.7',
    [switch]$Render,
    [switch]$WardrobePreview,
    [switch]$TollPreview,
    [switch]$TollTest,
    [switch]$GaitTest,
    [switch]$BuildOnly,
    [switch]$ImportSwordAudio,
    [int[]]$Rates = @(144)
)
$ErrorActionPreference = 'Stop'
if ($env:BOROUGH_LIMITED -ne '1') {
    & (Join-Path $PSScriptRoot 'RunLimited.ps1') -File $PSCommandPath -Parameters $PSBoundParameters
    return
}
$root = Split-Path $PSScriptRoot -Parent
$project = Join-Path $root 'Borough\Borough.uproject'
$editor = Join-Path $EngineRoot 'Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$build = Join-Path $EngineRoot 'Engine\Build\BatchFiles\Build.bat'
$check = Join-Path $PSScriptRoot 'CheckEditor.py'
if (Test-Path 'D:\BoroughTools') {
    ${env:UE-LocalDataCachePath} = 'D:\BoroughTools\DerivedDataCache'
}

function Invoke-BoroughCheck([string]$Name, [string[]]$Flags, [string]$Expected) {
    $log = Join-Path $root "Borough\Saved\Logs\Borough$Name.log"
    $audio = if ($Name -in 'API','SwordAudio') { @('-AllowCommandletAudio', '-DeterministicAudio', '-audiomixer') } else { @('-nosound') }
    # Avoid renaming a cached discovery file while the synced workspace has it open.
    $options = @(('"' + $project + '"'),'-NoAssetRegistryCache') + $Flags + $audio + @(
        '-unattended', '-nosplash', '-NoP4', '-NoLiveCoding', $env:BOROUGH_SHADER_BUDGET, "-log=Borough$Name.log"
    )
    $started = Get-Date
    $process = Start-Process -FilePath $editor -WindowStyle Hidden -ArgumentList $options -Wait -PassThru
    if ($process.ExitCode -ne 0 -or !(Test-Path $log) -or (Get-Item $log).LastWriteTime -lt $started) {
        throw "Unreal $Name failed. Check $log"
    }
    if ($Expected -and !(Select-String -Path $log -Pattern $Expected -SimpleMatch -Quiet)) {
        throw "Missing $Expected in $log"
    }
    if ($Name -eq 'Preview') {
        foreach ($view in 'Market','Arrival0','Arrival1','Arrival2','Walk','Sprint','Dodge','Jump','Settings',
                           'Look0','Look1','Look2','Look3','Look4','Look5','Look6','Bound','AirSlash','Focus','Company') {
            $captures = Get-ChildItem (Join-Path $root 'Borough\Saved\Screenshots') -Recurse -Filter "$view.png"
            if (!($captures | Where-Object { $_.LastWriteTime -ge $started -and $_.Length -gt 0 })) {
                throw "Missing preview $view"
            }
        }
    }
    if ($Name -eq 'Wardrobe') {
        foreach ($view in 'Wardrobe','Portrait','Lean','Powerful','HunterFit','Antlers','Dressed') {
            $captures = Get-ChildItem (Join-Path $root 'Borough\Saved\Screenshots') -Recurse -Filter "$view.png"
            if (!($captures | Where-Object { $_.LastWriteTime -ge $started -and $_.Length -gt 0 })) {
                throw "Missing wardrobe preview $view"
            }
        }
    }
    Write-Output "Unreal $Name passed"
}

if (!$BuildOnly) {
    & (Join-Path $root 'Tests\Run.cmd')
    if ($LASTEXITCODE) { throw 'Combat test failure' }
}
& $build BoroughEditor Win64 Development $project -WaitMutex -NoHotReloadFromIDE -NoUBA -MaxParallelActions=1
if ($LASTEXITCODE) { throw 'Unreal build failed' }
if ($BuildOnly) { return }
if ($ImportSwordAudio) {
    $import = Join-Path $root 'Tools\Foley\ImportIron.py'
    Invoke-BoroughCheck 'SwordAudio' @('-nullrhi', '-run=pythonscript', ('-script="' + $import + '"'), '-BoroughSwordOnly') 'Borough Iron sound import PASS 7'
}
if ($GaitTest) {
    foreach($hz in $Rates) {
        Invoke-BoroughCheck "Gaits$hz" @('-game','-GaitTest','-nullrhi','-UseFixedTimeStep',"-fps=$hz") 'Gait test PASS'
    }
    return
}
if ($TollPreview -or $TollTest) {
    if ($TollTest) {
        foreach ($hz in $Rates) {
            Invoke-BoroughCheck "Toll$hz" @('-game','-FirstToll','-TollTest','-nullrhi','-UseFixedTimeStep',"-fps=$hz") 'Toll encounter PASS'
        }
    }
    if ($TollPreview -and !(Get-Process Hearthstone,Borough -ErrorAction SilentlyContinue)) {
        $from=Get-Date
        Invoke-BoroughCheck 'TollView' @('-game','-FirstToll','-TollPreview','-d3d11','-windowed','-RenderOffscreen','-ResX=1600','-ResY=900','-ForceRes','-UseFixedTimeStep','-fps=40') ''
        foreach ($name in 'FirstToll','Duelist','Rush','Crouch','Pounce','Riposte','Sparks') {
            $shot=Get-Item (Join-Path $root "Borough\Saved\Screenshots\WindowsEditor\$name.png")
            if ($shot.LastWriteTime -lt $from) {throw "Missing preview $name"}
        }
        (Select-String (Join-Path $root 'Borough\Saved\Logs\BoroughTollView.log') -Pattern 'Toll (Hound|opening|approach|bite|slash|encounter)').Line
    } elseif ($TollPreview) { Write-Output 'Skipping 3D preview while a game is running.' }
    return
}
if ($WardrobePreview) {
    if (Get-Process Hearthstone,Borough -ErrorAction SilentlyContinue) {
        Write-Output 'Skipping wardrobe preview while a game is running.'
        return
    }
    Invoke-BoroughCheck 'Wardrobe' @('-game','-d3d11','-RenderOffscreen','-windowed','-ResX=1600','-ResY=900','-ForceRes','-WardrobePreview','-UseFixedTimeStep','-fps=30') ''
    return
}
Invoke-BoroughCheck 'API' @('-nullrhi', '-run=pythonscript', ('-script="' + $check + '"')) 'Borough editor API PASS'
foreach ($hz in $Rates) {
    $name = if ($Rates.Count -gt 1) { "Smoke$hz" } else { 'Smoke' }
    Invoke-BoroughCheck $name @('-nullrhi', '-game', '-BoroughSmoke', '-UseFixedTimeStep', "-fps=$hz") 'Borough smoke PASS'
    (Select-String -Path (Join-Path $root "Borough\Saved\Logs\Borough$name.log") -SimpleMatch 'Borough opening cut reach').Line
}
if ($Render) {
    if (Get-Process Hearthstone -ErrorAction SilentlyContinue) {
        Write-Output 'Hearthstone is running. Skipping graphics preview.'
        return
    }
    Invoke-BoroughCheck 'Preview' @('-game', '-RenderOffscreen', '-windowed', '-ResX=1280', '-ResY=800', '-BoroughPreview', '-UseFixedTimeStep', '-fps=60') 'Borough pause PASS'
}
