# PC 재부팅(12/7 18:08쯤)으로 43번 실행 2(s2g2day_2)가 끊김 → 그 결과를 올림(18:00 재주입 계산용). 실행은 하지 않음
#  tripinfo는 45MB 조각으로. 18:00 저장본(st_64800)이 있는지도 기록
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\49_s2g2_run2_results.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
Log "시작"
try { $os = Get-CimInstance Win32_OperatingSystem; Log "마지막 부팅: $($os.LastBootUpTime)" } catch {}
$O = "$R\runs\s2g2day_2"; $dst = "$R\pc\results\s2g2day_2"; New-Item -ItemType Directory -Force $dst | Out-Null
Get-ChildItem "$O\st_*.xml.gz" | ForEach-Object { Log "저장본 $($_.Name) $([int]($_.Length/1MB))MB" }
foreach ($n in 'stops.xml.gz', 'tripinfo.xml.gz', 'person_summary.xml.gz', 'summary.xml', 'person_removed.csv', 'replan.csv', 'removed.csv', 'bus_rescue.csv', 'run.out', 'stats.xml') {
  $f = Get-Item "$O\$n" -ErrorAction SilentlyContinue
  if (-not $f) { Log "$n 없음"; continue }
  if ($f.Length -lt 90MB) { Copy-Item $f.FullName $dst -Force; Log "복사 $n $([int]($f.Length/1MB))MB" }
  else {
    $in = [System.IO.File]::OpenRead($f.FullName); $buf = New-Object byte[] (45MB); $j = 0
    while (($nn = $in.Read($buf, 0, $buf.Length)) -gt 0) { $o2 = [System.IO.File]::Create(("$dst\$n.part{0:D2}" -f $j)); $o2.Write($buf, 0, $nn); $o2.Close(); $j++ }
    $in.Close(); Log "조각 $n $([int]($f.Length/1MB))MB -> $j 조각"
  }
}
Log "끝"
