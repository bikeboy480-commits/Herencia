@echo off
setlocal EnableExtensions
title Herencia Village voice key
rem Puts your Deepgram key on the phone for spoken replies (the Hablar button), so you do not
rem have to paste it on the phone. The key goes only from this PC to the phone over USB:
rem it is saved in the game's private files there and nowhere else. Double-click to run.
rem Needs adb (Android Studio installs it), USB debugging, and Herencia Village installed.

set "PKG=dev.herencia.village"
set "ADB="
if exist "%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe" set "ADB=%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"
if not defined ADB if exist "%ANDROID_HOME%\platform-tools\adb.exe" set "ADB=%ANDROID_HOME%\platform-tools\adb.exe"
if not defined ADB for /f "delims=" %%A in ('where adb 2^>nul') do if not defined ADB set "ADB=%%A"
if not defined ADB (
  echo Could not find adb. Install Android Studio, or tell Claude this PC has no adb.
  goto done
)
"%ADB%" start-server >nul 2>&1
set "STATE="
for /f "delims=" %%S in ('call "%ADB%" get-state 2^>nul') do set "STATE=%%S"
if not "%STATE%"=="device" (
  echo The phone was not found. Plug it in, unlock it, allow USB debugging, then run this again.
  goto done
)

echo Paste your Deepgram key below (right-click pastes), then press Enter.
set /p "KEY=Key: "
if "%KEY%"=="" goto done
set "CFG=%TEMP%\herencia-voice.cfg"
> "%CFG%" echo [deepgram]
>> "%CFG%" echo key="%KEY%"
set "KEY="
"%ADB%" push "%CFG%" /data/local/tmp/herencia-voice.cfg >nul
del "%CFG%"
"%ADB%" shell chmod 644 /data/local/tmp/herencia-voice.cfg
"%ADB%" shell run-as %PKG% mkdir -p files
"%ADB%" shell run-as %PKG% cp /data/local/tmp/herencia-voice.cfg files/voice.cfg
"%ADB%" shell rm /data/local/tmp/herencia-voice.cfg
"%ADB%" shell run-as %PKG% ls files/voice.cfg >nul 2>&1 && (
  echo Done. The key is on the phone. Restarting the game...
  "%ADB%" shell am force-stop %PKG%
  "%ADB%" shell monkey -p %PKG% 1 >nul 2>&1
) || (
  echo That did not work. Is Herencia Village installed? Take a photo of this window for Claude.
)

:done
echo.
pause
