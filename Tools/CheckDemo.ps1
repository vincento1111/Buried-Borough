# Run the packaged combat checks without drawing frames or opening an audio device.
param(
    [string]$Stage = 'E:\BoroughDemo\Ink',
    [int[]]$Rates = @(30,60,120,144,240),
    [switch]$FirstToll,
    [switch]$GaitTest,
    [switch]$GaitPreview,
    [switch]$HeadPreview,
    [switch]$PortraitFilm,
    [int]$SoftwareAdapter=-1,
    [switch]$TollPreview,
    [switch]$TollFilm
)
$ErrorActionPreference = 'Stop'
if ($env:BOROUGH_LIMITED -ne '1') {
    & (Join-Path $PSScriptRoot 'RunLimited.ps1') -File $PSCommandPath -Parameters $PSBoundParameters
    return
}
if (($FirstToll -or $TollPreview -or $TollFilm) -and !$PSBoundParameters.ContainsKey('Stage')) {
    $Stage='E:\BoroughDemo\FirstToll'
}
$folder = Join-Path $Stage 'Windows'
$exe = Join-Path $folder 'Borough\Binaries\Win64\Borough.exe'
if (Get-Process Borough -ErrorAction SilentlyContinue | Where-Object Path -EQ $exe) {
    throw 'The demo is currently running.'
}
# For stills, the Microsoft Basic Render Driver can render entirely inside
# the shared CPU job. Use only a verified DXGI adapter index on this PC.
function Test-PreviewAvailable {
    if (Get-Process Hearthstone -ErrorAction SilentlyContinue) {return $false}
    if ($SoftwareAdapter -ge 0 -and !$TollFilm) {return $true}
    return !(Get-Process Borough -ErrorAction SilentlyContinue)
}
function Get-StillOptions {
    if ($SoftwareAdapter -lt 0) {return @('-ResX=1920','-ResY=1080')}
    return @('-AllowSoftwareRendering','-NoTextureStreaming',"-graphicsadapter=$SoftwareAdapter",'-ResX=1280','-ResY=720','-SparseStills',
        '-ExecCmds="r.Shadow.MaxResolution 512,r.Shadow.MaxCSMResolution 512,r.SSR.Quality 1"')
}
function Confirm-StillAdapter([string]$Log) {
    if ($SoftwareAdapter -ge 0 -and !(Select-String -Path $Log -Pattern 'LogRHI:.*Name: Microsoft Basic Render Driver' -Quiet)) {
        throw "Software renderer unavailable. Check $Log"
    }
}
if ($PortraitFilm) {
    if (Get-Process Hearthstone,Borough -ErrorAction SilentlyContinue) {Write-Output 'Skipping film while a game is running.'; return}
    $saved=Join-Path $folder 'Borough\Saved'
    $log=Join-Path $saved 'Logs\PortraitFilm.log'
    $frames=Join-Path $saved 'Screenshots\Windows'
    $flags=@('-PortraitFilm','-GaitTest','-GaitPreview','-unattended','-nosound','-nosplash','-UseFixedTimeStep',
        '-fps=30','-log=PortraitFilm.log','-windowed','-d3d11','-RenderOffscreen','-ForceRes','-ResX=1280','-ResY=720','-NoTextureStreaming')
    $start=Get-Date
    $p=Start-Process -FilePath $exe -WorkingDirectory $folder -WindowStyle Hidden -ArgumentList $flags -Wait -PassThru
    if ($p.ExitCode -ne 0 -or (Get-Item $log).LastWriteTime -lt $start -or
        (Select-String -Path $log -Pattern 'Error: |Failed to compile Material|Missing cached shadermap' -Quiet)) {
        throw "Portrait capture failed. See $log"
    }
    for ($i=0;$i -lt 225;$i++) {
        $image=Get-Item (Join-Path $frames ('Portrait{0:D4}.png' -f $i))
        if ($image.LastWriteTime -lt $start) {throw "Stale portrait frame $i"}
    }
    $env:OPENBLAS_NUM_THREADS='1'
    & 'D:\BoroughTools\blend\Scripts\python.exe' -u (Join-Path $PSScriptRoot 'TollTake.py') -Portrait $frames
    if ($LASTEXITCODE) {throw 'Could not encode the portrait'}
    return
}
if ($HeadPreview) {
    if (!(Test-PreviewAvailable)) {Write-Output 'Skipping 3D preview while a game is running.'; return}
    $saved=Join-Path $folder 'Borough\Saved'
    $log=Join-Path $saved 'Logs\HeadPreview.log'
    $flags=@('-HeadPreview','-GaitTest','-GaitPreview','-unattended','-nosound','-nosplash','-UseFixedTimeStep',
        '-fps=30','-log=HeadPreview.log','-windowed','-d3d11','-RenderOffscreen','-ForceRes')+(Get-StillOptions)
    $start=Get-Date
    $p=Start-Process -FilePath $exe -WorkingDirectory $folder -WindowStyle Hidden -ArgumentList $flags -Wait -PassThru
    if ($p.ExitCode -ne 0 -or (Get-Item $log).LastWriteTime -lt $start -or
        (Select-String -Path $log -Pattern 'Error: |Failed to compile Material|Missing cached shadermap' -Quiet)) {
        throw "Head preview failed. See $log"
    }
    Confirm-StillAdapter $log
    foreach ($shot in 'HeadMarket','HeadProfile','HeadBack') {
        $image=Get-Item (Join-Path $saved "Screenshots\Windows\$shot.png")
        if ($image.LastWriteTime -lt $start) {throw "Capture failed $shot"}
        Write-Output $image.FullName
    }
    return
}
if ($GaitTest -or $GaitPreview) {
    $saved=Join-Path $folder 'Borough\Saved'
    if ($GaitPreview -and !(Test-PreviewAvailable)) {
        Write-Output 'Skipping 3D preview while a game is running.'
        return
    }
    if ($GaitPreview) { $Rates=@(30) }
    foreach($hz in $Rates) {
        $name=if ($GaitPreview) {"GaitPreview$hz.log"} else {"Gaits$hz.log"}
        $flags=@('-GaitTest','-unattended','-nosound','-nosplash','-UseFixedTimeStep',"-fps=$hz","-log=$name")
        if ($GaitPreview) {
            $flags+=@('-GaitPreview','-windowed','-d3d11','-RenderOffscreen','-ForceRes')+(Get-StillOptions)
        } else { $flags+='-nullrhi' }
        $log=Join-Path $saved "Logs\$name"
        $start=Get-Date
        $p=Start-Process -FilePath $exe -WorkingDirectory $folder -WindowStyle Hidden -ArgumentList $flags -Wait -PassThru
        if ($p.ExitCode -ne 0 -or (Get-Item $log).LastWriteTime -lt $start) {throw "Gait run failed. See $log"}
        (Select-String -Path $log -Pattern 'Gait ').Line
        if (!(Select-String -Path $log -Pattern 'Gait test PASS' -Quiet) -or
            (Select-String -Path $log -Pattern 'Error: |Failed to compile Material|Missing cached shadermap' -Quiet)) {
            throw "Gait check failed at $hz Hz. See $log"
        }
        if ($GaitPreview) {
            Confirm-StillAdapter $log
            foreach ($shot in 'MarketWalk','InkHints','Veil','Riser','Archer','BowDraw','SwordHand','Stroll',
                'DuelistBack','SwordRun','BareGrip','HammerGrip','AxeCarry','LooseHand') {
                if ((Get-Item (Join-Path $saved "Screenshots\Windows\$shot.png")).LastWriteTime -lt $start) {throw "Capture failed $shot"}
            }
        }
    }
    return
}
if ($FirstToll -or $TollPreview -or $TollFilm) {
    $saved=Join-Path $folder 'Borough\Saved'
    function Invoke-TollEncounter([int]$Rate,[string]$View) {
        $name="FirstToll$View$Rate.log"
        $flags=@('-FirstToll','-unattended','-nosound','-nosplash','-UseFixedTimeStep',"-fps=$Rate","-log=$name")
        if ($View -eq 'Test') {$flags+=@('-nullrhi','-TollTest')}
        else {
            if (!(Test-PreviewAvailable)) {
                Write-Output 'Skipping 3D preview while a game is running.'
                return
            }
            $flags+=@('-windowed','-d3d11','-TollPreview','-RenderOffscreen','-ForceRes')
            if ($View -eq 'Film') {$flags+=@('-TollFilm','-ResX=1280','-ResY=720')}
            else {$flags+=Get-StillOptions}
        }
        $log=Join-Path $saved "Logs\$name"
        $start=Get-Date
        # Exercise the entry point used by the desktop shortcut on one of the
        # headless runs. Keep other rates on the inner executable for diagnostics.
        $runner=if ($View -eq 'Test' -and $Rate -eq 144) {Join-Path $folder 'Borough.exe'} else {$exe}
        $p=Start-Process -FilePath $runner -WorkingDirectory $folder -WindowStyle Hidden -ArgumentList $flags -Wait -PassThru
        if ($p.ExitCode -ne 0 -or (Get-Item $log).LastWriteTime -lt $start) {throw "Toll $View failed. Check $log"}
        (Select-String -Path $log -Pattern 'Toll (Hound|opening|approach|bite|slash|encounter)').Line
        if (!(Select-String -Path $log -Pattern 'Toll encounter PASS' -Quiet) -or
            (Select-String -Path $log -Pattern 'Error: |Failed to compile Material|Missing cached shadermap' -Quiet)) {
            throw "Toll $View failed at $Rate Hz. See $log"
        }
        if ($View -eq 'View') {
            Confirm-StillAdapter $log
            foreach ($shot in 'FirstToll','Duelist','Rush','Crouch','Pounce','Riposte','Sparks') {
                if ((Get-Item (Join-Path $saved "Screenshots\Windows\$shot.png")).LastWriteTime -lt $start) {throw "Capture failed $shot"}
            }
        }
        if ($View -eq 'Film') {
            $frames=Join-Path $saved 'Screenshots\Windows'
            for($i=0;$i -lt 270;$i++) {
                $image=Join-Path $frames ('Toll{0:D4}.png' -f $i)
                if ((Get-Item $image).LastWriteTime -lt $start) {throw "Stale frame $i"}
            }
            $env:OPENBLAS_NUM_THREADS='1'
            & 'D:\BoroughTools\blend\Scripts\python.exe' -u (Join-Path $PSScriptRoot 'TollTake.py') $frames
            if ($LASTEXITCODE) {throw 'Could not encode the captured frames'}
        }
        Write-Output "First Toll $View $Rate Hz passed"
    }
    if ($FirstToll) {foreach($hz in $Rates) {Invoke-TollEncounter $hz 'Test'}}
    if ($TollPreview) {Invoke-TollEncounter 40 'View'}
    if ($TollFilm) {Invoke-TollEncounter 30 'Film'}
    return
}
$reach = @()
foreach ($hz in $Rates) {
    $name = "CombatCheck$hz.log"
    $log = Join-Path $folder "Borough\Saved\Logs\$name"
    $start = Get-Date
    $flags = @('-BoroughSmoke','-nullrhi','-nosound','-unattended','-nosplash','-UseFixedTimeStep',"-fps=$hz","-log=$name")
    $test = Start-Process -FilePath $exe -WorkingDirectory $folder -WindowStyle Hidden -ArgumentList $flags -Wait -PassThru
    if (!(Test-Path $log) -or (Get-Item $log).LastWriteTime -lt $start) { throw "No fresh output for $hz Hz." }
    if (!(Select-String -Path $log -SimpleMatch 'Borough wardrobe fit, apply and cancel 1' -Quiet)) {
        throw "Wardrobe regression at $hz Hz. See $log"
    }
    $lines = (Select-String -Path $log -Pattern 'Borough (opening cut reach|planted foot drift|combo travel|orbit radius|group .+ 0$|group opposite landing leg|ragdoll |smoke )|Fatal error|Error:').Line
    foreach ($line in $lines) { Write-Output ("$hz Hz   " + ($line -replace '^.*?(Borough )','$1')) }
    $measurement = ($lines -match 'Borough opening cut reach') -join ''
    if (@($lines -match 'Borough group opposite landing leg 1').Count -ne 2 -or
        @($lines -match 'Borough ragdoll .* chest ').Count -ne 4) {
        throw "Missing jump or ragdoll measurements at $hz Hz. See $log"
    }
    if ($test.ExitCode -ne 0 -or !($lines -match 'Borough smoke PASS') -or
        $measurement -notmatch 'Borough opening cut reach [0-9]+ -> ([0-9]+) cm') {
        throw "Packaged combat check failed at $hz Hz. See $log"
    }
    $reach += [int]$Matches[1]
}
if ($reach.Count -gt 1) {
    # Keep variation below half the opponent's capsule radius. A straight
    # interpolation of the sword tip used to lose 48 cm at 30 Hz.
    $range = $reach | Measure-Object -Minimum -Maximum
    $spread = $range.Maximum - $range.Minimum
    Write-Output "Opening cut range spread $spread cm"
    if ($spread -gt 18) { throw 'Excessive frame rate dependence in the opening swing.' }
}
