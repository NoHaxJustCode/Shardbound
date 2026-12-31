@echo off
rem Builds Shardbound if needed, then opens the game window.
setlocal
set "UE=%USERPROFILE%\Epic Games\UE_5.9"
if not exist "%UE%" set "UE=%ProgramFiles%\Epic Games\UE_5.9"
if not exist "%UE%" (echo Unreal 5.9 was not found. & pause & exit /b 1)
call "%UE%\Engine\Build\BatchFiles\Build.bat" ShardboundEditor Win64 Development "-project=%~dp0Shardbound.uproject" -WaitMutex
if errorlevel 1 (pause & exit /b 1)
rem The town's assets are made from art-source on first run and are not committed.
rem Art imported for an older look is thrown away and made again from art-source.
if not exist "%~dp0Content\Shardbound\Characters\Materials\M_Look_SoftTone.uasset" (
  for %%D in (Environment Characters Effects) do if exist "%~dp0Content\Shardbound\%%D" rmdir /s /q "%~dp0Content\Shardbound\%%D"
)
if not exist "%~dp0Content\Shardbound\Characters\Materials\M_Look_Detail.uasset" if exist "%~dp0Content\Shardbound\Characters" rmdir /s /q "%~dp0Content\Shardbound\Characters"
if not exist "%~dp0Content\Shardbound\Environment\Wild\Meshes\SM_Wild_bridge.uasset" if exist "%~dp0Content\Shardbound\Environment" rmdir /s /q "%~dp0Content\Shardbound\Environment"
if not exist "%~dp0Content\Shardbound\Environment\Town\M_InkOutline.uasset" (
  echo Importing the town art, this takes a minute...
  "%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Shardbound.uproject" -run=pythonscript "-script=%~dp0Scripts\import_town.py" -AllowCommandletRendering -unattended -nosplash
)
set "CHARS=%~dp0Content\Shardbound\Characters"
set "MISSING="
if not exist "%CHARS%\Mira\Materials\M_Mira_Line.uasset" set MISSING=1
if not exist "%CHARS%\Cael\SM_Cael_Sword.uasset" set MISSING=1
if not exist "%~dp0Content\Shardbound\Gear\SM_Gear_Mantle_Mythic_Back.uasset" set MISSING=1
if not exist "%CHARS%\Guardian\Animations\A_Guardian_Slam.uasset" set MISSING=1
if not exist "%~dp0Content\Shardbound\Effects\Materials\M_FX.uasset" set MISSING=1
if defined MISSING (
  echo Importing the characters, this takes a minute...
  "%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Shardbound.uproject" -run=pythonscript "-script=%~dp0Scripts\import_characters.py" -AllowCommandletRendering -unattended -nosplash
)
if not exist "%~dp0Content\Shardbound\Audio\town.uasset" (
  echo Importing the sounds...
  "%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%~dp0Shardbound.uproject" -run=pythonscript "-script=%~dp0Scripts\import_audio.py" -unattended -nosplash
)
rem "Play.cmd -OpeningPrototype" starts the opt-in opening preview instead of the usual game.
set "OPENING="
if /i "%~1"=="-OpeningPrototype" set "OPENING=-OpeningPrototype"
start "" "%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Shardbound.uproject" -game -windowed -ResX=1600 -ResY=900 %OPENING%
