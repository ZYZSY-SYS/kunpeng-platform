@echo off
rem Launcher: all logic lives in scripts\start_dev.ps1 (UTF-8 with BOM)
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\start_dev.ps1"
if errorlevel 1 pause
