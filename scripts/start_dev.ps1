# 一键启动：检测/创建 venv -> 装依赖 -> 建库 -> 打开浏览器 -> 启动服务
param([int]$Port = 8030, [switch]$Quiet, [switch]$NoBrowser)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host "============================================" -ForegroundColor DarkGray
Write-Host "  鲲鹏创新人才培养平台 · 启动" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor DarkGray

# 服务已在运行：不再新开浏览器标签，直接刷新现有页面即可
$Listen = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($Listen) {
    $healthy = $false
    try {
        $r = Invoke-WebRequest "http://127.0.0.1:$Port/api/health" -UseBasicParsing -TimeoutSec 3
        $healthy = ($r.StatusCode -eq 200)
    } catch { $healthy = $false }

    if (-not $healthy) {
        Write-Host "[!] 端口 $Port 被占用，但不是本平台（健康检查失败）" -ForegroundColor Yellow
        Write-Host "    请先双击「停止服务.bat」，再重新启动" -ForegroundColor Yellow
        exit 1
    }

    Write-Host "[!] 平台已经在运行：http://127.0.0.1:$Port" -ForegroundColor Yellow
    Write-Host "    浏览器里刷新这个地址即可，不需要重复启动" -ForegroundColor Yellow
    Write-Host "    如果页面打不开，先运行「停止服务.bat」，再双击本文件" -ForegroundColor Cyan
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

Write-Host "[4/5] 启动服务（后台常驻，关掉本窗口不影响）..." -ForegroundColor Cyan
$LogDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$OutLog = Join-Path $LogDir "server.out.log"
$ErrLog = Join-Path $LogDir "server.err.log"
$Proc = Start-Process -FilePath $Py `
    -ArgumentList @("-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "$Port") `
    -WorkingDirectory $Root -WindowStyle Hidden `
    -RedirectStandardOutput $OutLog -RedirectStandardError $ErrLog -PassThru

$Healthy = $false
for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep -Milliseconds 500
    try {
        $r = Invoke-WebRequest "http://127.0.0.1:$Port/api/health" -UseBasicParsing -TimeoutSec 2
        if ($r.StatusCode -eq 200) { $Healthy = $true; break }
    } catch { }
}

if (-not $Healthy) {
    Write-Host "[x] 启动失败，最后 20 行日志：" -ForegroundColor Red
    if (Test-Path $ErrLog) { Get-Content $ErrLog -Tail 20 }
    if (Test-Path $OutLog) { Get-Content $OutLog -Tail 20 }
    exit 1
}

Write-Host "[5/5] 已启动：http://127.0.0.1:$Port" -ForegroundColor Green
Write-Host "      后台运行，关闭本窗口不会停止；停止请双击「停止服务.bat」" -ForegroundColor DarkGray
if (-not $NoBrowser) { Start-Process "http://127.0.0.1:$Port" }
exit 0
