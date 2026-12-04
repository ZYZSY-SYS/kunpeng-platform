# 停止占用 8030 端口的开发服务
param([int]$Port = 8030)
$ErrorActionPreference = "SilentlyContinue"

$conns = Get-NetTCPConnection -LocalPort $Port -State Listen
if (-not $conns) {
    Write-Host "端口 $Port 当前没有服务在运行。" -ForegroundColor Yellow
    exit 0
}

foreach ($c in $conns) {
    try {
        $p = Get-Process -Id $c.OwningProcess -ErrorAction Stop
        Write-Host "停止进程 $($p.Id) ($($p.ProcessName)) ..." -ForegroundColor Cyan
        Stop-Process -Id $p.Id -Force
    } catch {
        Write-Host "无法停止进程 $($c.OwningProcess)" -ForegroundColor Red
    }
}

Start-Sleep -Seconds 1
if (Get-NetTCPConnection -LocalPort $Port -State Listen) {
    Write-Host "端口 $Port 仍被占用，请手动检查。" -ForegroundColor Red
    exit 1
}
Write-Host "端口 $Port 已释放。" -ForegroundColor Green
exit 0
