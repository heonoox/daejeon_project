# 45번 오류 원인: PowerShell은 변수 이름 대소문자를 안 가려 $D(복사할 곳)가 $d(실행 폴더)를 덮어씀(41·44번도 같은 이유로 못 올림) → 이름 바꿈. 45번을 끄고 다시 복사(실행 43번은 건드리지 않음)
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\46_live_copy_s2g2c.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
Log "시작 R=$R"
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*45_live_copy_s2g2b.ps1*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Log "45번 끔 pid=$($_.ProcessId)" }
while ($true) {
  try {
    $dirs = @(Get-ChildItem -LiteralPath "$R\runs" -Directory -ErrorAction Stop | Where-Object { $_.Name -like 's2g2day_*' })
    Log "찾은 실행 폴더 $($dirs.Count)개: $(($dirs | ForEach-Object { $_.Name }) -join ',')"
    foreach ($d in $dirs) {
      $dst = "$R\pc\results\s2g2day_live\$($d.Name)"; New-Item -ItemType Directory -Force $dst | Out-Null
      foreach ($n in 'stops.xml.gz', 'summary.xml', 'person_removed.csv', 'replan.csv', 'removed.csv', 'bus_rescue.csv') {
        $src = Join-Path $d.FullName $n
        if (-not (Test-Path -LiteralPath $src)) { Log "$($d.Name) $n 없음"; continue }
        try {
          $i = New-Object System.IO.FileStream($src, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
          $o = New-Object System.IO.FileStream("$dst\$n", [System.IO.FileMode]::Create, [System.IO.FileAccess]::Write)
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
