# ② 녹화 다시 2(29번은 차가 너무 크게 그려짐: 일정 크기 끄고 실제 크기 x6, 승용차 옅게)
# 영상 만들기에 파이썬 패키지 pillow·imageio·imageio-ffmpeg를 설치함(SUMO 파이썬 환경에만)
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\30_video_s2c.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim(); $GUI = Join-Path (Split-Path -Parent $SUMO) 'sumo-gui.exe'
$PY = Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $SUMO))))) 'python.exe'
Log "시작 gui=$GUI exists=$(Test-Path $GUI)"


Set-Location "$R\sumo"
& $PY "$R\pc\video\record_s2.py" $R $GUI 2>&1 | Out-File -Append -Encoding utf8 $S
Log "끝"
