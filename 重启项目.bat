@echo off
chcp 936 >nul
cd /d "%~dp0"
echo Restarting project 2 on port 8030 ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-NetTCPConnection -LocalPort 8030 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }"
timeout /t 2 >nul
start "" "%~dp0共享给同一WiFi.bat"