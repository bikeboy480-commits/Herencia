@echo off
setlocal EnableExtensions
title Herencia Village flag token
rem Puts your GitHub token on the phone for the in-game Flag button, so you do not have to paste
rem it on the phone. The token goes only from this PC to the phone over USB: it is saved in the
rem game's private files there and nowhere else. Double-click to run.
rem Needs adb (Android Studio installs it), USB debugging, and Herencia Village installed.
rem Making the token: see docs/playtest-flags.md (fine-grained, herencia repo only,
rem Contents and Issues read and write).

set "PKG=dev.herencia.village"
set "ADB="
if exist "%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe" set "ADB=%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"
if not defined ADB if exist "%ANDROID_HOME%\platform-tools\adb.exe" set "ADB=%ANDROID_HOME%\platform-tools\adb.exe"
if not defined ADB for /f "delims=" %%A in ('where adb 2^>nul') do if not defined ADB set "ADB=%%A"
if not defined ADB (
  echo Could not find adb. Install Android Studio, or paste the token in the game instead.
  goto done
)
"%ADB%" start-server >nul 2>&1
set "STATE="
for /f "delims=" %%S in ('call "%ADB%" get-state 2^>nul') do set "STATE=%%S"
if not "%STATE%"=="device" (
  echo The phone was not found. Plug it in, unlock it, allow USB debugging, then run this again.
  goto done
)

echo Paste your GitHub token below (right-click pastes), then press Enter.
set /p "KEY=Token: "
if "%KEY%"=="" goto done
set "CFG=%TEMP%\herencia-playtest.cfg"
> "%CFG%" echo [github]
>> "%CFG%" echo token="%KEY%"
set "KEY="
"%ADB%" push "%CFG%" /data/local/tmp/herencia-playtest.cfg >nul
del "%CFG%"
"%ADB%" shell chmod 644 /data/local/tmp/herencia-playtest.cfg
"%ADB%" shell run-as %PKG% mkdir -p files
"%ADB%" shell run-as %PKG% cp /data/local/tmp/herencia-playtest.cfg files/playtest.cfg
"%ADB%" shell rm /data/local/tmp/herencia-playtest.cfg
"%ADB%" shell run-as %PKG% ls files/playtest.cfg >nul 2>&1 && (
  echo Done. The token is on the phone. Restarting the game...
  "%ADB%" shell am force-stop %PKG%
  "%ADB%" shell monkey -p %PKG% 1 >nul 2>&1
) || (
  echo That did not work. Is Herencia Village installed? Take a photo of this window for Claude.
)

:done
echo.
pause
