# ① 다시 돌리기 9: 재탐색 켬(30분, 걷기 없는 같은 정류장 환승만 - 걷기 붙인 재탐색이 SUMO 종료 원인), SUMO 승객 순간이동 끔, 40분 기다린 승객은 TraCI로 뺌. 25번 작업은 멈춤.
# ① 다시 돌리기 8: 재탐색 끔, SUMO 승객 순간이동 끔(순간이동 때 경로계산기 메모리 오류 'bad allocation'), 40분 넘게 기다린 승객은 TraCI로 뺌(person_removed.csv), 승객 저장 끔. 23번 작업은 멈춤.
# ① 다시 돌리기 7: 재탐색 끔, 승객 순간이동 30분(대전역 트램 멈춤을 막던 설정), 승객 저장 끔(불러오기 불안정). 다시 시작 없이 한 번에 끝까지가 목표. 21번 작업은 멈춤.
# ① 다시 돌리기(승객 저장판, 재탐색 끔, 승객 순간이동 끔): 순간이동한 승객 계획도 저장본을 불러올 때 '계획 끊김' 오류를 내서 승객 순간이동을 끔(버스가 안 오면 계속 기다림). 19번 작업은 멈춤.
# (이전 설명) 재탐색으로 바꾼 승객 계획은 저장본을 불러올 때 '계획 끊김' 오류를 내서 재탐색을 끔(60분 넘게 못 탄 승객은 순간이동). 18번 작업은 멈춤.
# 지난 실행은 저장본에 승객이 빠져(--save-state.transportables 꺼짐) 재시작마다 그 순간의 승객이 사라졌음.
#  04:00 저장본(승객 출발 전, sumo/st_s1_0400)부터 승객·난수까지 저장하며 끝까지. 멈춤 10분 감시·비정상 종료 때 이어 돌리기(최대 10번). 결과: pc/results/s1pc9_k/
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\26_s1_pc9.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim()
$PY = Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $SUMO))))) 'python.exe'
Log "시작"
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*25_s1_pc8.ps1*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Log "25번 작업 멈춤 pid=$($_.ProcessId)" }
Start-Sleep 3
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*s1pc8_*' -and ($_.Name -eq 'sumo.exe' -or $_.Name -eq 'python.exe') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Log "25번 SUMO/파이썬 끔 pid=$($_.ProcessId)" }
Start-Sleep 5
Set-Location "$R\sumo"
$env:SCHED = "$R\sumo\schedule_weekday_day_norr_cap57.rou.xml"; $env:OFFS = "$R\sumo\stop_offsets.json"; $env:FOOT = "$R\sumo\foot_paths.json"
$env:SUMO_BIN = $SUMO; $env:NOWALK = '1'; $env:PYTHONIOENCODING = 'utf-8'; $SKIP = 'pb314221'
$ST = "$R\sumo\st_s1_0400.xml.gz"
$add = "bus_stops_v5.add.xml,rail_vtypes_s1.add.xml,rail_stops.add.xml,tls_inc.add.xml,tls_fix.add.xml,tls_joined.add.xml,tls_back.add.xml,edgedata.add.xml,tls_opp.add.xml,tls_real.add.xml,buslane_safe.add.xml,edgedata_vdslink.add.xml"
$seed = 801
for ($k = 0; $k -le 10; $k++) {
  $O = "$R\runs\s1pc9_$k"; New-Item -ItemType Directory -Force $O | Out-Null
  $env:SKIP = $SKIP
  Log "실행 $k state=$ST seed=$seed SKIP=$SKIP"
  $a = @("$R\pc\replan_traci.py", $O, '1800', '--', '-n', 'net.xml.gz', '--route-files', 'schedule_weekday_day_norr_cap57.rou.xml,cars_69low_24h.rou.xml.gz,persons_s1_eldmodel_v5t.rou.xml.gz',
    '--additional-files', $add, '--begin', '0', '--end', '90000', '--load-state', $ST, '--seed', "$seed", '--output-prefix', "$O\", '--log', 'micro.log', '--no-step-log', 'true',
    '--time-to-teleport', '1800', '--time-to-teleport.ride', '-1', '--ignore-junction-blocker', '20', '--time-to-impatience', '30', '--ignore-route-errors', 'true',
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
      Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*s1pc9_$k*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
      break
    }
  }
  Start-Sleep 5
  $m = [regex]::Matches((Get-Content "$O\summary.xml" -Tail 5 -ErrorAction SilentlyContinue | Out-String), 'time="(\d+)')
  $t = if ($m.Count -gt 0) { [int]$m[$m.Count - 1].Groups[1].Value } else { 0 }
  Log "실행 $k 끝 t=$t 멈춤=$hung"
  $D = "$R\pc\results\s1pc9_$k"; New-Item -ItemType Directory -Force $D | Out-Null
  foreach ($n in 'stops.xml.gz', 'tripinfo.xml.gz', 'person_summary.xml.gz', 'edgedata.xml', 'edgedata_vdslink.xml', 'stats.xml', 'summary.xml', 'person_removed.csv', 'replan.csv', 'removed.csv', 'bus_rescue.csv', 'run.out') {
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
