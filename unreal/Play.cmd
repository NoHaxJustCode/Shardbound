@echo off
rem Builds Shardbound if needed, then opens the game window.
setlocal
set "UE=%USERPROFILE%\Epic Games\UE_5.9"
if not exist "%UE%" set "UE=%ProgramFiles%\Epic Games\UE_5.9"
if not exist "%UE%" (echo Unreal 5.9 was not found. & pause & exit /b 1)
call "%UE%\Engine\Build\BatchFiles\Build.bat" ShardboundEditor Win64 Development "-project=%~dp0Shardbound.uproject" -WaitMutex
if errorlevel 1 (pause & exit /b 1)
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Shardbound.uproject" -game -windowed -ResX=1600 -ResY=900
