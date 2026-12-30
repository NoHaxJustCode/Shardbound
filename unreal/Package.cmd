@echo off
rem Makes a Windows build that runs without the editor, from a fresh import of art-source.
rem Usage: Package.cmd [Development|Shipping]. A Development package also runs the self-test.
setlocal
set "CONFIG=%~1"
if not defined CONFIG set "CONFIG=Development"
if /i not "%CONFIG%"=="Development" if /i not "%CONFIG%"=="Shipping" (echo Use Development or Shipping. & exit /b 1)
set "UE=%USERPROFILE%\Epic Games\UE_5.9"
if not exist "%UE%" set "UE=%ProgramFiles%\Epic Games\UE_5.9"
if not exist "%UE%" (echo Unreal 5.9 was not found. & exit /b 1)
set "PROJECT=%~dp0Shardbound.uproject"
set "EDITOR=%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
rem The bundled Python sits in a version folder, such as Python3\3.13\Win64.
set "PYTHON=%UE%\Engine\Binaries\ThirdParty\Python3\Win64\python.exe"
for /d %%D in ("%UE%\Engine\Binaries\ThirdParty\Python3\*") do if exist "%%D\Win64\python.exe" set "PYTHON=%%D\Win64\python.exe"
if not exist "%PYTHON%" (echo Unreal's bundled Python was not found. & exit /b 1)
set "OUT=%~dp0Saved\Packaged\%CONFIG%"

call "%UE%\Engine\Build\BatchFiles\Build.bat" ShardboundEditor Win64 Development "-project=%PROJECT%" -WaitMutex
if errorlevel 1 exit /b 1

rem Everything in Content\Shardbound is made by these three scripts, so start clean and leave nothing stale.
if exist "%~dp0Content\Shardbound" rmdir /s /q "%~dp0Content\Shardbound"
if exist "%~dp0Content\Shardbound" (echo Close the editor and the game first. & exit /b 1)
for %%S in (import_town import_characters import_audio) do (
  "%EDITOR%" "%PROJECT%" -run=pythonscript "-script=%~dp0Scripts\%%S.py" -AllowCommandletRendering -unattended -nosplash
  if errorlevel 1 (echo %%S failed. & exit /b 1)
)
"%PYTHON%" "%~dp0Scripts\check_content.py"
if errorlevel 1 exit /b 1

if exist "%OUT%" rmdir /s /q "%OUT%"
call "%UE%\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun "-project=%PROJECT%" -noP4 -platform=Win64 -clientconfig=%CONFIG% -build -cook -stage -pak -prereqs -archive "-archivedirectory=%OUT%" -unattended -utf8output
if errorlevel 1 exit /b 1
echo Packaged to %OUT%\Windows

rem Shipping builds write no log, so only Development can be checked.
if /i not "%CONFIG%"=="Development" exit /b 0
start "" /wait "%OUT%\Windows\Shardbound\Binaries\Win64\Shardbound.exe" -SmokeTest -windowed -ResX=1280 -ResY=720 "-abslog=%OUT%\smoke.log"
"%PYTHON%" "%~dp0Scripts\verify_smoke.py" "%OUT%\smoke.log"
exit /b %errorlevel%
