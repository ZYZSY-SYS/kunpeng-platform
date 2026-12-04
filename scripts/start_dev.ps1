# 一键启动：检测/创建 venv -> 装依赖 -> 建库 -> 打开浏览器 -> 启动服务
param([int]$Port = 8030)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "============================================" -ForegroundColor DarkGray
Write-Host "  鲲鹏创新人才培养平台 · 启动" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor DarkGray

# 服务已在运行：不再新开浏览器标签，直接刷新现有页面即可
$Listen = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($Listen) {
    Write-Host "[!] 服务已经在运行：http://127.0.0.1:$Port" -ForegroundColor Yellow
    Write-Host "    直接刷新浏览器里的这个页面即可（不新开标签、不重复启动）" -ForegroundColor Yellow
    exit 0
}

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "[x] 未检测到 Python，请安装 Python 3.10+ 并勾选 Add Python to PATH" -ForegroundColor Red
    exit 1
}

$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    Write-Host "[1/5] 创建虚拟环境 .venv ..." -ForegroundColor Cyan
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { Write-Host "[x] 创建虚拟环境失败" -ForegroundColor Red; exit 1 }
} else {
    Write-Host "[1/5] 虚拟环境已存在" -ForegroundColor Green
}

& $Py -c "import fastapi" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[2/5] 安装依赖（首次需要联网，约 1-2 分钟）..." -ForegroundColor Cyan
    & $Py -m pip install -q -r requirements.txt
    if ($LASTEXITCODE -ne 0) { Write-Host "[x] 依赖安装失败，请检查网络" -ForegroundColor Red; exit 1 }
} else {
    Write-Host "[2/5] 依赖已就绪" -ForegroundColor Green
}

if (-not (Test-Path (Join-Path $Root "db\kunpeng.db"))) {
    Write-Host "[3/5] 初始化数据库与种子数据 ..." -ForegroundColor Cyan
    & $Py scripts\init_db.py
    if ($LASTEXITCODE -ne 0) { Write-Host "[x] 初始化数据库失败" -ForegroundColor Red; exit 1 }
} else {
    Write-Host "[3/5] 数据库已存在（如需重置请运行「重置演示数据.bat」）" -ForegroundColor Green
}

Write-Host "[4/5] 打开浏览器 http://127.0.0.1:$Port" -ForegroundColor Cyan
Start-Process "http://127.0.0.1:$Port"

Write-Host "[5/5] 服务已启动，按 Ctrl+C 停止" -ForegroundColor Green
& $Py -m uvicorn backend.app.main:app --host 127.0.0.1 --port $Port
