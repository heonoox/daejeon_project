# 처음 한 번: Python·SUMO 1.28 설치, 승용차 파일 합치기, 15분짜리 시험 실행 -> 결과는 pc/status/00_setup.txt
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\00_setup.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'HH:mm:ss') $m" }
Log "시작 CPU=$((Get-CimInstance Win32_Processor).Name) RAM=$([math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB))GB"
function FindPy {
  foreach ($c in 'py', 'python') {
    $cmd = Get-Command $c -ErrorAction SilentlyContinue
    if ($cmd -and $cmd.Source -notlike '*WindowsApps*') {
      if ($c -eq 'py') { $e = & py -3 -c "import sys;print(sys.executable)" 2>$null } else { $e = & python -c "import sys;print(sys.executable)" 2>$null }
      if ($e) { return "$e".Trim() }
    }
  }
  $p = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
  if (Test-Path $p) { return $p }
  return $null
}
$py = FindPy
if (-not $py) {
  Log "Python 없음 -> winget으로 설치"
  Log (winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements 2>&1 | Out-String)
  $py = FindPy
}
if (-not $py) { Log "실패: Python을 찾지 못함"; exit 1 }
Log "python $py $(& $py --version 2>&1)"
Log (& $py -m pip install eclipse-sumo==1.28.0 2>&1 | Select-Object -Last 2 | Out-String)
$SH = "$(& $py -c "import sumo;print(sumo.SUMO_HOME)")".Trim()
$SUMO = "$SH\bin\sumo.exe"
Set-Content -Encoding ascii "$R\runs\sumo_exe.txt" $SUMO
Log "sumo: $SUMO / $(& $SUMO --version 2>&1 | Select-Object -First 1)"
Set-Location "$R\sumo"
if (-not (Test-Path cars_69low_24h.rou.xml.gz)) { cmd /c "copy /b cars_69low_24h.rou.xml.gz.part00+cars_69low_24h.rou.xml.gz.part01 cars_69low_24h.rou.xml.gz" | Out-Null }
Log "승용차 파일 $((Get-Item cars_69low_24h.rou.xml.gz).Length) bytes (맞으면 127944773)"
New-Item -ItemType Directory -Force "$R\runs\smoke" | Out-Null
$t = Get-Date
$o = & $SUMO -c s1.sumocfg --end 900 --output-prefix "$R\runs\smoke\" 2>&1 | Select-Object -Last 5 | Out-String
Log "시험 실행(0~15분) 종료코드 $LASTEXITCODE, $([int]((Get-Date) - $t).TotalSeconds)초 $o"
Log "완료"
