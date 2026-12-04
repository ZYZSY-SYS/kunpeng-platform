# 重置演示数据：清空数据库并重新灌入种子数据
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Py = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    Write-Host "[x] 未找到虚拟环境，请先运行「配置环境.bat」" -ForegroundColor Red
    exit 1
}

Write-Host "正在重置演示数据 ..." -ForegroundColor Cyan
& $Py scripts\init_db.py --reset
if ($LASTEXITCODE -ne 0) {
    Write-Host "[x] 重置失败（如果服务正在运行，请先运行「停止服务.bat」）" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "重置完成。重新打开 http://127.0.0.1:8030 即可。" -ForegroundColor Green
exit 0
