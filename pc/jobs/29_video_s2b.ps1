# ② 녹화 다시(28번은 차·선이 안 보임: 화면 설정 이름 고침, 선 층 위로). 결과: pc/results/video/SUMO_2_출근_0830.mp4 덮어씀
# 영상 만들기에 파이썬 패키지 pillow·imageio·imageio-ffmpeg를 설치함(SUMO 파이썬 환경에만)
$R = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$S = "$R\pc\status\29_video_s2b.txt"
function Log($m) { Add-Content -Encoding utf8 $S "$(Get-Date -Format 'MM-dd HH:mm:ss') $m" }
$SUMO = (Get-Content "$R\runs\sumo_exe.txt").Trim(); $GUI = Join-Path (Split-Path -Parent $SUMO) 'sumo-gui.exe'
$PY = Join-Path (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $SUMO))))) 'python.exe'
Log "시작 gui=$GUI exists=$(Test-Path $GUI)"


Set-Location "$R\sumo"
& $PY "$R\pc\video\record_s2.py" $R $GUI 2>&1 | Out-File -Append -Encoding utf8 $S
Log "끝"
