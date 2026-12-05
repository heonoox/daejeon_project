# 21번 재시작 실패 원인: s1pc5_1 의 run.err·micro.log 끝부분 올리기
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\24_err.txt"
foreach ($d in 's1pc7_0', 's1pc7_1') { foreach ($n in 'run.err', 'micro.log') {
  Add-Content -Encoding utf8 $S "==== $d $n"
  if (Test-Path "$R\runs\$d\$n") { Get-Content "$R\runs\$d\$n" -Tail 25 | Where-Object { $_ -notmatch 'emergency|collision|Teleporting vehicle|To avoid|or rebuild' } | Select-Object -Last 15 | Add-Content -Encoding utf8 $S }
} }
