# ① 새 규칙판 이어 돌리기 + 멈춤 감시: 14번 작업이 08:14:41에서 SUMO 무한 반복(대전역 트램 '연결 없음' 경고)으로 멈춰서,
#  PC의 08:00 저장본(runs\s1pc2_0\st_28800)부터 난수 시드를 바꿔 다시 돌림. 시뮬레이션 시간이 10분 넘게 안 넘어가면
#  SUMO를 끄고 마지막 저장본에서 시드를 바꿔 다시(최대 8번). 결과: pc/results/s1pc3_k/
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\16_s1_pc3.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim()
$PY = Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $SUMO))))) 'python.exe'
Log "시작"
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*14_s1_pc2.ps1*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Log "14번 작업 멈춤 pid=$($_.ProcessId)" }
Start-Sleep 3
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*s1pc2_*' -and ($_.Name -eq 'sumo.exe' -or $_.Name -eq 'python.exe') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Log "멈춘 SUMO/파이썬 끔 pid=$($_.ProcessId)" }
Start-Sleep 5
Set-Location "$R\sumo"
$env:SCHED = "$R\sumo\schedule_weekday_day_norr_cap57.rou.xml"; $env:OFFS = "$R\sumo\stop_offsets.json"; $env:FOOT = "$R\sumo\foot_paths.json"
$env:SUMO_BIN = $SUMO; $env:PYTHONIOENCODING = 'utf-8'; $SKIP = 'pb314221'
$ST = "$R\runs\s1pc2_0\st_28800.00.xml.gz"
$add = "bus_stops_v5.add.xml,rail_vtypes_s1.add.xml,rail_stops.add.xml,tls_inc.add.xml,tls_fix.add.xml,tls_joined.add.xml,tls_back.add.xml,edgedata.add.xml,tls_opp.add.xml,tls_real.add.xml,buslane_safe.add.xml,edgedata_vdslink.add.xml"
$seed = 101
for ($k = 0; $k -le 8; $k++) {
  $O = "$R\runs\s1pc3_$k"; New-Item -ItemType Directory -Force $O | Out-Null
  $env:SKIP = $SKIP
  Log "실행 $k state=$ST seed=$seed SKIP=$SKIP"
  $a = @("$R\pc\replan_traci.py", $O, '1800', '--', '-n', 'net.xml.gz', '--route-files', 'schedule_weekday_day_norr_cap57.rou.xml,cars_69low_24h.rou.xml.gz,persons_s1_eldmodel_v5t.rou.xml.gz',
    '--additional-files', $add, '--begin', '0', '--end', '90000', '--load-state', $ST, '--seed', "$seed", '--output-prefix', "$O\", '--log', 'micro.log', '--no-step-log', 'true',
    '--time-to-teleport', '1800', '--time-to-teleport.ride', '3600', '--ignore-junction-blocker', '20', '--time-to-impatience', '30', '--ignore-route-errors', 'true',
    '--collision.action', 'warn', '--pedestrian.model', 'nonInteracting',
    '--summary-output', 'summary.xml', '--tripinfo-output', 'tripinfo.xml.gz', '--tripinfo-output.write-unfinished', 'true',
    '--person-summary-output', 'person_summary.xml.gz', '--stop-output', 'stops.xml.gz', '--statistic-output', 'stats.xml',
    '--save-state.period', '1800', '--save-state.period.keep', '6', '--save-state.prefix', 'st',
    '--device.rerouting.probability', '0.5', '--device.rerouting.period', '300', '--device.rerouting.adaptation-steps', '18', '--device.rerouting.threads', '3')
  $proc = Start-Process -FilePath $PY -ArgumentList ($a | ForEach-Object { if ($_ -match '\s') { "`"$_`"" } else { $_ } }) -NoNewWindow -PassThru -RedirectStandardOutput "$O\run.out" -RedirectStandardError "$O\run.err"
  $lastT = -1; $lastChange = Get-Date; $hung = $false
  while (-not $proc.HasExited) {
    Start-Sleep 60
    $m = [regex]::Matches((Get-Content "$O\summary.xml" -Tail 3 -ErrorAction SilentlyContinue | Out-String), 'time="(\d+)')
    $tt = if ($m.Count -gt 0) { [int]$m[$m.Count - 1].Groups[1].Value } else { -1 }
    if ($tt -ne $lastT) { $lastT = $tt; $lastChange = Get-Date }
    elseif (((Get-Date) - $lastChange).TotalMinutes -ge 10 -and $tt -gt 0) {
      Log "실행 $k 시뮬레이션 시간 $tt 에서 10분째 멈춤 -> 끄고 다시"; $hung = $true
      Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*s1pc3_$k*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
      break
    }
  }
  Start-Sleep 5
  $m = [regex]::Matches((Get-Content "$O\summary.xml" -Tail 5 -ErrorAction SilentlyContinue | Out-String), 'time="(\d+)')
  $t = if ($m.Count -gt 0) { [int]$m[$m.Count - 1].Groups[1].Value } else { 0 }
  Log "실행 $k 끝 t=$t 멈춤=$hung"
  $D = "$R\pc\results\s1pc3_$k"; New-Item -ItemType Directory -Force $D | Out-Null
  foreach ($n in 'stops.xml.gz', 'tripinfo.xml.gz', 'person_summary.xml.gz', 'edgedata.xml', 'edgedata_vdslink.xml', 'stats.xml', 'summary.xml', 'replan.csv', 'removed.csv', 'bus_rescue.csv', 'run.out') {
    $f = Get-Item "$O\$n" -ErrorAction SilentlyContinue
    if (-not $f) { continue }
    if ($f.Length -lt 90MB) { Copy-Item $f.FullName $D -Force; Log "결과 복사 $n $([int]($f.Length/1MB))MB" } else { Log "큰 파일 $n $([int]($f.Length/1MB))MB (PC에만 둠)" }
  }
  if ($t -ge 89900) { Log "완료"; break }
  $rows = Import-Csv "$O\replan.csv" -ErrorAction SilentlyContinue | Where-Object { [double]$_.time -ge $t - 600 } | ForEach-Object { $_.person }
  $SKIP = (@($SKIP -split ',') + $rows | Where-Object { $_ } | Sort-Object -Unique) -join ','
  $last = Get-ChildItem "$O\st_*.xml.gz" -ErrorAction SilentlyContinue | Sort-Object { [double]($_.BaseName -replace 'st_|\.00\.xml', '') } | Select-Object -Last 1
  if ($last) { $ST = $last.FullName }
  $seed++
}
