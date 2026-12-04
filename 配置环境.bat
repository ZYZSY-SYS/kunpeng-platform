@echo off
rem First-time setup: create venv, install deps, init database
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\setup_env.ps1"
pause
