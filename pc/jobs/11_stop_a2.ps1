# A안-2(05, 전용차로 없음) SUMO 멈춤 (사용자 요청). 출력 폴더 runs\t69a2\ 로만 골라냄
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$p = Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'sumo*' -and $_.CommandLine -like '*\runs\t69a2\*' }
$p | ForEach-Object { Invoke-CimMethod -InputObject $_ -MethodName Terminate | Out-Null }
Add-Content -Encoding utf8 "$R\pc\status\11_stop_a2.txt" "$(Get-Date -Format 'MM-dd HH:mm:ss') A안-2 SUMO 멈춤: 프로세스 $(@($p).Count)개 (사용자 요청)"
