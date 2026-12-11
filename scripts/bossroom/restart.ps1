# AltTester server must listen on 13000 before the games start, otherwise they print red connection errors
if (-not (Test-NetConnection 127.0.0.1 -Port 13000 -WarningAction SilentlyContinue).TcpTestSucceeded) {
  Stop-Process -Name AltTesterDesktop -Force -ErrorAction SilentlyContinue
  Start-Sleep -Seconds 3
  Start-Process "C:\Program Files\AltTesterDesktop\AltTesterDesktop.exe"
  Start-Sleep -Seconds 20
}
Get-Process BossRoom -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 2
foreach ($n in 'host','client') {
  Start-Process "C:\Games\BossRoom_build\$n\BossRoom.exe" -ArgumentList '-screen-fullscreen','0','-screen-width','960','-screen-height','540','-logFile',"C:\Games\BossRoom_build\$n.log"
}
Start-Sleep -Seconds 12
