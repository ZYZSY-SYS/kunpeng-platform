@echo off
rem Stop the dev server on port 8030
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\stop_dev.ps1"
pause
