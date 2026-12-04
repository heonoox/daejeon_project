# 06:00~08:00 구간(runs\s1pc2_0, 14번 작업을 16번이 멈춰서 결과가 안 올라감) 결과를 pc/results/s1pc2_0 에 올림
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\17_upload_s1pc2.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$O = "$R\runs\s1pc2_0"; $D = "$R\pc\results\s1pc2_0"; New-Item -ItemType Directory -Force $D | Out-Null
foreach ($n in 'stops.xml.gz', 'tripinfo.xml.gz', 'person_summary.xml.gz', 'edgedata.xml', 'edgedata_vdslink.xml', 'stats.xml', 'summary.xml', 'replan.csv', 'removed.csv', 'bus_rescue.csv', 'run.out', 'micro.log') {
  $f = Get-Item "$O\$n" -ErrorAction SilentlyContinue
  if (-not $f) { Log "없음 $n"; continue }
  if ($f.Length -lt 90MB) { Copy-Item $f.FullName $D -Force; Log "복사 $n $([int]($f.Length/1MB))MB" } else { Log "큼 $n $([int]($f.Length/1MB))MB" }
}
Log "끝"
