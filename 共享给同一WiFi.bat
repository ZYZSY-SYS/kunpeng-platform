@echo off
chcp 65001 >nul
title 共享给同一WiFi
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\share_lan.ps1"
echo.
pause
