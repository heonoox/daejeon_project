# 50번 확인(읽기만): 다시 넣은 승객이 실렸는지 person_summary(18:00:02, 18:00:10, 마지막 줄)를 읽어 기록. 실행은 건드리지 않음
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\51_check_persons18.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim()
$PY = Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $SUMO))))) 'python.exe'
Log "시작"
$src = "$R\runs\s2g2day_3\person_summary.xml.gz"; $tmp = "$env:TEMP\ps3.xml.gz"
try {
  $i = New-Object System.IO.FileStream($src, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite); $o = [System.IO.File]::Create($tmp); $i.CopyTo($o); $i.Close(); $o.Close()
  $out = & $PY -c "import gzip,sys`nlast=''`ntry:`n  for l in gzip.open(sys.argv[1],'rt'):`n    if '<step' in l:`n      last=l.strip()`n      if any(k in l for k in ('64801.00','64802.00','64810.00','64860.00')): print(last)`nexcept Exception as e: pass`nprint('LAST', last)" $tmp
  $out | ForEach-Object { Log $_ }
} catch { Log "실패: $($_.Exception.Message)" }
Log "끝"
