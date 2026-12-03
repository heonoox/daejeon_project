# VDS 링크 속도 시험: A안-3 설정(69만 + 실제 신호 + 안전판 버스전용차로 + 5분 옮기기) + VDS 링크 묶음 기록(edgedata_vdslink)
# A안-2 저장 시점 06:00(runs\t69a2\st_21600)부터 09:30까지. A안-2가 끝난 뒤 시작. 결과: pc/results/t69link/
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\09_vdslink_test.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
while (-not (Select-String -Path "$R\pc\status\05_teleport_nobl.txt" -Pattern "완료" -Quiet -ErrorAction SilentlyContinue)) { Start-Sleep 60 }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim()
Set-Location "$R\sumo"
$O = "$R\runs\t69link"; New-Item -ItemType Directory -Force $O | Out-Null
$add = "bus_stops_v5.add.xml,rail_vtypes.add.xml,rail_stops.add.xml,tls_inc.add.xml,tls_fix.add.xml,tls_joined.add.xml,tls_back.add.xml,edgedata.add.xml,tls_opp.add.xml,tls_real.add.xml,buslane_safe.add.xml,edgedata_vdslink.add.xml"
Log "시작"
$t = Get-Date
& $SUMO -c s1.sumocfg --route-files "schedule_weekday_day_norr.rou.xml,cars_69low_24h.rou.xml.gz" --additional-files $add --load-state "$R\runs\t69a2\st_21600.00.xml.gz" --time-to-teleport 300 --end 34200 --output-prefix "$O\" 2>&1 | Select-Object -Last 4 | Out-File -Encoding utf8 "$O\run_tail.txt"
$rc = $LASTEXITCODE
Log "종료코드 $rc, 걸린 시간 $([int]((Get-Date) - $t).TotalMinutes)분"
if ($rc -ne 0) { Log ("SUMO 마지막 출력: " + ((Get-Content "$O\run_tail.txt") -join ' / ')) }
$D = "$R\pc\results\t69link"; New-Item -ItemType Directory -Force $D | Out-Null
foreach ($n in 'edgedata_vdslink.xml', 'edgedata.xml', 'stops.xml.gz', 'tripinfo.xml.gz') {
  $f = Get-Item "$O\$n" -ErrorAction SilentlyContinue
  if ($f -and $f.Length -lt 95MB) { Copy-Item $f.FullName $D -Force; Log "결과 복사 $n $([int]($f.Length/1MB))MB" } elseif ($f) { Log "큰 파일 $n $([int]($f.Length/1MB))MB" }
}
Log "완료"
