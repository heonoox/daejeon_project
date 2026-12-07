# 44번이 시작만 찍고 아무것도 복사 못 함 → 44번을 끄고, 무엇을 찾았는지 모두 기록하면서 다시 복사(실행 43번은 건드리지 않음). 결과: pc/results/s2g2day_live/<조각>/
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\45_live_copy_s2g2b.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
Log "시작 R=$R"
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*44_live_copy_s2g2.ps1*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Log "44번 끔 pid=$($_.ProcessId)" }
while ($true) {
  try {
    $dirs = @(Get-ChildItem -LiteralPath "$R\runs" -Directory -ErrorAction Stop | Where-Object { $_.Name -like 's2g2day_*' })
    Log "찾은 실행 폴더 $($dirs.Count)개: $(($dirs | ForEach-Object { $_.Name }) -join ',')"
    foreach ($d in $dirs) {
      $D = "$R\pc\results\s2g2day_live\$($d.Name)"; New-Item -ItemType Directory -Force $D | Out-Null
      foreach ($n in 'stops.xml.gz', 'summary.xml', 'person_removed.csv', 'replan.csv', 'removed.csv', 'bus_rescue.csv') {
        $src = Join-Path $d.FullName $n
        if (-not (Test-Path -LiteralPath $src)) { Log "$($d.Name) $n 없음"; continue }
        try {
          $i = New-Object System.IO.FileStream($src, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
          $o = New-Object System.IO.FileStream("$D\$n", [System.IO.FileMode]::Create, [System.IO.FileAccess]::Write)
          $i.CopyTo($o); $len = $o.Length; $i.Close(); $o.Close()
          Log "$($d.Name) $n $([int]($len/1KB))KB"
        } catch { Log "$($d.Name) $n 실패: $($_.Exception.Message)" }
      }
    }
  } catch { Log "오류: $($_.Exception.Message)" }
  $st = Get-Content "$R\pc\status\43_s2g2_day0.txt" -ErrorAction SilentlyContinue | Out-String
  if ($st -match '완료') { Log "43번 완료 -> 끝"; break }
  Start-Sleep 1800
}
