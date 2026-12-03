# 06_teleport_blsafe(A안-3)는 클라우드에서 돌리기로 해서 PC에서 기다리던 작업을 취소
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$p = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*06_teleport_blsafe*' }
$p | ForEach-Object { Invoke-CimMethod -InputObject $_ -MethodName Terminate | Out-Null }
Add-Content -Encoding utf8 "$R\pc\status\07_cancel_06.txt" "$(Get-Date -Format 'MM-dd HH:mm:ss') 06 작업 취소: 프로세스 $(@($p).Count)개 종료"
Add-Content -Encoding utf8 "$R\pc\status\06_teleport_blsafe.txt" "$(Get-Date -Format 'MM-dd HH:mm:ss') 취소됨(클라우드에서 실행) 완료"
