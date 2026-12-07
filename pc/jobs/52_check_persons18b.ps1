# 50번 확인 2(읽기만): person_summary가 아직 디스크에 안 써져서, 바로 써지는 replan.csv·person_removed.csv·run.err에 다시 넣은 승객(~18, fill18_)이 나오는지 셈
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\52_check_persons18b.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
Log "시작"
$O = "$R\runs\s2g2day_3"
foreach ($n in 'replan.csv', 'person_removed.csv', 'run.err', 'run.out') {
  $f = "$O\$n"
  if (-not (Test-Path $f)) { Log "$n 없음"; continue }
  try {
    $i = New-Object System.IO.FileStream($f, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
    $rd = New-Object System.IO.StreamReader($i); $t = $rd.ReadToEnd(); $rd.Close()
    $all = ($t -split "`n").Count; $r18 = ([regex]::Matches($t, '~18')).Count; $f18 = ([regex]::Matches($t, 'fill18_')).Count
    Log "$n 줄 $all / ~18 나옴 $r18 / fill18_ 나옴 $f18"
    if ($n -eq 'run.err') { ($t -split "`n" | Where-Object { $_ -match '~18|fill18_|rror' } | Select-Object -First 5) | ForEach-Object { Log "  $($_.Substring(0, [Math]::Min(250, $_.Length)))" } }
    if ($n -eq 'run.out') { ($t -split "`n" | Select-Object -Last 4) | ForEach-Object { Log "  $_" } }
  } catch { Log "$n 실패: $($_.Exception.Message)" }
}
Log "끝"
