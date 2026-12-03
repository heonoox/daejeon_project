# PC 작업자: 2분마다 깃허브(sumo-pc-files 브랜치)를 확인해서
#  - pc/jobs/*.ps1 중 아직 시작 안 한 작업을 실행하고
#  - runs/ 아래 SUMO 진행 상황(summary 마지막 줄, 저장 시점)을 pc/status 에 적어 올림 (15분마다 edgedata 사본은 pc/results)
# 실행: powershell -ExecutionPolicy Bypass -File C:\tram\pcrun\pc\worker.ps1    (이 창을 닫으면 작업자가 멈춤. 실행 중인 SUMO는 계속 돔)
$R = Split-Path -Parent $PSScriptRoot
Set-Location $R
New-Item -ItemType Directory -Force "$R\runs", "$R\pc\status", "$R\pc\results" | Out-Null
function G { git -c user.name="pc-worker" -c user.email="pc-worker@users.noreply.github.com" @args 2>&1 | Out-Null }
$lastRes = Get-Date '2000-01-01'
Write-Host "작업자 시작: $R  (2분마다 확인)"
while ($true) {
  G pull --rebase --autostash -q origin sumo-pc-files
  foreach ($j in (Get-ChildItem "$R\pc\jobs\*.ps1" | Sort-Object Name)) {
    $n = $j.BaseName
    if (-not (Test-Path "$R\pc\status\$n.started")) {
      Get-Date -Format s | Set-Content "$R\pc\status\$n.started"
      Start-Process powershell -NoNewWindow -ArgumentList '-ExecutionPolicy', 'Bypass', '-File', "`"$($j.FullName)`"" -RedirectStandardOutput "$R\pc\status\$n.out.txt" -RedirectStandardError "$R\pc\status\$n.err.txt"
      Write-Host "$(Get-Date -Format T) 작업 시작: $n"
    }
  }
  $res = ((Get-Date) - $lastRes).TotalMinutes -ge 15
  foreach ($d in (Get-ChildItem "$R\runs" -Directory)) {
    $f = $d.FullName
    $o = @("updated $(Get-Date -Format s)", "sumo running: $([bool](Get-Process sumo -ErrorAction SilentlyContinue))")
    if (Test-Path "$f\summary.xml") { $o += Get-Content "$f\summary.xml" -Tail 3 }
    $o += Get-ChildItem "$f\st_*" -ErrorAction SilentlyContinue | ForEach-Object { $_.Name }
    if (Test-Path "$f\micro.log") { $o += Get-Content "$f\micro.log" -Tail 2 }
    $o | Set-Content -Encoding utf8 "$R\pc\status\run_$($d.Name).txt"
    if ($res -and (Test-Path "$f\edgedata.xml")) {
      New-Item -ItemType Directory -Force "$R\pc\results\$($d.Name)" | Out-Null
      Copy-Item "$f\edgedata.xml" "$R\pc\results\$($d.Name)\edgedata.xml" -Force
    }
  }
  if ($res) { $lastRes = Get-Date }
  G add pc/status pc/results
  git diff --cached --quiet
  if ($LASTEXITCODE -ne 0) {
    G commit -qm "PC 상태 $(Get-Date -Format 'MM-dd HH:mm')"
    G pull --rebase --autostash -q origin sumo-pc-files
    G push -q origin sumo-pc-files
    Write-Host "$(Get-Date -Format T) 상태 올림"
  }
  Start-Sleep 120
}
