# A안(04, 전용차로 340개) SUMO만 멈춤. A안-2(t69a2)는 건드리지 않음 (명령줄의 출력 폴더 runs\t69a\ 로만 골라냄)
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$p = Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'sumo*' -and $_.CommandLine -like '*\runs\t69a\*' }
$p | ForEach-Object { Invoke-CimMethod -InputObject $_ -MethodName Terminate | Out-Null }
Add-Content -Encoding utf8 "$R\pc\status\08_stop_a.txt" "$(Get-Date -Format 'MM-dd HH:mm:ss') A안 SUMO 멈춤: 프로세스 $(@($p).Count)개 (사용자 요청)"
