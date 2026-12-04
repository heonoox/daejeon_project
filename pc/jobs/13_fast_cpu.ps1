# PC에서 SUMO를 빠른 코어(P코어)에서 높은 우선순위로 돌게 함: i7-14700K는 P코어 8개(논리 0~15)+E코어 12개.
# 창 없이 뒤에서 도는 SUMO를 윈도우가 느린 E코어로 보낼 수 있어서, 1분마다 sumo·python 프로세스에 우선순위 높음 + P코어 고정을 다시 걸어 줌(재시작해도 적용). 전원 옵션은 고성능으로.
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\13_fast_cpu.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
Log "시작 논리코어=$([Environment]::ProcessorCount)"
Log ("전원: " + ((powercfg /setactive SCHEME_MIN 2>&1) -join ' ') + " / " + ((powercfg /getactivescheme 2>&1) -join ' '))
$mask = [IntPtr]0xFFFF
$done = @{}
for ($i = 0; $i -lt 2880; $i++) {
  foreach ($p in (Get-Process sumo, python -ErrorAction SilentlyContinue)) {
    try {
      if ($p.PriorityClass -ne 'High') { $p.PriorityClass = 'High' }
      if ($p.ProcessorAffinity -ne $mask) { $p.ProcessorAffinity = $mask }
      if (-not $done.ContainsKey($p.Id)) { $done[$p.Id] = 1; Log "적용 $($p.ProcessName) pid=$($p.Id) 우선순위=$($p.PriorityClass) 코어=$($p.ProcessorAffinity)" }
    } catch { if (-not $done.ContainsKey("e$($p.Id)")) { $done["e$($p.Id)"] = 1; Log "실패 $($p.ProcessName) pid=$($p.Id): $($_.Exception.Message)" } }
  }
  Start-Sleep 60
}
Log "끝(48시간)"
