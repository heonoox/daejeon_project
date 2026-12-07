# 43번 이어 돌리기(50번, 사용자 지시 12/7 18:30): PC 재부팅(18:09)으로 실행 2가 18:00(64,855초)에서 끊김 → 18:00 저장본에서 이어서 25시까지
#  18:00에 실행 안에 있던 승객 49,412명을 다시 넣음(pc/s2/persons_lost18_s2g2.rou.xml.gz, 출발 18:00:01): 버스·트램 957대 차 안 인원 33,720명을 차마다 정확히 맞춤
#  (차 번호 지정해 다음 정류장에서 같은 차를 다시 탐, 모자라면 보충 승객), 정류장 대기·걷던 15,763명은 다음 탈 정류장에서 기다림. 나머지 설정은 43번과 같음(시드 804)
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\50_s2g2_resume18.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim()
$PY = Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $SUMO))))) 'python.exe'
Log "시작"
Set-Location "$R\sumo"
$env:SCHED = "$R\pc\video\schedule_s2.rou.xml"; $env:OFFS = "$R\pc\s2\stop_offsets_s2.json"; $env:FOOT = "$R\sumo\foot_paths.json"
$env:SUMO_BIN = $SUMO; $env:NOWALK = '1'; $env:PYTHONIOENCODING = 'utf-8'; $SKIP = 'pb314221'
$ST = "$R\runs\s2g2day_2\st_64800.00.xml.gz"
if (-not (Test-Path $ST)) { Log "18:00 저장본 없음 -> 끝"; exit }
$add = "bus_stops_v5.add.xml,rail_vtypes_s1.add.xml,rail_stops.add.xml,tls_inc.add.xml,tls_fix.add.xml,tls_joined.add.xml,tls_back.add.xml,edgedata.add.xml,tls_opp.add.xml,tls_real.add.xml,buslane_safe.add.xml,edgedata_vdslink.add.xml"
$rou = "$R\pc\video\schedule_s2.rou.xml,cars_69low_24h.rou.xml.gz,$R\pc\s2\persons_s2g2_v5t.rou.xml.gz,$R\pc\s2\persons_lost18_s2g2.rou.xml.gz"
$seed = 804
for ($k = 3; $k -le 13; $k++) {
  $O = "$R\runs\s2g2day_$k"; New-Item -ItemType Directory -Force $O | Out-Null
  $env:SKIP = $SKIP
  Log "실행 $k state=$ST seed=$seed"
  if ($k -gt 3) { $rou = $rou -replace ',[^,]*persons_lost18_s2g2.rou.xml.gz', '' }
  $a = @("$R\pc\replan_traci.py", $O, '1800', '--', '-n', 'net.xml.gz', '--route-files', $rou,
    '--additional-files', $add, '--begin', '0', '--end', '90000', '--seed', "$seed", '--output-prefix', "$O\", '--log', 'micro.log', '--no-step-log', 'true',
    '--time-to-teleport', '1800', '--time-to-teleport.ride', '-1', '--ignore-junction-blocker', '20', '--time-to-impatience', '30', '--ignore-route-errors', 'true',
    '--collision.action', 'warn', '--pedestrian.model', 'nonInteracting',
    '--summary-output', 'summary.xml', '--tripinfo-output', 'tripinfo.xml.gz', '--tripinfo-output.write-unfinished', 'true',
    '--person-summary-output', 'person_summary.xml.gz', '--stop-output', 'stops.xml.gz', '--statistic-output', 'stats.xml',
    '--save-state.period', '1800', '--save-state.period.keep', '6', '--save-state.prefix', 'st',
    '--device.rerouting.probability', '0.5', '--device.rerouting.period', '300', '--device.rerouting.adaptation-steps', '18', '--device.rerouting.threads', '3')
  if ($ST) { $a += @('--load-state', $ST) }
  $proc = Start-Process -FilePath $PY -ArgumentList ($a | ForEach-Object { if ($_ -match '\s') { "`"$_`"" } else { $_ } }) -NoNewWindow -PassThru -RedirectStandardOutput "$O\run.out" -RedirectStandardError "$O\run.err"

  if ($k -eq 3) {   # 다시 넣은 승객이 실렸는지: 18:00:02 승객 집계
    for ($w = 0; $w -lt 30; $w++) {
      Start-Sleep 20
      $line = & $PY -c "import gzip,sys`ntry:`n  for l in gzip.open(sys.argv[1],'rt'):`n    if '64802.00' in l: print(l.strip()); break`nexcept Exception: pass" "$O\person_summary.xml.gz"
      if ($line) { Log "18:00:02 승객 집계: $line"; break }
    }
  }
  $lastT = -1; $lastChange = Get-Date; $hung = $false
  while (-not $proc.HasExited) {
    Start-Sleep 60
    $m = [regex]::Matches((Get-Content "$O\summary.xml" -Tail 3 -ErrorAction SilentlyContinue | Out-String), 'time="(\d+)')
    $tt = if ($m.Count -gt 0) { [int]$m[$m.Count - 1].Groups[1].Value } else { -1 }
    if ($tt -ne $lastT) { $lastT = $tt; $lastChange = Get-Date }
    elseif (((Get-Date) - $lastChange).TotalMinutes -ge 10 -and $tt -gt 0) {
      Log "실행 $k 시뮬레이션 시간 $tt 에서 10분째 멈춤 -> 끄고 다시"; $hung = $true
      Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*s2g2day_$k*" } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
      break
    }
  }
  Start-Sleep 5
  $m = [regex]::Matches((Get-Content "$O\summary.xml" -Tail 5 -ErrorAction SilentlyContinue | Out-String), 'time="(\d+)')
  $t = if ($m.Count -gt 0) { [int]$m[$m.Count - 1].Groups[1].Value } else { 0 }
  Log "실행 $k 끝 t=$t 멈춤=$hung $((Get-Content "$O\run.err" -Tail 2 -ErrorAction SilentlyContinue) -join ' ')"
  $D = "$R\pc\results\s2g2day_$k"; New-Item -ItemType Directory -Force $D | Out-Null
  foreach ($n in 'stops.xml.gz', 'tripinfo.xml.gz', 'person_summary.xml.gz', 'edgedata.xml', 'edgedata_vdslink.xml', 'stats.xml', 'summary.xml', 'person_removed.csv', 'replan.csv', 'removed.csv', 'bus_rescue.csv', 'run.out') {
    $f = Get-Item "$O\$n" -ErrorAction SilentlyContinue
    if (-not $f) { continue }
    if ($f.Length -lt 90MB) { Copy-Item $f.FullName $D -Force; Log "결과 복사 $n $([int]($f.Length/1MB))MB" }
    else {
      $in = [System.IO.File]::OpenRead($f.FullName); $buf = New-Object byte[] (45MB); $j = 0
      while (($nn = $in.Read($buf, 0, $buf.Length)) -gt 0) { $o2 = [System.IO.File]::Create(("$D\$n.part{0:D2}" -f $j)); $o2.Write($buf, 0, $nn); $o2.Close(); $j++ }
      $in.Close(); Log "결과 조각 $n $([int]($f.Length/1MB))MB -> $j 조각"
    }
  }
  if ($t -ge 89900) { Log "완료"; break }
  $rows = Import-Csv "$O\replan.csv" -ErrorAction SilentlyContinue | Where-Object { [double]$_.time -ge $t - 600 } | ForEach-Object { $_.person }
  $SKIP = (@($SKIP -split ',') + $rows | Where-Object { $_ } | Sort-Object -Unique) -join ','
  $last = Get-ChildItem "$O\st_*.xml.gz" -ErrorAction SilentlyContinue | Sort-Object { [double]($_.BaseName -replace 'st_|\.00\.xml', '') } | Select-Object -Last 1
  if ($last) { $ST = $last.FullName }
  $seed++
}
