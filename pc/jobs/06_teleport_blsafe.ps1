# A안-3 시험: 승용차 69만 + 실제 신호 + 버스전용차로(안전판: 승용차 길을 끊지 않는 구간만) + 오래 멈춘 차만 앞으로 옮김(5분, 차는 없어지지 않음) 00~10시
# 결과: pc/results/t69a3/ (stops.xml.gz, tripinfo.xml.gz, edgedata.xml, stats.xml), 상태에 옮겨진 차 수
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\06_teleport_blsafe.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim()
Set-Location "$R\sumo"
$O = "$R\runs\t69a3"; New-Item -ItemType Directory -Force $O | Out-Null
$add = "bus_stops_v5.add.xml,rail_vtypes.add.xml,rail_stops.add.xml,tls_inc.add.xml,tls_fix.add.xml,tls_joined.add.xml,tls_back.add.xml,edgedata.add.xml,tls_opp.add.xml,tls_real.add.xml,buslane_safe.add.xml"
# PC 부담을 줄이려고 A안(04)이 끝나거나 멈출 때까지 기다렸다가 시작
while (-not (Select-String -Path "$R\pc\status\04_teleport_test.txt" -Pattern "완료" -Quiet -ErrorAction SilentlyContinue)) { Start-Sleep 60 }
Log "시작"
$t = Get-Date
& $SUMO -c s1.sumocfg --route-files "schedule_weekday_day_norr.rou.xml,cars_69low_24h.rou.xml.gz" --additional-files $add --time-to-teleport 300 --end 36000 --output-prefix "$O\" --save-state.period 3600 --save-state.prefix st 2>&1 | Select-Object -Last 6 | Out-File -Encoding utf8 "$O\run_tail.txt"
$rc = $LASTEXITCODE
Log "종료코드 $rc, 걸린 시간 $([int]((Get-Date) - $t).TotalMinutes)분"
Log ("SUMO 마지막 출력: " + ((Get-Content "$O\run_tail.txt") -join ' / '))
Log ("옮겨진 차: " + ((Select-String -Path "$O\micro.log" -Pattern 'Teleports:' | Select-Object -Last 1).Line))
$D = "$R\pc\results\t69a3"; New-Item -ItemType Directory -Force $D | Out-Null
foreach ($n in 'stops.xml.gz', 'tripinfo.xml.gz', 'edgedata.xml', 'stats.xml') {
  $f = Get-Item "$O\$n" -ErrorAction SilentlyContinue
  if ($f -and $f.Length -lt 95MB) { Copy-Item $f.FullName $D -Force; Log "결과 복사 $n $([int]($f.Length/1MB))MB" } elseif ($f) { Log "큰 파일 $n $([int]($f.Length/1MB))MB" }
}
Log "완료"
