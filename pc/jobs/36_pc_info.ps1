# PC 사양·지금 사용량 확인(SUMO 두 개 동시 실행 가능 여부). 실행 중인 작업은 건드리지 않음
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\36_pc_info.txt"
$os = Get-CimInstance Win32_OperatingSystem; $cpu = Get-CimInstance Win32_Processor
$o = @("메모리 전체 $([int]($os.TotalVisibleMemorySize/1MB)) GB, 남음 $([int]($os.FreePhysicalMemory/1MB)) GB",
       "CPU $($cpu.Name) 코어 $($cpu.NumberOfCores) 스레드 $($cpu.NumberOfLogicalProcessors) 사용률 $($cpu.LoadPercentage)%")
$o += Get-Process sumo, python -ErrorAction SilentlyContinue | ForEach-Object { "$($_.Name) pid=$($_.Id) 메모리 $([int]($_.WorkingSet64/1MB)) MB" }
$o | Set-Content -Encoding utf8 $S
