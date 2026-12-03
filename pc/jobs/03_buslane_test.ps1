# 버스전용차로(시간제 07~09, 18~20시, buslane_all.add.xml) 넣고 승용차만 00~10시 + 버스 정류장 도착 기록
# 결과: pc/results/t69bl/ (stops.xml.gz, tripinfo.xml.gz, edgedata.xml, summary.xml.gz). 실패하면 SUMO 마지막 출력을 상태에 적음
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\03_buslane_test.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim()
Set-Location "$R\sumo"
$O = "$R\runs\t69bl"; New-Item -ItemType Directory -Force $O | Out-Null
$add = "bus_stops_v5.add.xml,rail_vtypes.add.xml,rail_stops.add.xml,tls_inc.add.xml,tls_fix.add.xml,tls_joined.add.xml,tls_back.add.xml,edgedata.add.xml,tls_opp.add.xml,tls_real.add.xml,buslane_all.add.xml"
Log "시작"
$t = Get-Date
& $SUMO -c s1.sumocfg --route-files "schedule_weekday_day_norr.rou.xml,cars_69low_24h.rou.xml.gz" --additional-files $add --end 36000 --output-prefix "$O\" --save-state.period 3600 --save-state.prefix st 2>&1 | Select-Object -Last 4 | Out-File -Encoding utf8 "$O\run_tail.txt"
$rc = $LASTEXITCODE
Log "종료코드 $rc, 걸린 시간 $([int]((Get-Date) - $t).TotalMinutes)분"
if ($rc -ne 0) { Log ("SUMO 마지막 출력: " + ((Get-Content "$O\run_tail.txt") -join ' / ')) }
$D = "$R\pc\results\t69bl"; New-Item -ItemType Directory -Force $D | Out-Null
foreach ($n in 'stops.xml.gz', 'tripinfo.xml.gz', 'edgedata.xml', 'stats.xml') {
  $f = Get-Item "$O\$n" -ErrorAction SilentlyContinue
  if ($f -and $f.Length -lt 95MB) { Copy-Item $f.FullName $D -Force; Log "결과 복사 $n $([int]($f.Length/1MB))MB" } elseif ($f) { Log "큰 파일 $n $([int]($f.Length/1MB))MB" }
}
Log "완료"
