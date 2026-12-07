# 43번(② 일반 승객 지선+트램) 실행 중 기록을 30분마다 복사만 함(실행은 건드리지 않음): 시간대별로 40번(②)과 비교하려고. 결과: pc/results/s2g2day_live/<조각>/
#  41번은 Copy-Item이 SUMO가 쓰는 중인 파일을 못 열어 아무것도 못 올렸음 → 쓰기 중인 파일도 읽는 방식(FileShare.ReadWrite)으로 복사
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\44_live_copy_s2g2.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
function CopyShared($src, $dst) {
  $i = [System.IO.File]::Open($src, 'Open', 'Read', 'ReadWrite'); $o = [System.IO.File]::Create($dst)
  try { $i.CopyTo($o) } finally { $i.Close(); $o.Close() }
}
Log "시작"
while ($true) {
  foreach ($d in (Get-ChildItem "$R\runs" -Directory | Where-Object { $_.Name -like 's2g2day_*' })) {
    $D = "$R\pc\results\s2g2day_live\$($d.Name)"; New-Item -ItemType Directory -Force $D | Out-Null
    foreach ($n in 'stops.xml.gz', 'summary.xml', 'person_removed.csv', 'replan.csv', 'removed.csv', 'bus_rescue.csv') {
      $f = Get-Item "$($d.FullName)\$n" -ErrorAction SilentlyContinue
      if (-not $f -or $f.Length -ge 90MB) { continue }
      try { CopyShared $f.FullName "$D\$n"; $ok = "$n $([int]($f.Length/1KB))KB" } catch { $ok = "$n 실패 $($_.Exception.Message)" }
      Log "$($d.Name) $ok"
    }
  }
  $st = Get-Content "$R\pc\status\43_s2g2_day0.txt" -ErrorAction SilentlyContinue | Out-String
  if ($st -match '완료') { Log "43번 완료 -> 끝"; break }
  Start-Sleep 1800
}
