@echo off
setlocal
cd /d "%~dp0.."
set "VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe"
for /f "usebackq tokens=*" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set "DEV=%%i"
if not defined DEV exit /b 2
call "%DEV%\VC\Auxiliary\Build\vcvars64.bat"
if errorlevel 1 exit /b 2
set "OUT=Borough\Intermediate\Tests"
if not exist "%OUT%" mkdir "%OUT%"
cl.exe /nologo /std:c++20 /W4 /WX /EHsc Tests\DuelTests.cpp /Fo:"%OUT%\DuelTests.obj" /Fe:"%OUT%\DuelTests.exe"
if errorlevel 1 exit /b 1
"%OUT%\DuelTests.exe"
if errorlevel 1 exit /b 1
echo Combat checks passed at 30, 60, 120, 144 and 240 FPS.
