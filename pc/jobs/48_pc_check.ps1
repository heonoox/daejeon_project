# 사용자 확인 요청(12/7 18시): PC가 꺼졌다 켜졌는지 확인만 함(읽기만, 실행 중인 43번은 건드리지 않음)
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\48_pc_check.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
Log "시작"
try { $os = Get-CimInstance Win32_OperatingSystem; Log "마지막 부팅: $($os.LastBootUpTime) / 켜진 지 $([int]((Get-Date) - $os.LastBootUpTime).TotalHours)시간 / 남은 메모리 $([int]($os.FreePhysicalMemory/1024))MB" } catch { Log "부팅 시각 못 읽음: $($_.Exception.Message)" }
try {
  Get-WinEvent -FilterHashtable @{ LogName = 'System'; Id = 41, 1074, 6005, 6006, 6008, 42, 1, 107; StartTime = (Get-Date).AddDays(-2) } -MaxEvents 40 -ErrorAction Stop |
    ForEach-Object { Log ("이벤트 {0} id={1} {2}: {3}" -f $_.TimeCreated, $_.Id, $_.ProviderName, (($_.Message -split "`n")[0]).Trim()) }
} catch { Log "시스템 이벤트 못 읽음: $($_.Exception.Message)" }
try { Get-Process python*, sumo* -ErrorAction Stop | ForEach-Object { Log "실행 중: $($_.ProcessName) pid=$($_.Id) 시작=$($_.StartTime) 메모리=$([int]($_.WorkingSet64/1MB))MB" } } catch { Log "python/sumo 프로세스 없음" }
Log "끝"
