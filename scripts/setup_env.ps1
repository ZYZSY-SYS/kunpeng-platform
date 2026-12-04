# 首次环境配置：建 venv + 装依赖 + 建库灌数据
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "============================================" -ForegroundColor DarkGray
Write-Host "  鲲鹏创新人才培养平台 · 首次环境配置" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor DarkGray

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "[x] 未检测到 Python，请安装 Python 3.10+ 并勾选 Add Python to PATH" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path ".venv")) {
    Write-Host "[1/3] 创建虚拟环境 .venv ..." -ForegroundColor Cyan
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { Write-Host "[x] 创建失败" -ForegroundColor Red; exit 1 }
} else {
    Write-Host "[1/3] 虚拟环境已存在" -ForegroundColor Green
}

Write-Host "[2/3] 安装依赖（需要联网）..." -ForegroundColor Cyan
& ".venv\Scripts\python.exe" -m pip install -q --upgrade pip
& ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { Write-Host "[x] 依赖安装失败" -ForegroundColor Red; exit 1 }

Write-Host "[3/3] 初始化数据库 ..." -ForegroundColor Cyan
& ".venv\Scripts\python.exe" scripts\init_db.py
if ($LASTEXITCODE -ne 0) { Write-Host "[x] 初始化失败" -ForegroundColor Red; exit 1 }

Write-Host ""
Write-Host "配置完成。双击「启动项目.bat」即可运行。" -ForegroundColor Green
exit 0
