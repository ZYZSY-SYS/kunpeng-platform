@echo off
rem Reset demo data
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\reset_db.ps1"
pause
