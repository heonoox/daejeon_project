# 시나리오 ① 24시간 새 규칙판: 클라우드 06:00 저장본(sumo/st_s1_0600.xml.gz)부터. 순간이동 30분(승용차는 3분 갇히면 뺌, 버스는 정체 속에서 기다림)
# 시작 전에 12_s1_pc(예전 규칙) 작업과 그 SUMO를 멈춤
#  승용차 69만 + 실제 신호 + 안전판 버스전용차로 + 노약자 0.7m/s 승객(v5t) + 30분 기다린 승객 재탐색 + 3분 갇힌 승용차 제거 + 버스 구하기(양보·차로변경, pc/replan_traci.py, TraCI)
#  SUMO가 중간에 죽으면 직전 10분 안에 재탐색한 승객을 SKIP에 더하고 마지막 저장본에서 다시(최대 8번). 결과: pc/results/s1pc/
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\14_s1_pc2.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim()
$PY = Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $SUMO))))) 'python.exe'
Log "시작 python=$PY"
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*12_s1_pc.ps1*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Log "예전 작업 멈춤 pid=$($_.ProcessId)" }
Start-Sleep 3
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*replan_traci.py*s1pc_*' -or $_.CommandLine -like '*s1pc_*sumo*' -or ($_.Name -eq 'sumo.exe' -and $_.CommandLine -like '*s1pc_*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Log "예전 SUMO/파이썬 멈춤 pid=$($_.ProcessId)" }
Start-Sleep 5
Log ((& $PY -m pip install -q traci==1.28.0 sumolib==1.28.0 2>&1 | Select-Object -Last 2) -join ' ')
Set-Location "$R\sumo"
if (-not (Test-Path cars_69low_24h.rou.xml.gz)) { cmd /c "copy /b cars_69low_24h.rou.xml.gz.part00+cars_69low_24h.rou.xml.gz.part01 cars_69low_24h.rou.xml.gz" | Out-Null }
$env:SCHED = "$R\sumo\schedule_weekday_day_norr_cap57.rou.xml"; $env:OFFS = "$R\sumo\stop_offsets.json"; $env:FOOT = "$R\sumo\foot_paths.json"
$env:SUMO_BIN = $SUMO; $env:PYTHONIOENCODING = 'utf-8'; $SKIP = 'pb314221'
$ST = "$R\sumo\st_s1_0600.xml.gz"
$add = "bus_stops_v5.add.xml,rail_vtypes_s1.add.xml,rail_stops.add.xml,tls_inc.add.xml,tls_fix.add.xml,tls_joined.add.xml,tls_back.add.xml,edgedata.add.xml,tls_opp.add.xml,tls_real.add.xml,buslane_safe.add.xml,edgedata_vdslink.add.xml"
for ($k = 0; $k -le 8; $k++) {
  $O = "$R\runs\s1pc2_$k"; New-Item -ItemType Directory -Force $O | Out-Null
  $env:SKIP = $SKIP
  Log "실행 $k state=$ST SKIP=$SKIP"
  $a = @('-n', 'net.xml.gz', '--route-files', 'schedule_weekday_day_norr_cap57.rou.xml,cars_69low_24h.rou.xml.gz,persons_s1_eldmodel_v5t.rou.xml.gz',
    '--additional-files', $add, '--begin', '0', '--end', '90000', '--load-state', $ST, '--output-prefix', "$O\", '--log', 'micro.log', '--no-step-log', 'true',
    '--time-to-teleport', '1800', '--time-to-teleport.ride', '3600', '--ignore-junction-blocker', '20', '--time-to-impatience', '30', '--ignore-route-errors', 'true',
    '--collision.action', 'warn', '--pedestrian.model', 'nonInteracting',
    '--summary-output', 'summary.xml', '--tripinfo-output', 'tripinfo.xml.gz', '--tripinfo-output.write-unfinished', 'true',
    '--person-summary-output', 'person_summary.xml.gz', '--stop-output', 'stops.xml.gz', '--statistic-output', 'stats.xml',
    '--save-state.period', '1800', '--save-state.period.keep', '6', '--save-state.prefix', 'st',
    '--device.rerouting.probability', '0.5', '--device.rerouting.period', '300', '--device.rerouting.adaptation-steps', '18', '--device.rerouting.threads', '3')
  & $PY "$R\pc\replan_traci.py" $O 1800 -- @a *> "$O\run.out"
  $m = [regex]::Matches((Get-Content "$O\summary.xml" -Tail 5 -ErrorAction SilentlyContinue | Out-String), 'time="(\d+)')
  $t = if ($m.Count -gt 0) { [int]$m[$m.Count - 1].Groups[1].Value } else { 0 }
  Log "실행 $k 끝 t=$t"
  $D = "$R\pc\results\s1pc2_$k"; New-Item -ItemType Directory -Force $D | Out-Null
  foreach ($n in 'stops.xml.gz', 'tripinfo.xml.gz', 'person_summary.xml.gz', 'edgedata.xml', 'edgedata_vdslink.xml', 'stats.xml', 'summary.xml', 'replan.csv', 'removed.csv', 'run.out') {
    $f = Get-Item "$O\$n" -ErrorAction SilentlyContinue
    if (-not $f) { continue }
    if ($f.Length -lt 90MB) { Copy-Item $f.FullName $D -Force }
    else { $b = [IO.File]::ReadAllBytes($f.FullName); $i = 0; for ($p = 0; $p -lt $b.Length; $p += 80MB) { $c = [Math]::Min(80MB, $b.Length - $p); [IO.File]::WriteAllBytes("$D\$n.part$('{0:D2}' -f $i)", $b[$p..($p + $c - 1)]); $i++ } }
    Log "결과 복사 $n $([int]($f.Length/1MB))MB"
  }
  if ($t -ge 89900) { Log "완료"; break }
  $rows = Import-Csv "$O\replan.csv" -ErrorAction SilentlyContinue | Where-Object { [double]$_.time -ge $t - 600 } | ForEach-Object { $_.person }
  $SKIP = (@($SKIP -split ',') + $rows | Where-Object { $_ } | Sort-Object -Unique) -join ','
  $last = Get-ChildItem "$O\st_*.xml.gz" | Sort-Object { [double]($_.BaseName -replace 'st_|\.00\.xml', '') } | Select-Object -Last 1
  if (-not $last) { Log "저장본 없음, 멈춤"; break }
  $ST = $last.FullName
}
