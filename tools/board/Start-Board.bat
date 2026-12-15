@echo off
rem Herencia status board. Needs Python 3 and HERENCIA_GH_TOKEN set (read access to both repos).
rem Add --lan after server.py to open it on your phone on the same Wi-Fi.
cd /d "%~dp0"
start "" http://127.0.0.1:8765
python server.py %*
pause
