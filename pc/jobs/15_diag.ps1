# PC 속도 진단(10분): SUMO CPU 사용률, CPU 성능(%·클럭), 다른 무거운 프로세스, 전원 상태
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\15_diag.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$n = [Environment]::ProcessorCount
for ($i = 0; $i -lt 10; $i++) {
  $p1 = Get-Process sumo -ErrorAction SilentlyContinue | Sort-Object CPU -Descending | Select-Object -First 1
  $c1 = $p1.TotalProcessorTime.TotalSeconds; Start-Sleep 30
  $p2 = Get-Process -Id $p1.Id -ErrorAction SilentlyContinue; $c2 = $p2.TotalProcessorTime.TotalSeconds
  $perf = (Get-Counter '\Processor Information(_Total)\% Processor Performance' -ErrorAction SilentlyContinue).CounterSamples.CookedValue
  $tot = (Get-Counter '\Processor(_Total)\% Processor Time' -ErrorAction SilentlyContinue).CounterSamples.CookedValue
  $top = Get-Process | Sort-Object CPU -Descending | Select-Object -First 5 | ForEach-Object { "$($_.ProcessName)" } 
  Log ("sumo 코어사용 {0:N0}% (1코어=100) / CPU 성능 {1:N0}% / 전체 사용 {2:N0}% / 메모리 {3:N1}GB / 많이 쓴 프로세스 {4}" -f ((($c2 - $c1) / 30) * 100), $perf, $tot, ($p2.WorkingSet64 / 1GB), ($top -join ','))
  Start-Sleep 30
}
Log "끝"
