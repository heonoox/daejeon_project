# 34번(② 15:00부터, 17:36에 멈춤) 기록을 GitHub로 복사만 함(실행 중인 35번은 건드리지 않음): 정류장·승객·재탐색·뺀 승객 기록, 저장본 목록과 마지막 저장본
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\38_copy_s2pcc.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$O = "$R\runs\s2pcc_0"; $D = "$R\pc\results\s2pcc_0"; New-Item -ItemType Directory -Force $D | Out-Null
Log "시작"
Get-ChildItem "$O" | ForEach-Object { Log "파일 $($_.Name) $([int]($_.Length/1KB))KB $($_.LastWriteTime.ToString('HH:mm:ss'))" }
$last = Get-ChildItem "$O\st_*.xml.gz" -ErrorAction SilentlyContinue | Sort-Object { [double]($_.BaseName -replace 'st_|\.00\.xml', '') } | Select-Object -Last 1
$names = @('stops.xml.gz', 'tripinfo.xml.gz', 'person_summary.xml.gz', 'summary.xml', 'person_removed.csv', 'replan.csv', 'removed.csv', 'bus_rescue.csv', 'run.out', 'run.err', 'stats.xml')
if ($last) { $names += $last.Name }
foreach ($n in $names) {
  $f = Get-Item "$O\$n" -ErrorAction SilentlyContinue
  if (-not $f) { continue }
  if ($f.Length -lt 90MB) { Copy-Item $f.FullName $D -Force; Log "복사 $n $([int]($f.Length/1MB))MB" }
  else {
    $in = [System.IO.File]::OpenRead($f.FullName); $buf = New-Object byte[] (45MB); $j = 0
    while (($nn = $in.Read($buf, 0, $buf.Length)) -gt 0) { $o2 = [System.IO.File]::Create(("$D\$n.part{0:D2}" -f $j)); $o2.Write($buf, 0, $nn); $o2.Close(); $j++ }
    $in.Close(); Log "조각 $n $([int]($f.Length/1MB))MB -> $j"
  }
}
Log "끝"
