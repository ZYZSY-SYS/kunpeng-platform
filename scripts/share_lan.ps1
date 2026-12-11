param([int]$Port = 8030)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { Write-Host "找不到 .venv，请先按 README 安装依赖" -ForegroundColor Red; exit 1 }

$ip = (Get-NetIPAddress -AddressFamily IPv4 |
  Where-Object { $_.InterfaceAlias -eq "WLAN" -and $_.IPAddress -notlike "169.254.*" } |
  Select-Object -First 1).IPAddress
if (-not $ip) {
  $ip = (Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object { $_.IPAddress -notlike "127.*" -and $_.IPAddress -notlike "169.254.*" -and $_.IPAddress -notlike "192.168.56.*" -and $_.IPAddress -notlike "192.168.223.*" -and $_.IPAddress -notlike "192.168.21.*" } |
    Select-Object -First 1).IPAddress
}

Write-Host "正在启动共享服务（0.0.0.0:$Port）..." -ForegroundColor Cyan
$proc = Start-Process -FilePath $py -ArgumentList @("-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "$Port") -WorkingDirectory $root -PassThru -WindowStyle Hidden

$ok = $false
for ($i = 0; $i -lt 20; $i++) {
  Start-Sleep -Milliseconds 500
  try {
    $r = Invoke-WebRequest "http://127.0.0.1:$Port/api/health" -UseBasicParsing -TimeoutSec 2
    if ($r.StatusCode -eq 200) { $ok = $true; break }
  } catch {}
}
if (-not $ok) { Write-Host "启动失败，请检查 8030 端口是否被占用，或运行 停止服务.bat 后重试" -ForegroundColor Red; exit 1 }

Write-Host ""
Write-Host "==============================================" -ForegroundColor Green
Write-Host " 已经启动，把下面地址发给同一 WiFi 的同学：" -ForegroundColor Green
if ($ip) { Write-Host "   http://$ip`:$Port" -ForegroundColor Yellow }
Write-Host ""
Write-Host " 演示账号（密码同下）：" -ForegroundColor Green
Write-Host "   学生：student01 / Student@2026"
Write-Host "   教师：teacher01 / Teacher@2026"
Write-Host "   企业：hr01 / Hr@2026"
Write-Host "   管理：admin / Admin@2026"
Write-Host ""
Write-Host " 提示：首次访问若弹出防火墙，请点「允许」。" -ForegroundColor DarkGray
Write-Host " 注意：局域网 http 地址下，摄像头/麦克风/语音识别可能被浏览器禁用；" -ForegroundColor DarkGray
Write-Host "       演示面试音视频请用本机 127.0.0.1，或用 HTTPS 隧道（见 docs/如何分享给别人.md）。" -ForegroundColor DarkGray
Write-Host "==============================================" -ForegroundColor Green
Write-Host ""
Write-Host "关闭本窗口不会停止服务；停止请双击 停止服务.bat。" -ForegroundColor DarkGray
