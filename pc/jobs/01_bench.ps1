# 속도 비교: 클라우드와 같은 08:30 저장 시점(sumo/results/t69r_b/st_30600)에서 승용차만 20분(30600~31800초) 실행 -> pc/status/01_bench.txt
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\01_bench.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'HH:mm:ss') $m" }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim()
Set-Location "$R\sumo"
$O = "$R\runs\bench"; New-Item -ItemType Directory -Force $O | Out-Null
$add = "bus_stops_v5.add.xml,rail_vtypes.add.xml,rail_stops.add.xml,tls_inc.add.xml,tls_fix.add.xml,tls_joined.add.xml,tls_back.add.xml,edgedata.add.xml,tls_opp.add.xml,tls_real.add.xml"
Log "시작"
$t = Get-Date
$o = & $SUMO -c s1.sumocfg --route-files "schedule_weekday_day_norr.rou.xml,cars_69low_24h.rou.xml.gz" --additional-files $add --load-state "results\t69r_b\st_30600.00.xml.gz" --end 31800 --device.rerouting.threads 3 --output-prefix "$O\" --tripinfo-output.write-unfinished false --person-summary-output "" --stop-output "" 2>&1 | Select-Object -Last 3 | Out-String
$w = [int]((Get-Date) - $t).TotalSeconds
Log "종료코드 $LASTEXITCODE, 걸린 시간 $w 초 (도로망 읽기 포함) $o"
Log "summary 마지막: $(Get-Content "$O\summary.xml" -Tail 2)"
Log "완료"
