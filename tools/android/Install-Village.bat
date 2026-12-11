@echo off
setlocal EnableExtensions
title Install Herencia Village
rem Installs the newest Herencia village grey-box APK (from this file's folder, else Downloads) on the phone plugged
rem in by USB, keeping your save, then opens the game. Double-click to run.
rem Needs adb (Android Studio installs it) and USB debugging allowed on the phone.

set "PKG=dev.herencia.village"
set "DL=%USERPROFILE%\Downloads"

set "ADB="
if exist "%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe" set "ADB=%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"
if not defined ADB if exist "%ANDROID_HOME%\platform-tools\adb.exe" set "ADB=%ANDROID_HOME%\platform-tools\adb.exe"
if not defined ADB for /f "delims=" %%A in ('where adb 2^>nul') do if not defined ADB set "ADB=%%A"
if not defined ADB (
  echo Could not find adb. Install Android Studio, or tell Claude this PC has no adb.
  goto done
)

set "APK="
rem Newest APK beside this file first, then in Downloads.
for /f "delims=" %%F in ('dir /b /o-d "%~dp0herencia-village-*.apk" 2^>nul') do if not defined APK set "APK=%~dp0%%F"
for /f "delims=" %%F in ('dir /b /o-d "%DL%\herencia-village-*.apk" 2^>nul') do if not defined APK set "APK=%DL%\%%F"
if not defined APK (
  echo No Herencia village APK in %DL%. Download the APK from the Claude thread first.
  goto done
)
echo Newest APK: %APK%
echo.

"%ADB%" start-server >nul 2>&1
set "STATE="
for /f "delims=" %%S in ('call "%ADB%" get-state 2^>nul') do set "STATE=%%S"
if not "%STATE%"=="device" (
  echo The phone was not found.
  echo  1. Plug the phone in with the USB cable and unlock it.
  echo  2. If the phone asks "Allow USB debugging?", tap Allow.
  echo Then double-click this file again.
  goto done
)

echo Installing on the phone. This takes about half a minute...
set "LOG=%TEMP%\herencia-village-install.txt"
"%ADB%" install -r "%APK%" > "%LOG%" 2>&1
type "%LOG%"
findstr /c:"INSTALL_FAILED_UPDATE_INCOMPATIBLE" "%LOG%" >nul && goto reinstall
findstr /c:"Success" "%LOG%" >nul && goto installed
goto failed

:reinstall
echo.
echo The game on the phone was signed with an older test key, so it must be removed first.
echo Removing it resets the village save on the phone.
choice /c YN /m "Remove the old version and install the new one"
if errorlevel 2 goto done
"%ADB%" uninstall %PKG%
"%ADB%" install "%APK%" > "%LOG%" 2>&1
type "%LOG%"
findstr /c:"Success" "%LOG%" >nul && goto installed

:failed
echo.
echo The install failed. Take a photo of this window and send it to Claude.
goto done

:installed
"%ADB%" shell monkey -p %PKG% 1 >nul 2>&1
echo.
for /f "tokens=*" %%V in ('call "%ADB%" shell dumpsys package %PKG% ^| findstr versionName') do echo Installed %%V
echo Done. Herencia Village is opening on the phone.

:done
echo.
pause
