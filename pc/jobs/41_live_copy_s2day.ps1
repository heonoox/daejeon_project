# 40번(② 00:00부터) 실행 중 기록을 30분마다 GitHub로 복사만 함(실행은 건드리지 않음): 시간대별 기록용. 결과: pc/results/s2day_live/<조각>/
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\41_live_copy_s2day.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
Log "시작"
while ($true) {
  foreach ($d in (Get-ChildItem "$R\runs" -Directory | Where-Object { $_.Name -like 's2day_*' })) {
    $D = "$R\pc\results\s2day_live\$($d.Name)"; New-Item -ItemType Directory -Force $D | Out-Null
    foreach ($n in 'stops.xml.gz', 'person_summary.xml.gz', 'summary.xml', 'person_removed.csv', 'replan.csv', 'removed.csv', 'bus_rescue.csv', 'run.out') {
      $f = Get-Item "$($d.FullName)\$n" -ErrorAction SilentlyContinue
      if ($f -and $f.Length -lt 90MB) { Copy-Item $f.FullName $D -Force -ErrorAction SilentlyContinue }
    }
  }
  Log "복사"
  $st = Get-Content "$R\pc\status\40_s2_day0.txt" -ErrorAction SilentlyContinue | Out-String
  if ($st -match '완료') { Log "40번 완료 -> 끝"; break }
  Start-Sleep 1800
}
