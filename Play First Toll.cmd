@echo off
setlocal
cd /d "%~dp0"
set "DEMO=E:\BoroughDemo\FirstToll\Windows"
if not exist "%DEMO%\Borough.exe" goto missing
if not exist "%DEMO%\Borough\Content\Paks\Borough-Windows.utoc" goto missing
echo Opening The First Toll...
start "The First Toll" /d "%DEMO%" "%DEMO%\Borough.exe" -FirstToll -d3d11 -fullscreen -ResX=3840 -ResY=2160 -ForceRes -enablehighdpi -ExecCmds="t.MaxFPS 144"
if errorlevel 1 goto missing
exit /b 0
:missing
echo Could not launch The First Toll. Check the build in %DEMO%.
pause
exit /b 1
