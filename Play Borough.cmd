@echo off
setlocal
cd /d "%~dp0"
set "DEMO=E:\BoroughDemo\Wardrobe\Windows"
if /i "%~1"=="editor" goto editor
if not exist "%DEMO%\Borough.exe" goto editor
if not exist "%DEMO%\Borough\Content\Paks\*.utoc" goto editor
echo Opening the Bell Market...
set "RHI=-d3d11"
if /i "%~1"=="dx12" set "RHI=-d3d12"
set "DISPLAYMODE=-fullscreen -ResX=3840 -ResY=2160 -ForceRes -enablehighdpi"
if /i "%~1"=="preview" set "DISPLAYMODE=%DISPLAYMODE% -RenderOffscreen -BoroughPreview -UseFixedTimeStep -fps=60 -unattended -nosplash -nosound -log=DemoPreview.log"
if /i "%~1"=="market-preview" set "DISPLAYMODE=-windowed -ResX=3840 -ResY=2160 -ForceRes -enablehighdpi -RenderOffscreen -TradesPreview -UseFixedTimeStep -fps=30 -unattended -nosplash -nosound -log=MarketPreview.log"
start "Buried Borough" /d "%DEMO%" "%DEMO%\Borough.exe" %RHI% %DISPLAYMODE% -ExecCmds="t.MaxFPS 240"
if errorlevel 1 (
  echo Windows could not start the demo.
  pause
  exit /b 1
)
exit /b 0

:editor
echo Starting from the Unreal project. The window can stay black for a minute while the editor scans assets.
set "PROJECT=%~dp0Borough\Borough.uproject"
if not defined BOROUGH_UE if exist "D:\Epic Games\UE_5.7\Engine\Binaries\Win64\UnrealEditor.exe" set "BOROUGH_UE=D:\Epic Games\UE_5.7"
if not defined BOROUGH_UE for /f "usebackq delims=" %%i in (`powershell.exe -NoProfile -Command "$f=Join-Path $env:ProgramData 'Epic\UnrealEngineLauncher\LauncherInstalled.dat'; if(Test-Path $f){(Get-Content $f -Raw | ConvertFrom-Json).InstallationList | Where-Object { $_.AppName -match '^UE_5\.[0-9]+$' } | Sort-Object { [version]$_.AppName.Substring(3) } -Descending | Select-Object -First 1 -ExpandProperty InstallLocation}"`) do set "BOROUGH_UE=%%i"
if not exist "%BOROUGH_UE%\Engine\Binaries\Win64\UnrealEditor.exe" (
  echo Unreal Engine 5 is missing. Finish installation in Epic Games Launcher.
  echo For a custom engine location, set BOROUGH_UE to its root folder.
  pause
  exit /b 1
)
if exist "D:\BoroughTools\" set "UE-LocalDataCachePath=D:\BoroughTools\DerivedDataCache"
call "%BOROUGH_UE%\Engine\Build\BatchFiles\Build.bat" BoroughEditor Win64 Development "%PROJECT%" -WaitMutex -NoHotReloadFromIDE -NoUBA -MaxParallelActions=1
if errorlevel 1 (
  echo The editor build failed. See the messages above.
  pause
  exit /b 1
)
echo Opening the market. Unreal may take a minute to scan assets.
start "" "%BOROUGH_UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%PROJECT%" -game -fullscreen -UseDesktopResolution -NoLiveCoding -ExecCmds="t.MaxFPS 240"
