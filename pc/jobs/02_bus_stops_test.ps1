# 버스 구간 점검: 승용차만(69만, 실제 신호, 순간이동 끔) 00~10시 + 버스 정류장 도착 기록(stop-output)
# 결과: pc/results/t69pc/ (stops.xml.gz, tripinfo.xml.gz, edgedata.xml, summary.xml.gz)
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\02_bus_stops_test.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim()
Set-Location "$R\sumo"
$O = "$R\runs\t69pc"; New-Item -ItemType Directory -Force $O | Out-Null
$add = "bus_stops_v5.add.xml,rail_vtypes.add.xml,rail_stops.add.xml,tls_inc.add.xml,tls_fix.add.xml,tls_joined.add.xml,tls_back.add.xml,edgedata.add.xml,tls_opp.add.xml,tls_real.add.xml"
Log "시작"
$t = Get-Date
& $SUMO -c s1.sumocfg --route-files "schedule_weekday_day_norr.rou.xml,cars_69low_24h.rou.xml.gz" --additional-files $add --end 36000 --output-prefix "$O\" --person-summary-output "" --tripinfo-output.write-unfinished false --save-state.period 3600 --save-state.prefix st 2>&1 | Select-Object -Last 3 | Out-File -Encoding utf8 "$O\run_tail.txt"
Log "종료코드 $LASTEXITCODE, 걸린 시간 $([int]((Get-Date) - $t).TotalMinutes)분"
$D = "$R\pc\results\t69pc"; New-Item -ItemType Directory -Force $D | Out-Null
foreach ($n in 'stops.xml.gz', 'tripinfo.xml.gz', 'edgedata.xml', 'stats.xml') {
  $f = Get-Item "$O\$n" -ErrorAction SilentlyContinue
  if ($f -and $f.Length -lt 95MB) { Copy-Item $f.FullName $D -Force; Log "결과 복사 $n $([int]($f.Length/1MB))MB" } elseif ($f) { Log "큰 파일 $n $([int]($f.Length/1MB))MB" }
}
if (Test-Path "$O\summary.xml") { $py = (Get-Command python).Source; & $py -c "import gzip,shutil;shutil.copyfileobj(open(r'$O\summary.xml','rb'),gzip.open(r'$D\summary.xml.gz','wb'))" }
Log "완료"
